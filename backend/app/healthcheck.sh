#!/bin/bash

curl -fs http://localhost:8000/health/ >/dev/null 2>&1

exit $?
