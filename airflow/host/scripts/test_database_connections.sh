#!/bin/bash

##
# Tests if the configured database strings connect to their databases successfully
#
##

docker compose exec dwh_airflow_scheduler airflow dags trigger test_database_connections
