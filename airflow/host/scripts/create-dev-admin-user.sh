#!/bin/bash

##
# DEV ONLY: Creates an admin user for the development airflow web ui
#
# username: admin, password: adminpass
# 
# This should only be used for local development, as the username and password
# are hardcoded in the script and cannot be configured externally.
#
##

docker compose run --rm --user root --entrypoint /bin/sh dwh_airflow -c \
  'printf "%s\n" "{\"admin\":\"adminpass\"}" > /opt/airflow/simple_auth_manager_passwords.json && chown airflow:root /opt/airflow/simple_auth_manager_passwords.json'
