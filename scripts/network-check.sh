#!/usr/bin/env bash
set -euo pipefail

base_url="${1:-http://127.0.0.1:8080}"

printf '%s\n' '--- identity ---'
id
hostname
printf '%s\n' '--- interface addresses ---'
ip -brief address
printf '%s\n' '--- routes ---'
ip route
printf '%s\n' '--- listening service port ---'
ss -ltn | grep -E 'State|:8080([[:space:]]|$)' || {
    printf 'No listener found on TCP/8080. Start the service first.\n' >&2
    exit 1
}
printf '%s\n' '--- HTTP health connectivity ---'
curl --fail --show-error --silent "$base_url/health"
printf '\n'
