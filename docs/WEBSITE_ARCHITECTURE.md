# ChainGuard-TRACE Web Architecture

## 1. Overview
- **Frontend (`web/`):** React 19 + TypeScript + Vite, local-bundled (no runtime CDN), dark/light theme, WCAG 2.2 AA baseline, generated claims data (`web/src/generated/claimsData.json`) built from clean-`HEAD` experiment manifests (`scripts/generate_web_claims.py`).
- **Backend (`api/`):** Python 3.12 typed HTTP API (`api/server.py`, `api/routes_public.py`, `api/artifact_loader.py`) serving both `/v1/*` JSON endpoints and the built `web/dist/` static bundle.
- **Storage (`src/chainguard_trace/storage/db.py`):** SQLite for local/single-VPS testing (PostgreSQL-ready schema) storing optional accounts, PBKDF2-HMAC-SHA256 password hashes, hashed revocable API keys, opt-in saved sessions, and non-PII audit metadata.

## 2. Route Surface
- **Anonymous Rate-Limited Check Center (`/v1/public/*`):**
  - `GET /v1/public/lab/comparison` — Audited model comparison, per-step shift, negative results.
  - `GET /v1/public/benchmark/browse` & `GET /v1/public/benchmark/subgraph/<tx_id>` — Capped Elliptic `txId`s and 1-hop neighborhoods (no raw features, annotations hidden by default per `D-28`).
  - `POST /v1/public/score` — Ephemeral `EvidenceObject` v1.1 scoring for Elliptic `txId`s.
  - `GET /v1/public/score/rows/template` & `POST /v1/public/score/rows` — 165-feature CSV/JSON scoring with OOD abstention (`ood_abstain`).
  - `GET /v1/public/heuristics` & `POST /v1/public/heuristics` — Real structural detectors with manifest-backed Evaluation Cards.
  - `GET /v1/public/live/status` & `POST /v1/public/live/check` — SSRF-safe Esplora lookup + Pattern Status + exact-match Public Source Matches; Live Model disabled (`D-25`).
- **Authenticated / Account Routes:**
  - `POST /v1/auth/register`, `POST /v1/auth/login`
  - `GET/POST /v1/account/sessions`, `POST /v1/account/sessions/delete`, `GET/POST /v1/account/api-keys`, `GET /v1/account/export`, `POST /v1/account/delete`
  - `GET /v1/models`, `POST /v1/score`, `GET /v1/evidence/<case_id>`, `POST /v1/report`, `POST /v1/admin/public-lists`
