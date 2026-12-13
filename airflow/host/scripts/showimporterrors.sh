#!/bin/bash

##
# Tests for syntax errors and other import problems in the DAGs
#
##

docker compose exec dwh_airflow_scheduler airflow dags list-import-errors