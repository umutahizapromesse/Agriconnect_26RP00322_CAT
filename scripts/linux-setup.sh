#!/usr/bin/env bash
set -euo pipefail

if [[ "${EUID}" -ne 0 ]]; then
    printf 'Run with sudo: sudo %s\n' "$0" >&2
    exit 1
fi

for command_name in groupadd useradd install python3 systemctl openssl; do
    if ! command -v "$command_name" >/dev/null 2>&1; then
        printf 'Required command is missing: %s\n' "$command_name" >&2
        exit 1
    fi
done

if ! python3 -m venv --help >/dev/null 2>&1 || ! python3 -m ensurepip --version >/dev/null 2>&1; then
    printf 'Python venv/pip support is required; install python3-venv and python3-pip first.\n' >&2
    exit 1
fi

project_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
app_group="agriconnect"
app_user="agriconnect"

if ! getent group "$app_group" >/dev/null; then
    groupadd --system "$app_group"
fi

if ! id "$app_user" >/dev/null 2>&1; then
    useradd --system \
        --gid "$app_group" \
        --home-dir /var/lib/agriconnect \
        --create-home \
        --shell /usr/sbin/nologin \
        "$app_user"
fi

install -d -o root -g "$app_group" -m 0750 /opt/agriconnect
install -d -o root -g "$app_group" -m 0750 /etc/agriconnect
install -d -o "$app_user" -g "$app_group" -m 0750 /var/lib/agriconnect
install -o root -g "$app_group" -m 0640 "$project_dir/app.py" /opt/agriconnect/app.py
install -o root -g "$app_group" -m 0640 "$project_dir/requirements.txt" /opt/agriconnect/requirements.txt
install -o root -g root -m 0644 "$project_dir/deploy/agriconnect.service" /etc/systemd/system/agriconnect.service

python3 -m venv /opt/agriconnect/venv
/opt/agriconnect/venv/bin/pip install --requirement /opt/agriconnect/requirements.txt

if [[ ! -s /etc/agriconnect/agriconnect.env ]]; then
    umask 027
    printf 'AGRI_API_KEY=%s\nPORT=8080\nAPP_ENV=production\n' "$(openssl rand -hex 32)" \
        >/etc/agriconnect/agriconnect.env
fi
chown root:"$app_group" /etc/agriconnect/agriconnect.env
chmod 0640 /etc/agriconnect/agriconnect.env

systemctl daemon-reload
systemctl enable --now agriconnect.service
systemctl --no-pager --full status agriconnect.service
