#!/bin/bash

cd "$(dirname "$0")"

docker compose logs -f \
    dwh_airflow \
    dwh_airflow_scheduler \
    dwh_warehouse \
    dwh_warehouse_migrations \
    dwh_fake_operational_db \
    dwh_backend \
    dwh_frontend
    # dwh_airflow_dag_processor # too noisy
