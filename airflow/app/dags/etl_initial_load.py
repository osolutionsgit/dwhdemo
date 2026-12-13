from airflow import DAG
from airflow.operators.python import PythonOperator
from airflow.providers.postgres.hooks.postgres import PostgresHook
from datetime import datetime, timedelta
import pandas as pd
import logging

from utils.db import get_fake_db_hook, get_warehouse_hook


log = logging.getLogger("airflow.task")

default_args = {
    'owner': 'data-team',
    'retries': 1,
    'retry_delay': timedelta(minutes=5),
}

dag = DAG(
    'etl_initial_load',
    default_args=default_args,
    description='Full load: truncate warehouse and reload all dimensions and facts',
    schedule=None, # Manual trigger only
    start_date=datetime(2000, 1, 1),
    catchup=False,
    tags=['warehouse', 'initial-load'],
)

def truncate_all_tables(**context):
    """Truncate tables in order: facts before dimensions, child dimensions before parents"""
    mssql_hook = get_warehouse_hook()

    # Fact tables have no dependents, so TRUNCATE is safe and resets identity columns
    mssql_hook.run("TRUNCATE TABLE warehouse.fact_orders;")
    mssql_hook.run("TRUNCATE TABLE warehouse.fact_campaign_performance;")
    mssql_hook.run("TRUNCATE TABLE warehouse.fact_customer_email_list;")
    mssql_hook.run("TRUNCATE TABLE warehouse.fact_customer_metrics;")

    # Dimensions referenced by other tables: delete the child dimension first
    # dim_contacts references dim_customers (customer_key), so it goes first
    mssql_hook.run("DELETE FROM warehouse.dim_contacts;")
    mssql_hook.run("DBCC CHECKIDENT ('warehouse.dim_contacts', RESEED, 0);")

    # Remaining dimensions, which can be deleted in any order once the children are gone
    mssql_hook.run("DELETE FROM warehouse.dim_campaigns;")
    mssql_hook.run("DBCC CHECKIDENT ('warehouse.dim_campaigns', RESEED, 0);")

    mssql_hook.run("DELETE FROM warehouse.dim_dates;")

    mssql_hook.run("DELETE FROM warehouse.dim_customers;")
    mssql_hook.run("DBCC CHECKIDENT ('warehouse.dim_customers', RESEED, 0);")

    mssql_hook.run("DELETE FROM warehouse.dim_products;")
    mssql_hook.run("DBCC CHECKIDENT ('warehouse.dim_products', RESEED, 0);")

def load_dim_dates(**context):
    """Generate date dimension for the last 5 years."""
    mssql_hook = get_warehouse_hook()
    
    # Insert

    sql = """
        SET DATEFIRST 7;  -- Sunday=1, Saturday=7

        DECLARE @start_date date = '2021-01-01';
        DECLARE @end_date   date = '2026-12-31';

        ;WITH dates AS (
            SELECT @start_date AS date_value
            UNION ALL
            SELECT DATEADD(DAY, 1, date_value)
            FROM dates
            WHERE date_value < @end_date
        )
        INSERT INTO warehouse.dim_dates
        (
            date_key,
            date_value,
            [year],
            [month],
            [day],
            quarter,
            day_of_week,
            week_of_year,
            is_weekend
        )
        SELECT
            CONVERT(int, FORMAT(date_value, 'yyyyMMdd')) AS date_key,
            date_value,
            YEAR(date_value) AS [year],
            MONTH(date_value) AS [month],
            DAY(date_value) AS [day],
            DATEPART(QUARTER, date_value) AS quarter,
            DATEPART(WEEKDAY, date_value) AS day_of_week,
            DATEPART(ISO_WEEK, date_value) AS week_of_year,
            CASE WHEN DATEPART(WEEKDAY, date_value) IN (1, 7) THEN 1 ELSE 0 END AS is_weekend
        FROM dates
        OPTION (MAXRECURSION 0);
    """


    mssql_hook.run(sql)

