# DevOps Engineering Project Report

## Student information

| Field | Details |
|---|---|
| Student name | UMUTAHIZA Adeline Promesse |
| Registration number | 26RP00322 |
| Examination title | DevOps Continuous Assessment Test 1 (CAT 1): Practical DevOps Project |
| Submission date | 4 December 2026 |
| Git repository URL | `https://github.com/umutahizapromesse/UMUTAHIZA_PROMESSE_CAT_PRACTICAL_REPOSITORY` (the URL in my earlier report; I have not pushed this implementation yet) |
| Project | AgriConnect Rwanda |
| Actual development host | `promesse@DESKTOP-6F79AK4`, Ubuntu userland on WSL2; `eth0` address observed as `172.20.149.160/20` |

> **Evidence status:** This report records verified work and distinguishes it from planned, not-yet-run VM/Kubernetes steps. I have not fabricated screenshots. The numbered figure slots below must be replaced with my screenshots from [`evidence-commands.md`](./evidence-commands.md) before I submit the final PDF. Keep the existing report as source material and reconcile its Ubuntu VM/Minikube claims with the evidence I actually attach.

## Executive summary

I designed AgriConnect Rwanda for a fictional marketplace that links farmer cooperatives with institutional buyers and transport distributors. I built a Python/Flask API that lists produce, filters by cooperative, checks inventory, and accepts API-key-protected orders. I packaged and ran it in Docker as UID/GID 10001, with a read-only root filesystem, dropped capabilities, and resource limits. I wrote a two-replica Kubernetes Deployment, ClusterIP Service, ConfigMap, probes, and Secret reference, and verified the manifest structure locally.

I ran ten automated API tests in a Docker test image; all passed. I built and started the runtime image, verified health/search/order/authentication over HTTP, checked the actual host identity and WSL network, and measured a small local health-endpoint sample. I created a local Git repository, committed the implementation, created a Kubernetes feature branch, and merged it with a non-fast-forward merge.

I did **not** configure a static address on WSL or run the privileged host-account setup script. This host has no configured Kubernetes context, so I did not claim a Kubernetes rollout or scaling operation. Those steps are documented for a dedicated Ubuntu Server/Minikube VM. The API stores demo orders in memory; using multiple replicas is not safe for durable stock/order state until a shared database is added.

## Scenario description

I created AgriConnect Rwanda Ltd as a fictional digital marketplace operator serving farmers, cooperatives, buyers, distributors, and a small operations team. Cooperatives need to publish available crops and stock; hotels, schools, supermarkets, restaurants, and exporters need reliable availability and prices; transporters need confirmed collection/delivery information.

The business problem is fragmented ordering by telephone and paper records. Buyers cannot reliably see current supply, farmers face delayed sales and avoidable spoilage, and transport coordination begins too late. AgriConnect provides a small API that can be deployed consistently and scaled for a classroom demonstration.

## Project planning and design

### Requirements and objectives

I implemented the seven functional requirements in the existing scenario: health (`GET /health`), produce list/filter (`GET /api/produce`), single item (`GET /api/produce/<id>`), authenticated order creation (`POST /api/orders`), stock-overrun rejection, protected order listing, and instance information (`GET /api/info`). Non-functional choices include pinned dependencies, least privilege, readiness/liveness checks, explicit resource limits, Git history, and local-only port publishing.

### Architecture diagram

```text
Farmers / Cooperatives ──┐
Buyers / Institutions ───┼── HTTP client ── ClusterIP Service :80
Operations / Distributors┘                         │
                                        ┌───────────┴────────────┐
                                        │ Kubernetes Deployment │
                                        │ 2 pods (scale to 4)   │
                                        │ Flask/Gunicorn :8080  │
                                        └──────┬─────────┬──────┘
                                               │         │
                                          ConfigMap   Secret
                                           PORT/ENV   API key
```

In the local Docker validation, I bound host port `127.0.0.1:8080` to container port `8080`. In Kubernetes, the Service is internal; an operator uses `kubectl port-forward` for a controlled local test.

### Network diagram and addressing

```text
Dedicated training VM plan (not configured on WSL)
┌──────────────────── Host-only network 192.168.56.0/24 ───────────────────┐
│ Gateway 192.168.56.1   Admin client 192.168.56.20                       │
│                         │ SSH 22 / test HTTP                             │
│                         ▼                                                │
│               Ubuntu application VM 192.168.56.10                       │
│               Docker / Minikube / API                                   │
└──────────────────────────────────────────────────────────────────────────┘

Actual validated development path:
WSL2 eth0 172.20.149.160/20 → loopback 127.0.0.1:8080 → Docker API container
```

