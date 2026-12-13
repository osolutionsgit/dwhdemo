#!/bin/sh

# Copy the full requirements.txt file as a reference point for other builds
chmod +w /app/requirements.txt #|| true
cp ~/requirements.txt /app #|| true
chmod -w /app/requirements.txt #|| true

exec "$@"
