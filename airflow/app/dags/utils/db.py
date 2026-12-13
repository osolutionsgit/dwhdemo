import logging
from datetime import datetime
import pymssql

from airflow import DAG
from airflow.decorators import task
from airflow.providers.standard.operators.python import PythonOperator
from airflow.providers.microsoft.mssql.hooks.mssql import MsSqlHook
from airflow.providers.postgres.hooks.postgres import PostgresHook
from airflow.sdk.bases.hook import BaseHook


log = logging.getLogger("airflow.task")


def get_warehouse_hook():
    log.debug("Entering :: get_warehouse_hook")
    hook = MsSqlHook("mssql_warehouse")
    log.debug("got MsSqlHook. Returning as warehouse hook")
    return hook

def get_warehouse_connection():
    log.debug("Entering :: get_warehouse_connection")
    try:
        c = BaseHook.get_connection("mssql_warehouse")

        conn = pymssql.connect(
            server=c.host,
            user=c.login,
            password=c.password,
            database=c.schema,
            port=c.port or 1433,
        )

        return conn

    except Exception as e:
        log.error(f"The following error occured:\n{e}")
        raise e

def get_fake_db_hook():
    log.debug("Entering :: get_fake_db_hook")

    return PostgresHook(postgres_conn_id="postgres_operational")

def get_fake_db_connection():
    log.debug("Entering :: get_fake_db_connection")

    hook = PostgresHook(postgres_conn_id="postgres_operational")
    
    return hook.get_conn()
