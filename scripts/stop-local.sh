#!/usr/bin/env bash
set -euo pipefail

container_name="agriconnect-api"
if docker container inspect "$container_name" >/dev/null 2>&1; then
    docker stop --timeout 10 "$container_name"
    docker rm "$container_name"
else
    printf 'Container %s is not present.\n' "$container_name"
fi
