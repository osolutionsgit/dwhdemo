from datetime import datetime, timedelta
from pathlib import Path
from airflow import DAG
from airflow.operators.python import PythonOperator
from airflow.models import Variable
import pandas as pd

from utils.db import (
    get_fake_db_hook, get_fake_db_connection, 
    get_warehouse_hook, get_warehouse_connection
)


# DAG configuration
default_args = {
    "owner": "data-engineering",
    "retries": 0,
    "retry_delay": timedelta(minutes=1),
    "start_date": datetime(2024, 1, 1),
}

dag = DAG(
    dag_id="etl_campaigns",
    default_args=default_args,
    description="ETL for campaign, email, and customer segment data",
    schedule=None,
    catchup=False,
)

# Path configuration
CSV_BASE_PATH = "/fakedata/marketing"


def log_load_result(table_name, records_processed, records_inserted, records_updated, status, error_message=None):
    conn = get_warehouse_connection()
    cursor = conn.cursor()

    sql = """
    INSERT INTO warehouse.dw_load_log
        (table_name, last_loaded_at, max_source_timestamp, row_count, load_type)
    VALUES
        (%s, %s, %s, %s, %s)
    """

    cursor.execute(sql, (
        f"warehouse.{table_name}",
        datetime.utcnow(),          # or last_loaded_at value
        None,                       # max_source_timestamp if you don't have it
        int(records_processed),     # or records_inserted, depending on meaning
        status
    ))

    conn.commit()
    cursor.close()
    conn.close()


def load_campaign_data():
    """
    Load campaigns.csv into dim_campaigns and fact_campaign_performance.
    
    CSV columns: campaign_id, campaign_name, channel, region, budget_usd, 
                 start_date, end_date, impressions, clicks, conversions, revenue_usd
    """
    try:
        # Get MSSQL connection
        conn = get_warehouse_connection()
        
        # Read CSV
        csv_path = f"{CSV_BASE_PATH}/campaigns.csv"
        df = pd.read_csv(csv_path)
        
        records_processed = len(df)
        dim_inserted = 0
        dim_updated = 0
        fact_inserted = 0
        fact_updated = 0
        
        # Process each row
        for _, row in df.iterrows():
            campaign_id = row['campaign_id']
            cursor = conn.cursor()
            
            # ---- UPSERT dim_campaigns ----
            upsert_dim_sql = """
            MERGE INTO warehouse.dim_campaigns AS target
            USING (SELECT %s AS campaign_id) AS source
            ON target.campaign_id = source.campaign_id
            WHEN MATCHED THEN
                UPDATE SET
                    campaign_name = %s,
                    channel = %s,
                    region = %s,
                    budget_usd = %s,
                    dw_updated_at = %s
            WHEN NOT MATCHED THEN
                INSERT (campaign_id, campaign_name, channel, region, budget_usd, dw_created_at, dw_updated_at)
                VALUES (%s, %s, %s, %s, %s, %s, %s);
            """
            
            now = datetime.utcnow()
            cursor.execute(upsert_dim_sql, (
                campaign_id,
                row['campaign_name'],
                row['channel'],
                row['region'],
                float(row['budget_usd']),
                now,
                campaign_id,
                row['campaign_name'],
                row['channel'],
                row['region'],
                float(row['budget_usd']),
                now,
                now
            ))
            
            if cursor.rowcount == 1:
                dim_inserted += 1
            elif cursor.rowcount == 2:
                dim_updated += 1
            
            # Get campaign_key for fact table
            cursor.execute("SELECT campaign_key FROM warehouse.dim_campaigns WHERE campaign_id = %s", (campaign_id,))
            campaign_key = cursor.fetchone()[0]
            
            # ---- Look up date keys ----
            cursor.execute("SELECT date_key FROM warehouse.dim_dates WHERE date_value = %s", (row['start_date'],))
            start_date_result = cursor.fetchone()
            start_date_key = start_date_result[0] if start_date_result else None
            
            cursor.execute("SELECT date_key FROM warehouse.dim_dates WHERE date_value = %s", (row['end_date'],))
            end_date_result = cursor.fetchone()
            end_date_key = end_date_result[0] if end_date_result else None
            
            # Skip if date keys not found
            if start_date_key is None or end_date_key is None:
                print(f"Warning: Missing date keys for campaign {campaign_id}. Skipping fact record.")
                cursor.close()
                continue
            
            # ---- UPSERT fact_campaign_performance ----
            upsert_fact_sql = """
            MERGE INTO warehouse.fact_campaign_performance AS target
            USING (SELECT %s AS campaign_key, %s AS start_date_key, %s AS end_date_key) AS source
            ON target.campaign_key = source.campaign_key 
               AND target.start_date_key = source.start_date_key 
               AND target.end_date_key = source.end_date_key
            WHEN MATCHED THEN
                UPDATE SET
                    impressions = %s,
                    clicks = %s,
                    conversions = %s,
                    revenue_usd = %s,
                    dw_updated_at = %s
            WHEN NOT MATCHED THEN
                INSERT (campaign_key, start_date_key, end_date_key, impressions, clicks, conversions, revenue_usd, dw_created_at, dw_updated_at)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s);
            """
            
            cursor.execute(upsert_fact_sql, (
                campaign_key,
                start_date_key,
                end_date_key,
                int(row['impressions']),
                int(row['clicks']),
                int(row['conversions']),
                float(row['revenue_usd']),
                now,
                campaign_key,
                start_date_key,
                end_date_key,
                int(row['impressions']),
                int(row['clicks']),
                int(row['conversions']),
                float(row['revenue_usd']),
                now,
                now
            ))
            
            if cursor.rowcount == 1:
                fact_inserted += 1
            elif cursor.rowcount == 2:
                fact_updated += 1
            
            cursor.close()
        
        conn.commit()
        conn.close()
        
        # Log success
        log_load_result(
            table_name="dim_campaigns / fact_campaign_performance",
            records_processed=records_processed,
            records_inserted=dim_inserted + fact_inserted,
            records_updated=dim_updated + fact_updated,
            status="SUCCESS"
        )
        
        print(f"Loaded {records_processed} campaigns. Dimension: {dim_inserted} inserted, {dim_updated} updated. Fact: {fact_inserted} inserted, {fact_updated} updated.")
        
    except Exception as e:
        conn.rollback()
        log_load_result(
            table_name="dim_campaigns / fact_campaign_performance",
            records_processed=0,
            records_inserted=0,
            records_updated=0,
            status="FAILED",
            error_message=str(e)
        )
        raise

