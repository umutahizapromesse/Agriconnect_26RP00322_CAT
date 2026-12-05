# AgriConnect Rwanda

AgriConnect is a small produce marketplace for Rwandan farmer cooperatives and buyers. It includes a responsive website, buyer/farmer accounts, account settings, 20 seeded produce listings, stock-checked orders, and a compatible REST API. SQLite stores accounts, listings, orders, and stock. The demo is intended for learning and local use, not as a production service.

## What is included

- Flask marketplace website, secure password-based registration/login and settings, farmer inventory tools, and REST API with focused `unittest` cases.
- Pinned Python dependencies and a native Windows PowerShell development runner.
- Existing container, Kubernetes, and Linux service artifacts, to be aligned after local verification.
- Network plan, operator instructions, and an evidence-first assessment report.

## API

| Method and path | Purpose | Authentication |
|---|---|---|
| `GET /health` | Container/orchestrator health check | None |
| `GET /api/produce` | List seeded produce | None |
| `GET /api/produce?cooperative=Huye` | Filter produce by cooperative | None |
| `GET /api/produce/PRD-001` | Read one item | None |
| `POST /api/orders` | Place an order and decrement demo stock | `X-API-Key` |
| `GET /api/orders` | List orders | `X-API-Key` |
| `GET /api/info` | Report environment, pod/host instance, and node | None |

Orders must contain a JSON object with a `product_id` and positive integer `quantity`. A missing/bad API key receives `401`, a missing product receives `404`, malformed order data receives `400`, and an order larger than available stock receives `409`.

## Run locally on Windows (no Docker)

Run from the project directory in PowerShell:

```powershell
.\scripts\run-local.ps1
```

The runner creates a `.venv`, installs the pinned requirements, and stores local secrets under `%LOCALAPPDATA%\AgriConnect` (not in the repository). SQLite data is stored in the ignored `instance` folder. Keep the PowerShell window open while using the app; press **Ctrl+C** there to stop it.

To run tests without Docker:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

Open [http://127.0.0.1:8080](http://127.0.0.1:8080) to use the marketplace. Register as a buyer to place orders and review order history; register as a farmer/cooperative to publish produce and manage stock. Passwords are stored as salted scrypt hashes. Browser form submissions use session-bound CSRF tokens, session cookies are HTTP-only with SameSite=Lax, and authenticated pages are not cached so signing out and pressing Back requires signing in again. The local development server binds only to `127.0.0.1`.

## Deployment status

The existing Docker, Kubernetes, and Linux service files still reflect the earlier API-only version. They are intentionally not part of this native Windows run; update and validate them after the website and account flows are confirmed locally.

## Network plan

| Component | Planned training VM address | Protocol/port | Actual development environment |
|---|---|---|---|
| Host-only gateway | `192.168.56.1/24` | — | WSL-managed |
| Ubuntu application node | `192.168.56.10/24` | SSH `22/tcp`; API `8080/tcp` inside the host-only lab | `DESKTOP-6F79AK4`, dynamic WSL `eth0`; inspect with `ip -brief address` |
| Admin workstation | `192.168.56.20/24` | SSH and HTTP client | Windows/WSL host |
| Minikube node | Minikube-assigned address | Kubernetes control plane; Service port `80` | No Kubernetes context until Minikube is started |
| API client | `127.0.0.1` | `8080/tcp` | Loopback-only native Flask development server |

The `192.168.56.0/24` plan is the report's isolated VM network, not an address configured on this WSL2 host. Do not assign a static IP to WSL's managed adapter. Port-forwarding is deliberately local-only; only allow SSH/API from a trusted lab subnet if using a separate VM.

## Linux and networking checks

```bash
id
hostname
uname -a
ip -brief address
ip route
ss -ltn
./scripts/network-check.sh
docker ps --filter name=agriconnect-api
```

See [`docs/evidence-commands.md`](docs/evidence-commands.md) for numbered screenshot and terminal-output capture steps. See [`docs/report.md`](docs/report.md) for the assessment report draft and clearly marked evidence still needed on the assessor-facing repository/cluster.

## Git and publishing

This directory is a separate local Git repository. The existing CAT 1 report lists `https://github.com/umutahizapromesse/UMUTAHIZA_PROMESSE_CAT_PRACTICAL_REPOSITORY`; no remote push has been performed. Before submission, confirm the required repository is accessible, add this project to that repository (or configure an authorized remote), push the final branch, and update the report link if needed. Never commit generated keys, screenshots containing secrets, or local evidence logs.

## Report export

The report Markdown is `docs/report.md`. After adding the genuine screenshots under `evidence/`, render and open the print-ready HTML:

```bash
python3 scripts/render-report.py
explorer.exe "$(wslpath -w docs/report.html)"
```

In the browser, use **Print → Save as PDF**, enable background graphics, and save the final file as `26RP00322_CAT1.pdf`. Re-render after each screenshot is added; the HTML marks missing screenshots as pending instead of inventing images.
