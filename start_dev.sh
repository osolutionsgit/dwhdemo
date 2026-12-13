#!/bin/bash

##
# Builds, initializes, and starts all services of the demo locally
#
# For customization options check .env
# 
##

cd "$(dirname "$0")"

if [[ ! -f .env ]]; then
    cp .env-sample .env
fi

# Run build in dev to continuously account for changes
docker compose build

# Initialize the fake data database
docker compose build dwh_data_generator
data_sources/host/scripts/init_db.sh

# In production only run migrations once on deployment
docker compose run --rm dwh_airflow db migrate
airflow/host/scripts/create-dev-admin-user.sh

docker compose up -d --force-recreate --remove-orphans

./view_logs.sh
