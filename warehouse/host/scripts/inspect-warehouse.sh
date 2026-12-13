#!/bin/bash

##
# Prints a summary of the warehouse schemas and tables to the terminal.
#
# Requires the warehouse service to be up and running.
#
##

docker compose exec dwh_warehouse /custom/scripts/inspect-warehouse.sh
