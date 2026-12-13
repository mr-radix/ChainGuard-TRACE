# System Architecture

ChainGuard-TRACE separates offline benchmark training, calibrated serving, structural graph heuristics, optional live Bitcoin fact lookup, and the web interface into distinct layers.

## Components

| Component | Location | Responsibility |
|---|---|---|
| **Web Frontend** | `web/` | React 19 + TypeScript + Vite app. Self-hosted bundle with zero third-party runtime requests. |
| **HTTP API** | `api/server.py`, `api/routes_public.py` | Serves `/v1/*` JSON endpoints, static `web/dist/` assets, CSP headers, and per-IP rate limiting. |
| **Strict Input Validation** | `api/validation.py` | Per-route allowlist schemas rejecting unknown keys, score-like keys, and non-BTC chains with HTTP 422. |
| **Artifact Loader** | `api/artifact_loader.py` | Verifies SHA-256 checksums against an allowlist before loading `artifacts/release/` models. |
| **Core Package** | `src/chainguard_trace/` | Calibration, abstention, drift detection, fusion, forensics, evidence schema, and reporting verifier. |
| **Storage** | `src/chainguard_trace/storage/db.py` | SQLite (PostgreSQL-ready) store for optional accounts, API key hashes, opt-in sessions, and non-PII audit logs. |
| **Launch Guards** | `src/chainguard_trace/ops/launch_guards.py` | Production startup validator blocking placeholder contacts, missing CSP, or unapproved feature flags. |

## Data Flow

```text
[Browser / API Client]
   |
   |--> Anonymous /v1/public/* (in-memory only, 0s query retention)
   |       |-- Benchmark Explorer -> capped Elliptic txIds (no raw feature vectors)
   |       |-- Score / Row Upload -> api/validation.py -> XGBoost + Platt -> AbstentionPolicy -> EvidenceObject v1.1
   |       |-- Pattern Lab        -> structural heuristics -> pattern status only
   |       |-- Live Check         -> EsploraProvider (SSRF-safe) -> chain facts + pattern status (Live Model disabled)
   |
   |--> Authenticated /v1/account/* & /v1/score
           |-- PBKDF2-HMAC-SHA256 auth / hashed API keys
           |-- Opt-in saved sessions, data export, cascade deletion
```

## Where Guarantees Are Enforced

- **Provenance & Schema:** `src/chainguard_trace/evidence/` and `src/chainguard_trace/schema/` require every scored output to carry model ID, version, data source, calibration status, and non-claims. Component scores without provenance are rejected.
- **Abstention:** `src/chainguard_trace/uncertainty/` enforces `insufficient_evidence`, `unreliable_period`, and `ood_abstain` when inputs are out-of-distribution or fall in post-shift steps (`>= 43`).
- **Input Allowlisting:** `api/validation.py` rejects unknown fields, prototype-pollution keys, and score-like keys (`score`, `risk_score`, `probability`, etc.) on all JSON/CSV endpoints.
- **Artifact Verification:** `api/artifact_loader.py` refuses tampered or unlisted model artifacts at startup.
- **Honest Live Separation:** `src/chainguard_trace/live/` runs only facts, pattern status, and exact-match public-list address lookups. Live ML scoring remains disabled unless pre-registered gates pass.

## Offline vs. Provider-Dependent Behavior

- **Runs Offline:** All benchmark exploration, Model Lab charts, Break-It Labs, Row Scoring, Pattern Lab heuristics, documentation portal, and paper page run without external network access.
- **Requires Configured Provider (`CHAINGUARD_ESPLORA_URL`):** Live On-Chain Check transmits only the queried Bitcoin transaction ID or address to the configured Esplora-compatible endpoint. If unset, Live Check stays disabled.
