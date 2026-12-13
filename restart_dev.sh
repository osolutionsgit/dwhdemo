#!/bin/bash

cd "$(dirname "$0")"

docker compose down

./start_dev.sh
