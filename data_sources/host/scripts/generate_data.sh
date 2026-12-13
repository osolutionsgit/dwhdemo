#/bin/bash

##
# Generates fake database records and weblogs and marketing data
#
# Populates the database with customer, product, and order data. Weblogs and marketing
# data are then generated on top of that.
#
##

docker compose run --rm dwh_data_generator python -m scripts.generate_data