def load_email_list_data():
    """
    Load email_list.csv into dim_contacts and fact_customer_email_list.
    """
    # Establish connection first, outside try block
    conn = get_warehouse_connection()
    
    try:
        # Read CSV without forcing int dtype yet
        csv_path = f"{CSV_BASE_PATH}/email_list.csv"
        df = pd.read_csv(csv_path)
        
        # Drop rows where email_id or customer_id are missing
        df = df.dropna(subset=['email_id', 'customer_id'])
        
        # Now convert to int safely
        df['email_id'] = df['email_id'].astype(int)
        df['customer_id'] = df['customer_id'].astype(int)
        
        # Convert date columns to datetime
        df['subscribed_date'] = pd.to_datetime(df['subscribed_date'], errors='coerce')
        df['unsubscribe_date'] = pd.to_datetime(df['unsubscribe_date'], errors='coerce')
        
        # Replace NaN/NaT with None
        df = df.where(pd.notna(df), None)
        
        records_processed = len(df)
        dim_inserted = 0
        dim_updated = 0
        fact_inserted = 0
        fact_updated = 0
        
        for _, row in df.iterrows():
            email_id = row['email_id']
            customer_id = row['customer_id']
            
            cursor = conn.cursor()
            
            # Get customer_key
            cursor.execute(
                "SELECT customer_key FROM warehouse.dim_customers WHERE customer_id = %s",
                (customer_id,)
            )
            customer_result = cursor.fetchone()
            if not customer_result:
                print(f"Warning: Customer {customer_id} not found. Skipping.")
                cursor.close()
                continue
            
            customer_key = customer_result[0]
            
            # Subscription logic
            is_subscribed = not bool(row['unsubscribed'] == True or row['unsubscribed'] == 1)
            unsubscribe_date_value = row['unsubscribe_date'] if not is_subscribed else None
            # Ensure unsubscribe_date_value is None and not NaT
            if pd.isna(unsubscribe_date_value):
                unsubscribe_date_value = None
            email_address = str(row['email_address']).strip()
            
            # UPSERT dim_contacts
            upsert_dim_sql = """
            MERGE INTO warehouse.dim_contacts AS target
            USING (SELECT %s AS email_id) AS source
            ON target.email_id = source.email_id
            WHEN MATCHED THEN
                UPDATE SET
                    email_address = %s,
                    customer_key = %s,
                    customer_id = %s,
                    is_subscribed = %s,
                    unsubscribe_date = %s,
                    dw_updated_at = %s
            WHEN NOT MATCHED THEN
                INSERT (email_id, email_address, customer_key, customer_id, is_subscribed, unsubscribe_date, dw_created_at, dw_updated_at)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s);
            """
            
            now = datetime.utcnow()
            cursor.execute(upsert_dim_sql, (
                email_id, email_address, customer_key, customer_id, is_subscribed, unsubscribe_date_value, now,
                email_id, email_address, customer_key, customer_id, is_subscribed, unsubscribe_date_value, now, now
            ))
            
            if cursor.rowcount == 1:
                dim_inserted += 1
            elif cursor.rowcount == 2:
                dim_updated += 1
            
            cursor.close()
            
            # Get contact_key
            cursor = conn.cursor()
            cursor.execute(
                "SELECT contact_key FROM warehouse.dim_contacts WHERE email_id = %s",
                (email_id,)
            )
            contact_result = cursor.fetchone()
            if not contact_result:
                print(f"Warning: Contact key not found for email_id {email_id}.")
                cursor.close()
                continue
            
            contact_key = contact_result[0]
            cursor.close()
            
            # Look up subscribed_date_key
            subscribed_date_key = None
            subscribed_date_value = row['subscribed_date']
            # Ensure subscribed_date_value is None and not NaT
            if pd.isna(subscribed_date_value):
                subscribed_date_value = None
            
            if subscribed_date_value is not None:
                cursor = conn.cursor()
                cursor.execute(
                    "SELECT date_key FROM warehouse.dim_dates WHERE CONVERT(DATE, date_value) = CONVERT(DATE, %s)",
                    (subscribed_date_value,)
                )
                date_result = cursor.fetchone()
                subscribed_date_key = date_result[0] if date_result else None
                cursor.close()
            
            if subscribed_date_key is None:
                print(f"Warning: Missing date key for {subscribed_date_value}. Skipping fact record.")
                continue
            
            # UPSERT fact_customer_email_list
            list_name = str(row['list_name']).strip()
            total_emails_sent = int(row['total_emails_sent']) if pd.notna(row['total_emails_sent']) else 0
            total_opens = int(row['total_opens']) if pd.notna(row['total_opens']) else 0
            total_clicks = int(row['total_clicks']) if pd.notna(row['total_clicks']) else 0
            
            upsert_fact_sql = """
            MERGE INTO warehouse.fact_customer_email_list AS target
            USING (SELECT %s AS contact_key, %s AS list_name) AS source
            ON target.contact_key = source.contact_key AND target.list_name = source.list_name
            WHEN MATCHED THEN
                UPDATE SET
                    subscribed_date_key = %s,
                    total_emails_sent = %s,
                    total_opens = %s,
                    total_clicks = %s,
                    dw_updated_at = %s
            WHEN NOT MATCHED THEN
                INSERT (contact_key, list_name, subscribed_date_key, total_emails_sent, total_opens, total_clicks, dw_created_at, dw_updated_at)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s);
            """
            
            cursor = conn.cursor()
            cursor.execute(upsert_fact_sql, (
                contact_key, list_name, subscribed_date_key, total_emails_sent, total_opens, total_clicks, now,
                contact_key, list_name, subscribed_date_key, total_emails_sent, total_opens, total_clicks, now, now
            ))
            
            if cursor.rowcount == 1:
                fact_inserted += 1
            elif cursor.rowcount == 2:
                fact_updated += 1
            
            cursor.close()
        
        conn.commit()
        
        log_load_result(
            table_name="dim_contacts / fact_customer_email_list",
            records_processed=records_processed,
            records_inserted=dim_inserted + fact_inserted,
            records_updated=dim_updated + fact_updated,
            status="SUCCESS"
        )
        
        print(f"Success: {records_processed} processed. Dim: {dim_inserted} inserted, {dim_updated} updated. Fact: {fact_inserted} inserted, {fact_updated} updated.")
        
    except Exception as e:
        conn.rollback()
        log_load_result(
            table_name="dim_contacts / fact_customer_email_list",
            records_processed=0,
            records_inserted=0,
            records_updated=0,
            status="FAILED",
            error_message=str(e)
        )
        raise
    finally:
        conn.close()