I did not assign the planned VM address to WSL. WSL controls its interface and route dynamically. The real host identity/address and the planned host-only VM addresses are kept separate in my evidence and documentation.

### Technology selection and justification

| Technology | Reason |
|---|---|
| Ubuntu/Linux and Bash | Standard host administration, predictable permissions, systemd service management, and repeatable checks |
| Python 3.12, Flask 3.1.2, Gunicorn 23.0.0 | Small HTTP API with pinned versions and a production WSGI server |
| Docker | Reproducible image; non-root account; one build context for runtime and tests |
| Kubernetes / Minikube | Deployment, self-healing probes, stable Service name, and visible replica scaling |
| Git | Reviewable history, feature branch, merge commit, and portable source |
| `curl`, `ss`, `nc`, Python `unittest` | HTTP behavior, listening-port/connectivity checks, and repeatable functional tests |

## Linux administration implementation

### Objective

I planned least-privilege ownership, protected application/configuration directories, a non-login service account, and a managed Linux service. I also made the runtime image use a dedicated Linux UID/GID instead of root.

### Activities performed

I captured my actual Linux username, hostname, kernel, groups, and interface addresses. I created an idempotent host setup script that adds the `agriconnect` system group/user, installs root-owned application files with restricted modes, generates a random environment-file key, and installs a systemd unit. I did not execute that privileged script on the shared WSL host. The Docker build created UID/GID `10001`, and the running container used it.

Commands used for verified evidence:

```bash
id
hostname
uname -a
docker run --rm --entrypoint sh agriconnect-api:local -c \
  'id; getent passwd agriconnect; getent group agriconnect; stat -c "%A %U:%G %n" /app/app.py'
```

Host-side execution is only for a dedicated VM after installing `python3-venv` and `python3-pip`:

```bash
sudo ./scripts/linux-setup.sh
getent passwd agriconnect
getent group agriconnect
namei -l /opt/agriconnect/app.py
sudo systemctl status agriconnect.service --no-pager
```

### Evidence

The live host reported user `promesse`, hostname `DESKTOP-6F79AK4`, and WSL2 kernel `6.18.58.1-microsoft-standard-WSL2`. Docker configuration reported UID/GID `10001:10001` and a read-only root filesystem. The host user/group setup and systemd service remain an operator step on the dedicated Ubuntu VM.

![Figure 1. My Linux username, actual hostname, kernel, and interface addresses.](../evidence/01-linux-identity.png)

