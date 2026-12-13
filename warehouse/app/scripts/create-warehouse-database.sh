#!/bin/bash

##
# Creates the warehouse database if it doesn't exist.
#
##

set -e

# Wait for SQL Server to be ready
sqlcmd \
    -S localhost \
    -U sa \
    -P "$MSSQL_SA_PASSWORD" \
    -C \
    -i /custom/scripts/create-warehouse-database.sql
