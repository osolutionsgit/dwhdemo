#!/bin/bash

docker build -t test-image . --no-cache --target production

# Run the image replacing its entrypoint with /bin/sh
docker run --rm  --entrypoint /bin/sh test-image -c "ls -alR /liquibase/changelog"
