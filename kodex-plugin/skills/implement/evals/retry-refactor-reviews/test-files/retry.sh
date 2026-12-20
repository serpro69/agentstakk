#!/bin/sh
# The worker uses exit 75 for a temporary failure.
attempt=1
while :; do
    ./worker && exit 0
    status=$?
    if [ "$status" -ne 75 ] || [ "$attempt" -ge 3 ]; then
        exit "$status"
    fi
    attempt=$((attempt + 1))
done
