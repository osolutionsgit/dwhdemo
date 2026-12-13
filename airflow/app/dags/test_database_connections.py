import logging
from datetime import datetime
import pymssql

from airflow import DAG
from airflow.decorators import task
from airflow.providers.standard.operators.python import PythonOperator

from utils.db import get_fake_db_connection, get_warehouse_connection


log = logging.getLogger("airflow.task")

def test_fake_operational_db():
    log.info("Entering :: test_fake_operational_db")

    conn = get_fake_db_connection()
    conn.close()

    log.info("Succesfully opened and closed postgres connection")

def test_warehouse_db_connection():
    log.info("Entering :: test_warehouse_db_connection")

    conn = get_warehouse_connection()

    log.info("connected")
    conn.close()

with DAG(
    dag_id="test_database_connections",
    start_date=datetime(2000, 1, 1),
    schedule=None,
    is_paused_upon_creation=False,
    catchup=False,
) as dag:
    test_postgres_task = PythonOperator(
        task_id="test_fake_operational_db_connection",
        python_callable=test_fake_operational_db,
    )
    test_mssql_task = PythonOperator(
        task_id="test_warehouse_db_connection",
        python_callable=test_warehouse_db_connection,
    )
