#!/bin/bash

##
# Reset all database, marketing, and weblogs data
#
# The database will be reset to empty tables, deleting customer, product, and order data,
# while all related weblogs and marketing data will be deleted from the file system.
#
##

docker compose run --rm dwh_data_generator python -m scripts.reset_db
docker compose run --rm dwh_data_generator python -m scripts.delete_weblogs_data
docker compose run --rm dwh_data_generator python -m scripts.delete_marketing_data