def load_customer_segments_data():
    """
    Load customer_segments.csv into fact_customer_metrics.
    
    CSV columns: customer_id, segment, lifetime_value_usd, purchase_frequency,
                 days_since_last_purchase, avg_order_value_usd, email_engagement_score,
                 churn_risk_score, predicted_next_purchase_days, snapshot_date
    """
    try:
        conn = get_warehouse_connection()
        cursor = conn.cursor()
        csv_path = f"{CSV_BASE_PATH}/customer_segments.csv"
        df = pd.read_csv(csv_path)
        records_processed = len(df)
        records_inserted = 0
        records_updated = 0
        
        for _, row in df.iterrows():
            customer_id = row['customer_id']
            cursor.execute("SELECT customer_key FROM warehouse.dim_customers WHERE customer_id = %s", (customer_id,))
            customer_result = cursor.fetchone()
            if not customer_result:
                continue
            customer_key = customer_result[0]
            cursor.execute("SELECT date_key FROM warehouse.dim_dates WHERE date_value = %s", (row['snapshot_date'],))
            snapshot_date_result = cursor.fetchone()
            snapshot_date_key = snapshot_date_result[0] if snapshot_date_result else None
            if snapshot_date_key is None:
                print(f"Warning: Missing date key for snapshot_date {row['snapshot_date']}. Skipping record.")
                continue
            
            # Check if record exists
            cursor.execute(
                "SELECT 1 FROM warehouse.fact_customer_metrics WHERE customer_key = %s AND snapshot_date_key = %s",
                (customer_key, snapshot_date_key)
            )
            exists = cursor.fetchone()
            
            if exists:
                # UPDATE
                update_sql = """
                UPDATE warehouse.fact_customer_metrics
                SET segment = %s,
                    lifetime_value_usd = %s,
                    purchase_frequency = %s,
                    days_since_last_purchase = %s,
                    avg_order_value_usd = %s,
                    email_engagement_score = %s,
                    churn_risk_score = %s,
                    predicted_next_purchase_days = %s,
                    dw_updated_at = %s
                WHERE customer_key = %s AND snapshot_date_key = %s
                """
                cursor.execute(update_sql, (
                    row['segment'],
                    float(row['lifetime_value_usd']),
                    int(row['purchase_frequency']),
                    int(row['days_since_last_purchase']),
                    float(row['avg_order_value_usd']),
                    float(row['email_engagement_score']),
                    float(row['churn_risk_score']),
                    int(row['predicted_next_purchase_days']),
                    datetime.utcnow(),
                    customer_key,
                    snapshot_date_key
                ))
                records_updated += 1
            else:
                # INSERT
                insert_sql = """
                INSERT INTO warehouse.fact_customer_metrics 
                (customer_key, segment, lifetime_value_usd, purchase_frequency, days_since_last_purchase, 
                 avg_order_value_usd, email_engagement_score, churn_risk_score, predicted_next_purchase_days, 
                 snapshot_date_key, dw_created_at, dw_updated_at)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                """
                cursor.execute(insert_sql, (
                    customer_key,
                    row['segment'],
                    float(row['lifetime_value_usd']),
                    int(row['purchase_frequency']),
                    int(row['days_since_last_purchase']),
                    float(row['avg_order_value_usd']),
                    float(row['email_engagement_score']),
                    float(row['churn_risk_score']),
                    int(row['predicted_next_purchase_days']),
                    snapshot_date_key,
                    datetime.utcnow(),
                    datetime.utcnow()
                ))
                records_inserted += 1
        
        conn.commit()
        print(f"Load completed: {records_processed} processed, {records_inserted} inserted, {records_updated} updated")
        return {
            'records_processed': records_processed,
            'records_inserted': records_inserted,
            'records_updated': records_updated
        }
        
    except FileNotFoundError as e:
        print(f"Error: CSV file not found at {CSV_BASE_PATH}/customer_segments.csv")
        raise
    except KeyError as e:
        print(f"Error: Missing required column in CSV: {str(e)}")
        raise
    except ValueError as e:
        print(f"Error: Invalid data type conversion: {str(e)}")
        raise
    except Exception as e:
        print(f"Error loading customer segments data: {str(e)}")
        if conn:
            conn.rollback()
        raise
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

task_load_campaigns = PythonOperator(
    task_id="load_campaigns",
    python_callable=load_campaign_data,
    dag=dag,
)

task_load_email_list = PythonOperator(
    task_id="load_email_list",
    python_callable=load_email_list_data,
    dag=dag,
)

task_load_customer_segments = PythonOperator(
    task_id="load_customer_segments",
    python_callable=load_customer_segments_data,
    dag=dag,
)

# All three tasks can run in parallel since they're independent
[task_load_campaigns, task_load_email_list, task_load_customer_segments]
