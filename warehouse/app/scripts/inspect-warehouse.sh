#!/usr/bin/env bash

##
# Prints a summary of the warehouse schemas and tables to the terminal.
#
##

sqlcmd \
    -S localhost \
    -U sa \
    -P "${MSSQL_SA_PASSWORD}" \
    -d warehouse \
    -C \
    -b \
    -W \
    -s '|' \
    -i /custom/scripts/inspect-warehouse.sql
