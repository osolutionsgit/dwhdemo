#!/bin/bash

##
# Creates empty tables in the fake database if none have been created yet.
#
# If the database already contains tables, this script will fail silently.
#
##

docker compose run --rm dwh_data_generator python -m scripts.init_db
