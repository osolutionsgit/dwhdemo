#!/bin/bash

##
# Lists all DAGs the system recognizes
#
##

docker compose exec dwh_airflow_scheduler airflow dags list