![Figure 2. AgriConnect's non-root container identity and application-file permissions.](../evidence/02-linux-account-permissions.png)

### Results obtained

The Docker image contains a dedicated `agriconnect` user/group and starts the web process without root. The host setup script defines mode `0750` for restricted directories, `0640` for readable configuration/application files, a `nologin` shell, and a `0600` local API-key file for the local container launcher.

### Verification performed

I verified the running container's configured user and read-only filesystem using filtered `docker inspect` fields, so no environment values or API key were printed. I verified the actual host identity with `id` and `hostname`. I have not claimed the host `getent` or systemd application-service checks passed; those require running the setup on the target VM.

## Networking implementation

### Objective

I documented an isolated VM subnet, a distinct WSL development address, application ports, and the intended client-to-service route. I verified local listener and HTTP connectivity without disrupting WSL-managed networking.

### Activities performed

The training VM plan uses `192.168.56.0/24`: gateway `192.168.56.1`, application VM `192.168.56.10`, and admin client `192.168.56.20`. The actual WSL interface was `172.20.149.160/20` with a WSL-managed default route. The container listener was published only on `127.0.0.1:8080`. I checked addresses/routes, the TCP listener, and the HTTP health route.

```bash
ip -brief address
ip route
ss -ltn | grep -E 'State|:8080([[:space:]]|$)'
nc -vz 127.0.0.1 8080
curl -fsS http://127.0.0.1:8080/health
```

### Evidence

```text
eth0 UP 172.20.149.160/20
default via 172.20.144.1 dev eth0
LISTEN ... 127.0.0.1:8080
{"service":"agriconnect-api","status":"healthy"}
```

![Figure 3. Actual WSL network and local AgriConnect port/health check.](../evidence/03-network-port.png)

### Results obtained

The service was reachable on the loopback interface and returned HTTP health JSON. The app port was not published on all host interfaces. The host-only VM network and netplan example are documentation/templates only; I did not configure a static WSL address, change the WSL hostname, or apply firewall rules.

### Verification performed

I ran `scripts/network-check.sh`, checked the listening socket with `ss`, and connected to `127.0.0.1:8080` with `nc`/`curl`. The separate VM procedure requires checking the real adapter name and using `netplan try` from a console before applying a static address.

## Version control implementation

### Objective

I used a local Git repository with a main branch, a focused Kubernetes feature branch, and a merge commit to preserve reviewable implementation history.

### Activities performed

I initialized `agriconnect/` as a separate repository, committed the API/container baseline to `main`, created `feature/kubernetes-deployment`, committed the Kubernetes manifest, merged it with `--no-ff`, and committed Linux/network scripts. I did not push to GitHub.

```bash
git status --short --branch
git branch -avv
git log --oneline --graph --all
```

### Evidence

```text
* d441e4b ops: add Linux service and network scripts
*   b4bfb3b merge: Kubernetes deployment manifests
|\
| * 6ea4960 feat: add secure Kubernetes deployment
|/
* fd27f59 feat: add AgriConnect API and container baseline
```

![Figure 4. Local Git branches and the feature-branch merge history.](../evidence/04-git-history.png)

### Results obtained

The project has a clean separation between baseline, Kubernetes feature, merge, and host operations commits. `.gitignore` excludes local API keys and environment files. The repository has no configured remote yet; the GitHub URL above is carried over from my earlier report and must be checked/published before submission.

### Verification performed

I inspected `git log --oneline --graph --all`, `git branch`, and `git status`. The branch and merge history exists locally. Remote accessibility and pushed commit contents are not verified.

## Containerization implementation

### Objective

I packaged the API and test suite in reproducible Docker images and ran the production image locally with reduced privileges and resource limits.

### Activities performed

I pinned Flask, Gunicorn, and transitive Python dependencies in `requirements.txt`. I created separate `test` and `runtime` Docker targets, set `USER 10001:10001`, added a health check, and launched the runtime with loopback-only port binding, read-only root filesystem, dropped capabilities, `no-new-privileges`, and CPU/memory/PID constraints.

```bash
docker build --target test -t agriconnect-api:test .
docker run --rm agriconnect-api:test
docker build --target runtime -t agriconnect-api:local .
./scripts/run-local.sh
docker ps --filter name=agriconnect-api
```

The key Dockerfile configuration is:

```dockerfile
FROM base AS runtime
ENV PORT=8080 APP_ENV=production
USER 10001:10001
EXPOSE 8080
HEALTHCHECK --interval=30s --timeout=3s --start-period=5s --retries=3 \
  CMD ["python", "-c", "import os, urllib.request; urllib.request.urlopen('http://127.0.0.1:' + os.getenv('PORT', '8080') + '/health', timeout=2)"]
CMD ["sh", "-c", "exec gunicorn --workers 1 --bind 0.0.0.0:${PORT} --access-logfile - --error-logfile - app:app"]
```

### Evidence

```text
Ran 10 tests in 0.148s
OK
AgriConnect started at http://127.0.0.1:8080
status=running uid=10001:10001 read_only=true dropped_caps=["ALL"] memory=268435456
```

![Figure 5. Successful Docker build and hardened running AgriConnect container.](../evidence/05-docker-container.png)

### Results obtained

The test and runtime image builds succeeded. The runtime container started and returned healthy JSON on port `8080`. The local launcher created a random API key under `~/.config/agriconnect/local-api-key` with mode `0600`; it did not place that key in Git or the report.

### Verification performed

I inspected only safe container fields (state, configured user, read-only-root flag, dropped capabilities, and memory limit), checked the `/health` endpoint, and read container logs. I did not dump environment variables or include the key in screenshots.

## Kubernetes orchestration implementation

### Objective

I prepared a Kubernetes workload with declarative configuration, stable in-cluster access, health probes, non-root security controls, and an initial replica count that can be scaled.

### Activities performed

I wrote `k8s/namespace.yaml` containing a Namespace, ConfigMap, two-replica Deployment, and ClusterIP Service. The Deployment reads the API key from a pre-created Secret, uses downward API fields for pod/node identity, disables service-account token mounting, and sets resource requests/limits, probes, a read-only root filesystem, a restricted seccomp profile, and dropped capabilities.

```yaml
spec:
  replicas: 2
  template:
    spec:
      automountServiceAccountToken: false
      securityContext:
        runAsNonRoot: true
        runAsUser: 10001
        seccompProfile:
          type: RuntimeDefault
      containers:
        - name: api
          image: agriconnect-api:local
          readinessProbe:
            httpGet:
              path: /health
              port: http
          env:
            - name: AGRI_API_KEY
              valueFrom:
                secretKeyRef:
                  name: agriconnect-api-secret
                  key: api-key
```

I parsed the YAML locally and confirmed all four resource kinds and the two-replica image reference. My current `kubectl` has no context, so I did not apply, scale, or claim a running Kubernetes Deployment.

### Evidence

```text
Kubernetes YAML parsed: Namespace, ConfigMap, Deployment, Service
error: current-context is not set
```

![Figure 6. Kubernetes rollout and Service after deployment to Minikube.](../evidence/06-kubernetes-rollout.png)

![Figure 7. Four Ready replicas and a successful Service port-forward after scaling.](../evidence/07-kubernetes-scale.png)

### Results obtained

The declarative YAML is present and parses successfully. The running cluster result, pod readiness, Service traffic, and scale-up to four replicas remain unverified. The manifests deliberately avoid embedding a usable API credential; the operator creates a random Kubernetes Secret at deploy time.

### Verification performed

I validated YAML syntax/resource shape with PyYAML. A real verification requires `minikube start`, `kubectl apply`, `kubectl rollout status`, `kubectl get pods/services`, port-forward plus `curl`, and `kubectl scale --replicas=4`. The exact commands are in the evidence guide.

## Testing and validation

### Objective

I tested the API contract, authorization, stock constraints, container readiness, network availability, and a small local response-time sample.

### Activities performed

I ran ten `unittest` cases inside the Docker test target. They cover health, cooperative filtering, single/missing produce, missing API key, valid order creation/stock decrement, invalid quantities, stock overrun, protected order listing, instance metadata, and refusal to start without a configured key. I separately called the running container over HTTP and ran a 40-request, eight-client health sample.

### Evidence

```text
Ran 10 tests in 0.264s
OK
GET /health                         -> HTTP 200
GET /api/produce?cooperative=Huye   -> HTTP 200, count=1
POST /api/orders (valid key)        -> HTTP 201, ORD-0001, total_rwf=1350
POST /api/orders (no key)           -> HTTP 401
```

![Figure 8. HTTP functional checks with a valid order and rejected unauthenticated request.](../evidence/08-api-tests.png)

The observed performance sample was:

```text
requests=40 concurrency=8 successful=40
latency_ms min=6.82 mean=15.48 p50=10.04 p95=43.43 max=45.34
```

![Figure 9. Measured local health-endpoint sample; values are indicative of this WSL2/Docker run only.](../evidence/09-performance.png)

### Results obtained

All ten focused tests passed. The service returned expected health, filter, order and authorization responses. The single performance sample had 40/40 successful responses and a 60.44 ms p95 on this host. It is not a production capacity benchmark.

### Verification performed

I verified JSON/status behavior in the tests and against the live container, confirmed a listener on `127.0.0.1:8080`, and checked the Docker health endpoint. Kubernetes rollout and scale validation remain pending because the host has no Kubernetes context.

## Challenges encountered and solutions applied

1. **The starter directory contained a different classroom application.** I kept it untouched and created a dedicated `agriconnect/` project matching the existing AgriConnect report.
2. **The first Docker test build could not see the tests.** The `.dockerignore` initially excluded `tests/`; I removed that rule and rebuilt the test target, after which all ten tests passed.
3. **The supplied report described an Ubuntu VM, while the actual shell is WSL2.** I recorded the observed `DESKTOP-6F79AK4` hostname/address and kept `192.168.56.0/24` as a separate VM plan instead of spoofing identity or changing WSL networking.
4. **The host had no Kubernetes context.** I created and parsed the manifests, recorded the blocker, and documented Minikube commands without inventing pod/scale output.
5. **The host Python lacked pip/Flask.** I built and tested inside Docker, so the project dependencies remain isolated from system Python.
6. **The API contains mutable inventory/order state.** I used a process-local lock and rejected over-stock orders, but explicitly documented that multi-pod in-memory state is not durable or consistent. A shared transactional database is required before production.
7. **Kubernetes requires a credential.** I configured the manifest to read a Secret and documented a deployment command that generates the key without printing or committing it; I did not yet deploy that Secret to a cluster.

## Reflection and lessons learned

I learned to treat evidence as part of implementation: I kept the real WSL identity separate from the planned VM topology, and I did not claim a cluster rollout without a configured cluster. I also learned that scaling stateless API processes is not equivalent to scaling a stateful order system. My next production step would be a managed database with transactional inventory updates, durable orders, backups, and integration tests against the database. I would then add CI image scanning, immutable image digests, Kubernetes NetworkPolicy, and a tested recovery procedure.

## Conclusion

I delivered a working AgriConnect API, Docker test/runtime images, automated tests, a local container deployment, network checks, Kubernetes manifests, Linux service/account automation, and a real local Git branch/merge history. Ten tests passed and the live HTTP checks behaved as designed.

This report is not ready to submit as the final evidence PDF until I add the real numbered screenshots, run the host-level account/network steps on the intended Ubuntu VM if available, deploy and scale the Kubernetes workload on Minikube, and publish the implementation to an assessor-accessible GitHub repository. I must update this report only with the outputs I actually obtain.
