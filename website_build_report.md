# ChainGuard-TRACE Website Build Report

**Branch:** `feature/website`  
**Date:** 2026-12-11  
**Status:** Build complete through Phase 9; **NOT LAUNCHED** (persistent `"DEMO, NOT LAUNCHED"` banner active until `docs/LAUNCH_CHECKLIST.md` is cleared).

---

## 1. Built vs. Hidden vs. Deferred

| Feature / Surface | Status | Notes & Decision Reference |
|---|---|---|
| **Public Landing Page** (`web/src/pages/LandingPage.tsx`) | **BUILT** | Hero, what it is/is not, tools summary, Evaluation Cards, per-step shift SVG + data table, negative results (H1, H2, H3, Engine W, E11), synthetic Evidence example, FAQ, DPDP privacy/terms/takedown (`DRAFT`), SEO (`robots.txt`, `sitemap.xml`, `social-card.svg`). |
| **Benchmark Explorer** (`/v1/public/benchmark/*`, `/v1/public/score`) | **BUILT** | Shows `txId`, `time_step`, calibrated score, abstention, drift status, feature-index attribution, and capped 1-hop subgraph. No raw feature vectors, no bulk export, dataset annotations hidden by default (`Decision D-28`). |
| **Model Lab** (`/v1/public/lab/comparison`) | **BUILT** | Manifest-generated Evaluation Cards, per-step shift chart, negative results; GraphSAGE/hybrid labeled `"lower-performing comparison"` (`Decision D-29`). |
| **Try Your Own Data — Rows** (`/v1/public/score/rows`) | **BUILT** | 165-feature schema validation, 50-row cap, OOD abstention (`ood_abstain`), CSV-injection-safe export. |
| **Try Your Own Data — Graph** | **DEFERRED / HIDDEN** | Deferred until an audited inductive GNN artifact exists (`Decision D-29`). |
| **Heuristics Lab** (`/v1/heuristics`, `/v1/public/heuristics`) | **BUILT** | Real detector runner (`runner.py`) for common-input grouping, CoinJoin, taint (`haircut`/`poison`/`fifo`), monotonic peel chain, fan-in/out, and drift, with `pattern_status` and manifest-backed Evaluation Cards. |
| **Live On-Chain Check & Public Source Matches** (`/v1/public/live/*`) | **BUILT (Provider-Gated)** | SSRF-safe Esplora client with TTL cache & circuit breaker; BTC-only; exact-match address-only public lists (ships empty); Live Model disabled (`Decision D-25`). |
| **Track L (Live Model)** | **DEFERRED (Path B)** | Displays `"Experimental live model: not enabled: no validated model for current chain data"` (`Decision D-25`). |
| **Elliptic++ Serving** | **EXCLUDED** | Private research use only (`Decision D-27`). |
| **Optional Accounts, API Keys & Opt-In Sessions** | **BUILT** | SQLite `TraceStore`, PBKDF2-HMAC-SHA256, 18+ & DPDP consent, revocable `cg_*` keys, per-item/bulk delete, export, account deletion (`Decision D-30`). |
| **Grounded Reports UI** | **HIDDEN** | `/v1/report` API exists; UI stays hidden per `D-23` until full adversarial verifier suite gate is wired in CI. |
| **Containers & CI** | **BUILT** | `deployment/Dockerfile.web`, `deployment/Caddyfile`, `docker-compose.yml`, `.github/workflows/test.yml`, `scripts/seed_demo.py`. |

---

## 2. Verification Results
- **Python Test Suite:** `97 passed, 7 warnings` (`.venv/bin/pytest tests/ -q`), covering unit, leakage, contract (`test_api_security.py`, `test_web_copy_and_claims.py`), regression, and integration (`test_phase2_backend_endpoints.py`, `test_accounts_and_public_routes.py`).
- **Linter & Typecheck:** `ruff check` clean (`0` errors); `tsc --noEmit && vite build` clean (`246.45 kB` JS / `74.71 kB` gzip).

---

## 3. Open Items (Tracked in `docs/LAUNCH_CHECKLIST.md`)
- Counsel/owner confirmation of Elliptic `CC BY-NC-ND 4.0` demo terms & annotation display (`D-28`).
- Legal review of `docs/PRIVACY_DRAFT.md` and `docs/TERMS_DRAFT.md`, Gazette verification of DPDP Rules 2025 dates (`D-30`), and real takedown contact address.
- Provider terms check for `CHAINGUARD_ESPLORA_URL`, secret/dependency scans, backup/restore drill, and Lighthouse mobile/accessibility audit on a running preview.
