#!/usr/bin/env bash
set -euo pipefail

project_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
image="${AGRICCONNECT_IMAGE:-agriconnect-api:local}"
key_dir="${XDG_CONFIG_HOME:-$HOME/.config}/agriconnect"
key_file="${key_dir}/local-api-key"
container_name="agriconnect-api"

if ! docker image inspect "$image" >/dev/null 2>&1; then
    printf 'Image %s is missing; build it first with: docker build --target runtime -t %s %s\n' \
        "$image" "$image" "$project_dir" >&2
    exit 1
fi

install -d -m 0700 "$key_dir"
if [[ ! -s "$key_file" ]]; then
    umask 077
    openssl rand -hex 32 >"$key_file"
fi
chmod 0600 "$key_file"

if docker container inspect "$container_name" >/dev/null 2>&1; then
    printf 'Container %s already exists; stop it with scripts/stop-local.sh first.\n' "$container_name" >&2
    exit 1
fi

docker run --detach \
    --name "$container_name" \
    --publish 127.0.0.1:8080:8080 \
    --env "AGRI_API_KEY=$(<"$key_file")" \
    --env PORT=8080 \
    --env APP_ENV=local \
    --read-only \
    --tmpfs /tmp:rw,noexec,nosuid,size=16m \
    --security-opt no-new-privileges:true \
    --cap-drop ALL \
    --pids-limit 100 \
    --memory 256m \
    --cpus 1 \
    "$image"

printf 'AgriConnect started at http://127.0.0.1:8080\n'
printf 'Local API key saved with mode 0600 at %s\n' "$key_file"
printf 'Check readiness with: curl -fsS http://127.0.0.1:8080/health\n'
