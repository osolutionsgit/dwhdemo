#!/bin/bash

source ../../../.env

INIT_COMMAND="""
mkdir -p $FAKE_MARKETING_DATA_DIR && 
mkdir -p $FAKE_WEBLOGS_DIR && 
chown -R 1000:1000 $FAKE_DATA_DIR && 
chmod -R +r $FAKE_DATA_DIR
"""

echo $INIT_COMMAND

docker compose run --rm -u root --entrypoint sh dwh_data_generator -c "$INIT_COMMAND"
