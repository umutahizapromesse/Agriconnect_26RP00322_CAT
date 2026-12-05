# Evidence capture commands

These are real capture steps for the implementation in this folder. Run them in a terminal whose prompt shows your actual `promesse@hostname`; do not customize the prompt or substitute the planned VM hostname. Save genuine screenshots as `evidence/01-...png`. In Windows Snipping Tool use **Win+Shift+S**, capture the terminal including the command and its output, then save to the Windows path printed by `wslpath`.

```bash
cd /home/promesse/devops-lab/agriconnect
mkdir -p evidence
wslpath -w "$PWD/evidence"
```

## Screenshot 1 — Linux identity and host baseline

Caption: *My WSL2 Linux identity, actual hostname, kernel, and interface addresses.*

```bash
id
hostname
uname -a
ip -brief address
ip route
```

## Screenshot 2 — Linux account, ownership, and permissions

The Docker image contains a dedicated non-root `agriconnect` UID/GID. This command verifies that isolated service account without changing the shared host:

```bash
docker run --rm --entrypoint sh agriconnect-api:local -c \
  'id; getent passwd agriconnect; getent group agriconnect; stat -c "%A %U:%G %n" /app/app.py'
```

For the host-level system account and systemd service, use a **disposable Ubuntu Server VM**, after installing `python3-venv` and `python3-pip`; inspect the script before running it:

```bash
sed -n '1,240p' scripts/linux-setup.sh
sudo ./scripts/linux-setup.sh
getent passwd agriconnect
getent group agriconnect
namei -l /opt/agriconnect/app.py
sudo systemctl status agriconnect.service --no-pager
sudo journalctl -u agriconnect.service -n 20 --no-pager
```

This script creates a host user/group, writes under `/opt` and `/etc`, generates a random API key, and enables a service. Do not run it on a shared or production host without authorization. The current WSL Python does not include `pip`; the Docker deployment is the validated local path.

## Screenshot 3 — Network plan and port verification

Caption: *Actual WSL addresses/routes and the loopback-only AgriConnect listener.*

```bash
./scripts/network-check.sh
ss -ltn | grep -E 'State|:8080([[:space:]]|$)'
nc -vz 127.0.0.1 8080
```

The coursework's `192.168.56.0/24` values belong to the separate host-only VM plan in `network/`; they are not configured on WSL.

## Screenshot 4 — Git branches, merge, and history

Caption: *AgriConnect's real main/feature branch and merge history.*

```bash
git status --short --branch
git branch -avv
git log --oneline --graph --all
```

## Screenshot 5 — Docker image and running container

Caption: *Successful build, running container, non-root identity, read-only filesystem, and resource limits.*

```bash
docker build --target runtime -t agriconnect-api:local .
docker image ls agriconnect-api
docker ps --filter name=agriconnect-api
docker inspect --format 'status={{.State.Status}} uid={{.Config.User}} read_only={{.HostConfig.ReadonlyRootfs}} dropped_caps={{json .HostConfig.CapDrop}} memory_bytes={{.HostConfig.Memory}}' agriconnect-api
docker logs --tail 20 agriconnect-api
```

Do not use a full unfiltered `docker inspect`: the container environment contains the local API key.

## Screenshot 6 — Kubernetes Deployment and Service

This section requires a running Minikube cluster; `kubectl` currently has no context on this host. Run from a terminal with Minikube installed:

```bash
minikube start --driver=docker
docker build --target runtime -t agriconnect-api:local .
minikube image load agriconnect-api:local
kubectl create namespace agriconnect --dry-run=client -o yaml | kubectl apply -f -
kubectl -n agriconnect create secret generic agriconnect-api-secret \
  --from-literal=api-key="$(openssl rand -hex 32)"
kubectl apply -f k8s/namespace.yaml
kubectl -n agriconnect rollout status deployment/agriconnect-api
kubectl -n agriconnect get deployments,pods,services -o wide
```

The API key is generated at deployment time; the secret itself is not printed by these commands. Do not run the secret creation line a second time without first updating/deleting the existing Secret.

## Screenshot 7 — Kubernetes scaling and service availability

Run port-forward in a second terminal and leave it running while testing:

```bash
kubectl -n agriconnect port-forward service/agriconnect-api 8080:80
```

In another terminal:

```bash
kubectl -n agriconnect scale deployment/agriconnect-api --replicas=4
kubectl -n agriconnect rollout status deployment/agriconnect-api
kubectl -n agriconnect get pods -o wide
curl -i http://127.0.0.1:8080/health
curl -i http://127.0.0.1:8080/api/info
```

Caption: *Four Ready replicas after scaling, with a successful health request through the Service port-forward.*

## Screenshot 8 — Functional API tests

Caption: *Health, produce search, authenticated order creation, unauthorized rejection, and API instance response.*

```bash
API_KEY="$(cat "${XDG_CONFIG_HOME:-$HOME/.config}/agriconnect/local-api-key")"
curl -i http://127.0.0.1:8080/health
curl -i 'http://127.0.0.1:8080/api/produce?cooperative=Huye'
curl -i -H "X-API-Key: ${API_KEY}" \
  -H 'Content-Type: application/json' \
  -d '{"product_id":"PRD-001","quantity":3}' \
  http://127.0.0.1:8080/api/orders
curl -sS -o /dev/null -w 'unauthorized request: HTTP %{http_code}\n' \
  -H 'Content-Type: application/json' \
  -d '{"product_id":"PRD-001","quantity":1}' \
  http://127.0.0.1:8080/api/orders
curl -i http://127.0.0.1:8080/api/info
unset API_KEY
```

The correct API key is read from a mode-`0600` file and is not echoed. Do not screenshot or publish the key file.

## Screenshot 9 — Performance observation

Caption: *One 40-request, eight-client local health-endpoint sample; report the measured values as an observation, not a capacity guarantee.*

```bash
python3 scripts/perf-smoke.py
```

After each capture, save it using the matching number/caption. Check that screenshots show the real username/hostname, hide other private windows, and contain no API key or unrelated personal data. Add the PNG files under `evidence/`; include them in the final report and supporting ZIP.
