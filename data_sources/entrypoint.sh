#!/bin/sh

# Copy the full requirements.txt file as a reference point for other builds
chmod +w /app/requirements.txt
cp ~/requirements.txt /app || true

# Execute the original python image entrypoint (default docker behavior)
exec "$@"