def load_dim_customers(**context):
    """Load customers from operational DB."""
    log.debug("Entering :: load_dim_customers")
    pg_hook = get_fake_db_hook()
    mssql_hook = get_warehouse_hook()
    
    # Extract from operational DB
    log.debug("Extracting customer data from fake db")
    df = pg_hook.get_pandas_df("SELECT * FROM public.customers;")
    
    # Transform
    log.debug("Transforming customer data")
    df.rename(columns={
        'first_name': 'first_name',
        'last_name': 'last_name',
        'email': 'email',
        'country': 'country'
    }, inplace=True)

    df.drop(columns=['created_at', 'updated_at'], inplace=True)
    
    # Load to warehouse
    log.debug("Loading customer data into the warehouse")
    mssql_hook.insert_rows(
        table='warehouse.dim_customers',
        rows=df.values.tolist(),
        target_fields=list(df.columns),
        commit_every=500
    )

def load_dim_products(**context):
    """Load products from operational DB."""
    pg_hook = get_fake_db_hook()
    mssql_hook = get_warehouse_hook()
    
    df = pg_hook.get_pandas_df("SELECT * FROM public.products;")
    
    df.rename(columns={
        'product_name': 'product_name',
        'category': 'category',
        'price': 'price'
    }, inplace=True)

    df.drop(columns=['stock_quantity', 'created_at', 'updated_at'], inplace=True)
    
    mssql_hook.insert_rows(
        table='warehouse.dim_products',
        rows=df.values.tolist(),
        target_fields=list(df.columns),
        commit_every=500
    )

def load_fact_orders(**context):
    """Load orders and order items into fact table."""
    pg_hook = get_fake_db_hook()
    mssql_hook = get_warehouse_hook()
    
    sql = """
    SELECT 
        o.order_id,
        oi.order_item_id,
        o.customer_id,
        oi.product_id,
        o.order_date,
        oi.quantity,
        oi.unit_price,
        (oi.quantity * oi.unit_price) AS line_total,
        o.status AS order_status
    FROM public.orders o
    LEFT JOIN public.order_items oi ON o.order_id = oi.order_id
    ORDER BY o.order_id, oi.order_item_id;
    """

    df = pg_hook.get_pandas_df(sql)

    df["date_key"] = pd.to_datetime(df["order_date"]).dt.strftime("%Y%m%d").astype(int)

    # Load dimension mappings from MSSQL
    customers_df = mssql_hook.get_pandas_df("""
    SELECT customer_id, customer_key
    FROM warehouse.dim_customers
    """)

    products_df = mssql_hook.get_pandas_df("""
    SELECT product_id, product_key
    FROM warehouse.dim_products
    """)

    df = df.merge(customers_df, on="customer_id", how="left")
    df = df.merge(products_df, on="product_id", how="left")

    df = df[[
        "order_id",
        "order_item_id",
        "customer_key",
        "product_key",
        "date_key",
        "quantity",
        "unit_price",
        "line_total",
        "order_status"
    ]]

    insert_sql = """
    INSERT INTO warehouse.fact_orders
    (
        order_id,
        order_item_id,
        customer_key,
        product_key,
        date_key,
        quantity,
        unit_price,
        line_total,
        order_status
    )
    VALUES (
        %(order_id)s,
        %(order_item_id)s,
        %(customer_key)s,
        %(product_key)s,
        %(date_key)s,
        %(quantity)s,
        %(unit_price)s,
        %(line_total)s,
        %(order_status)s
    )
    """

    mssql_hook.insert_rows(
        table="warehouse.fact_orders",
        rows=df.values.tolist(),
        target_fields=list(df.columns),
        commit_every=1000,
        replace=False,
        schema="warehouse",
    )

# Tasks
task_dates = PythonOperator(
    task_id='load_dim_dates',
    python_callable=load_dim_dates,
    dag=dag,
)

task_customers = PythonOperator(
    task_id='load_dim_customers',
    python_callable=load_dim_customers,
    dag=dag,
)

task_products = PythonOperator(
    task_id='load_dim_products',
    python_callable=load_dim_products,
    dag=dag,
)

task_orders = PythonOperator(
    task_id='load_fact_orders',
    python_callable=load_fact_orders,
    dag=dag,
)

task_truncate = PythonOperator(
    task_id="truncate_all_tables",
    python_callable=truncate_all_tables,
    dag=dag,
)

# Dependencies: dimensions first, then facts

task_truncate >> [task_dates, task_customers, task_products] >> task_orders
