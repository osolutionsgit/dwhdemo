#!/bin/bash

##
# Run pytest within the dwh_data_generator service using Docker Compose.
#
# This script executes the Python test suite in an isolated Docker container
# via Docker Compose, automatically removing the container after execution.
#
##

docker compose run --rm dwh_data_generator python -m pytest
