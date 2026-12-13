#!/bin/bash

##
# Runs the etl_initial_load DAG from terminal rather than UI
#
##

docker compose exec dwh_airflow_scheduler airflow dags trigger etl_initial_load
