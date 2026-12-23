# ChainGuard-TRACE

**Bitcoin Transaction-Graph Risk Analysis, Temporal Evaluation, and Evidence-Linked Tracing**

[![Python](https://img.shields.io/badge/Python-3.12-blue.svg)](https://www.python.org/)
[![PyTorch](https://img.shields.io/badge/PyTorch-GNN-ee4c2c.svg)](https://pytorch.org/)
[![XGBoost](https://img.shields.io/badge/XGBoost-Tabular-green.svg)](https://xgboost.readthedocs.io/)
[![Tests](https://github.com/mr-radix/ChainGuard-TRACE/actions/workflows/test.yml/badge.svg)](https://github.com/mr-radix/ChainGuard-TRACE/actions/workflows/test.yml)
[![License](https://img.shields.io/badge/License-Non--Commercial-red.svg)](LICENSE)

**ChainGuard-TRACE** is a research system for Bitcoin transaction-graph risk scoring. It generates calibrated, source-linked risk leads for human review and measures when those scores hold up, or fail, over time.

> **Core Thesis:** *Graph and temporal models can add value in some periods, but a risk system must be tested on future periods, abstain when evidence is thin, and tie every claim to reproducible manifests.*

---

## Standing Non-Claims

1. Outputs are **risk assessments and investigative leads**, never findings of fact.
2. Dataset labels are annotations from a data provider, not ground truth about criminal behavior.
3. Clusters and heuristics are probabilistic; they can be wrong, especially with CoinJoin, PayJoin, or custodial wallets.
4. Performance on historical benchmarks does not predict performance on future or live data.
5. **Only Bitcoin on the listed datasets is validated** (other chains in `src/multichain_pipeline.py` are schema normalization only).

---

## Repository Layout (Backend & Frontend)

The codebase separates the Python API/ML backend from the React/Vite frontend so you can run or host them together or on separate providers:

```text
ChainGuard-TRACE/
├── api/                          # Backend: HTTP REST server, validation, artifact loader
├── src/chainguard_trace/         # Backend: ML models, calibration, abstention, drift, reporting
├── configs/                      # Backend: splits, dataset manifest, model & serving configs
├── experiments/                  # Backend/Research: clean-HEAD JSON manifests (phase2..phase7)
├── artifacts/                    # Backend: SHA-256 allowlisted runtime weights & SQLite store
│
├── web/                          # Frontend: React 19 + TypeScript + Vite SPA
│   ├── src/                      # Pages (Landing, Playground, Paper, Docs, Evidence, Legal)
│   ├── public/                   # Static assets, paper figures, downloadable PDFs/TeX/MD
│   ├── vercel.json               # SPA rewrite rules for Vercel
│   └── public/_redirects         # SPA rewrite rules for Netlify / Cloudflare Pages
│
├── deployment/                   # Hosting configs
│   ├── Dockerfile.backend        # Standalone backend container (Python 3.12)
│   ├── Dockerfile.frontend       # Standalone frontend container (Node build -> Nginx)
│   ├── Dockerfile.web            # Single-container combined image (Backend + web/dist)
│   ├── nginx.frontend.conf       # Nginx SPA fallback and security headers
│   └── Caddyfile                 # Reverse proxy + automatic TLS for Docker Compose
├── docker-compose.yml            # Multi-service stack: backend + frontend + caddy
├── .env.example                  # Root environment template (backend + proxy + build args)
│
├── paper/                        # Preprint manuscript (main.tex, main.md, figures, refs.bib)
├── docs/                         # Technical docs, claims register, and decisions log
├── research/                     # Retired Engine W benchmark (research/engine_w/)
└── tests/                        # Unit, leakage, integration, contract, and regression suites
```

---

## Local Development

### 1. Backend Setup

```bash
git clone https://github.com/mr-radix/ChainGuard-TRACE.git
cd ChainGuard-TRACE
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.lock.txt
```

Start the API server on `http://127.0.0.1:8090`:

```bash
CHAINGUARD_TRACE_API_TOKEN=dev-token python3 -m api.server
```

### 2. Frontend Setup

In a second terminal:

```bash
cd web
npm ci
npm run dev
```

Vite runs on `http://localhost:5173` and proxies `/health` and `/v1/*` to `http://127.0.0.1:8090` (configured in `web/vite.config.ts`).

---

## Hosting & Deployment

You can host ChainGuard-TRACE in three ways depending on your infrastructure.

### Option A: Docker Compose (Backend + Frontend + Caddy TLS)

Runs `backend`, `frontend`, and `caddy` as separate containers behind a single domain:

```bash
cp .env.example .env
# Edit .env: set DOMAIN, CHAINGUARD_TRACE_API_TOKEN, and optional CHAINGUARD_ESPLORA_URL
docker compose up --build -d
```

Caddy routes `/health` and `/v1/*` to `backend:8090` and all other paths to `frontend:80`.

### Option B: Split Hosting (Frontend & Backend on Separate Hosts)

Host the static frontend on Vercel, Netlify, Cloudflare Pages, or Nginx, and host the Python backend on Railway, Render, Fly.io, Cloud Run, or a VPS.

1. **Deploy the Backend** using `deployment/Dockerfile.backend`:
   - Exposes port `$PORT` (defaults to `8090`) and binds to `CHAINGUARD_HOST=0.0.0.0`.
   - Set `CHAINGUARD_CORS_ORIGINS` to your frontend URL (for example `https://your-app.vercel.app`).
   - Set `CHAINGUARD_TRACE_API_TOKEN` for authenticated endpoints and `CHAINGUARD_DB_PATH` (if persisting SQLite to a volume).
2. **Deploy the Frontend** from `web/`:
   - Build command: `npm ci && npm run build`
   - Output directory: `web/dist`
   - Set build-time env var `VITE_API_BASE_URL` to your backend URL (for example `https://api.your-domain.com`).
   - `web/vercel.json` and `web/public/_redirects` handle client-side routing fallback automatically.

### Option C: Single Combined Container

If you prefer a single container where `api.server` serves both the REST API and `web/dist`:

```bash
docker build -f deployment/Dockerfile.web -t chainguard-trace .
docker run -p 8090:8090 -e CHAINGUARD_HOST=0.0.0.0 -e CHAINGUARD_TRACE_API_TOKEN=dev-token chainguard-trace
```

---

## Environment Variables

| Variable | Scope | Default | Purpose |
|---|---|---|---|
| `CHAINGUARD_HOST` | Backend | `127.0.0.1` (`0.0.0.0` in Docker) | Bind address for `api.server` |
| `PORT` | Backend | `8090` | Listen port (`PORT` or `CHAINGUARD_PORT` overrides `serving.json`) |
| `CHAINGUARD_CORS_ORIGINS` | Backend | `http://localhost:8090,...` | Comma-separated allowed frontend origins for CORS |
| `CHAINGUARD_TRACE_API_TOKEN` | Backend | *(unset)* | Admin bearer token for protected `/v1/*` routes |
| `CHAINGUARD_DB_PATH` | Backend | `:memory:` | SQLite path for user/session/API-key persistence |
| `CHAINGUARD_ESPLORA_URL` | Backend | *(unset)* | Optional Esplora base URL for Live On-Chain Check facts |
| `VITE_API_BASE_URL` | Frontend (build) | *(empty / same-origin)* | Backend base URL when frontend is hosted separately |
| `DOMAIN` | Caddy | `localhost` | Public domain for automatic TLS in `docker-compose.yml` |

---

## Key Empirical Findings

All metrics below trace to clean-HEAD manifests under `experiments/phase*/manifest.json` and `docs/CLAIMS.md`.

| Component | Status | Summary |
|---|---|---|
| **Tabular vs. GNNs (`E2`, `E3`, `E6`)** | **H1 & H2 Negative** | On Elliptic chronological splits (`1..34` train, `35..39` val, `40..49` test; `D-26` leakage caveats), XGBoost AP `0.6744` (engineered) / `0.6719` (native) beats static GraphSAGE (`0.4235 ± 0.0365`) and temporal `HybridGatedModel` (`0.5248 ± 0.0533`, `0/4` rolling windows). |
| **Regime Shift & Drift (`E5`, `H3`)** | **H3 Negative** | XGBoost AP drops from `0.8870` (steps `40..42`) to `0.0387` (steps `43..49`). Feature-mean drift did not fire before step 43 (`first_alert_step=None`); Score PSI crossed `0.25` at step 43. |
| **Calibration & Abstention (`E7`, `H4`)** | **Supported at 0.50 Cov** | Platt scaling lowers ECE from `0.0479` to `0.0242` (Isotonic `0.0183`). Abstention cuts selective risk at `0.50` coverage (`0.0073` vs `0.0281`). |
| **Heuristics & Elliptic++ (`E11`, `E13`)** | **Negative / Private** | Standalone `fanout_ge_10` scored `0.0000` precision and recall. Address-disjoint Elliptic++ Actor XGBoost reached `0.2693` AP (private research only per `D-27`). |
| **Grounded Reporting (`E14`, `H6`)** | **H6 Supported** | Deterministic `verify_report` reduced unsupported LLM claims from `1.0000` (`S1`) and `0.9056` (`S2`) to `0.0000` (`S3`) across `n=30` test cases. |
| **Engine W (BitcoinHeist)** | **Retired (`research/engine_w/`)** | Temporal evaluation (`2016–2017`) yielded `0.0318` PR-AUC vs `0.0256` base rate (>96% false alarms). |

---

## REST API Endpoints

| Method | Endpoint | Access | Description |
|---|---|---|---|
| `GET` | `/health` | Public | Service health, live-scoring status, and `STANDING_NON_CLAIMS` |
| `GET` | `/v1/public/lab/comparison` | Public | Audited model comparison, per-step shift, and negative results |
| `GET` | `/v1/public/benchmark/browse` | Public | Capped Elliptic `txId`/step index (no raw feature vectors) |
| `POST` | `/v1/public/score` | Public | Ephemeral `EvidenceObject` scoring for an indexed Elliptic `txId` |
| `POST` | `/v1/public/score/rows` | Public | Score up to 50 CSV/JSON rows with OOD abstention |
| `POST` | `/v1/public/heuristics` | Public | Run descriptive structural detectors on a submitted graph |
| `GET` | `/v1/models` | Authenticated | List SHA-256 allowlisted models |
| `POST` | `/v1/score` | Analyst / Admin | Score indexed BTC transaction ID and store `EvidenceObject` |

See [docs/api.md](docs/api.md) for full request and response schemas.

---

## Datasets

See [docs/data/MANIFEST.md](docs/data/MANIFEST.md) for SHA-256 checksums, row counts, and source URLs.

| Dataset | Role | Scale | Expected Path |
|---|---|---|---|
| **Elliptic** | Primary benchmark (tx-level) | 203,769 nodes, 234,355 edges, 49 steps | `Dataset/Elliptic/` |
| **Elliptic++** | Secondary benchmark (private research) | 203,769 txs (182 feats), 822,942 addresses | `Dataset/Elliptic++ Dataset/` |
| **BitcoinHeist** | Retired negative result (Engine W) | 2,916,697 rows (2,631,095 addresses) | `Dataset/Bitcoin Heist Ransomware Address/BitcoinHeistData.csv` |

---

## Testing & Verification

```bash
# Backend unit, integration, leakage, and contract tests
pytest tests/ -q

# Frontend typecheck, production build, and unit tests
npm --prefix web run build
node --test web/tests/northline.test.ts
```

---

## Documentation & Paper

- **Preprint (Zenodo DOI):** [10.5281/zenodo.25561728](https://doi.org/10.5281/zenodo.25561728)
- **Paper:** [paper/main.tex](paper/main.tex) | [paper/main.md](paper/main.md)
- **Docs Index:** [docs/index.md](docs/index.md)
- **Claims Register:** [docs/CLAIMS.md](docs/CLAIMS.md)
- **Decisions Log:** [docs/DECISIONS.md](docs/DECISIONS.md)
- **Dataset Manifest:** [docs/data/MANIFEST.md](docs/data/MANIFEST.md)
- **Contact (Security, Takedown & Inquiries):** [https://mrradix.in/#signal](https://mrradix.in/#signal)

---

## License

This project is licensed under the **Non-Commercial Personal & Educational Use License**.
Permission is granted strictly for personal, educational, testing, research, and demonstration purposes only. Commercial use, commercial distribution, paid services, or integration into commercial products is prohibited without prior written consent from [@mr-radix](https://github.com/mr-radix).

See [LICENSE](LICENSE) for full details.
