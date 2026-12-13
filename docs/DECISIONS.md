# ChainGuard Project Decisions Log

This document records architectural, strategic, and governance decisions made by project owners and lead engineers. Each entry records the decision, rationale, evidence references, author/decider, and resulting engineering consequences.

---

## 2026-10-16: Strategic Product Scope & Licensing Baseline (D-1, D-2, D-10)

### Decision D-1: Product Direction & Engine Scope
- **Date**: 2026-10-16
- **Decided By**: Repository Owner
- **Decision (Verbatim)**:
  > "Option B. Contract security analysis (Engine C) is the product. Engine W (wallet risk) stays in the repo as a research benchmark only: not served, not marketed, not part of any commercial offering."
- **Rationale**:
  Rigorous empirical evaluation of Engine W under `docs/EVAL_PROTOCOL_engine_w.md` demonstrated that the 24-hour tabular address heuristics in BitcoinHeist achieve minimal lift over simple heuristics on held-out temporal data (PR-AUC 0.0318 vs 0.0256 base rate; +0.0031 over a 1-line income rule). At operational thresholds, over 96% of alerts are false alarms, and historical decision thresholds collapse when transferred forward in time. Turning wallet risk into a reliable commercial SaaS product would require building live node ingestion, graph neural networks, and peel-chain tracking from scratch (P2-09, Extra Large), plus commercial data licensing (D-10). Option B focuses 100% of product, platform, and security engineering resources onto smart-contract security analysis (Engine C), which has clear commercial demand from protocols and auditors.
- **Evidence References**:
  - Evaluation Report: `docs/EVAL_REPORT_engine_w.md`
  - Model Card: `docs/MODEL_CARD_engine_w.md`
  - Phase 1 & 2 Manifests: `artifacts/eval_full_phase1/manifest.json`, `artifacts/eval_full_phase2/manifest.json`
- **Consequences**:
  1. **Engine C** is the sole product offering for the ChainGuard SaaS platform.
  2. **Engine W** is retired from production serving and commercialization. It remains in the repository as a reproducible research benchmark; its code in `src/`, evaluation suite in `src/training/`, data loaders, and tests are preserved.
  3. **Tasks Dropped from Deliverable**:
     - `P0-05` (Artifact integrity & safe loading for Engine W, Medium): Dropped.
     - `P0-06` (Interim hardening of legacy demo): Replaced with "retire the demo" (owner suspends Render service; repo consolidation in P0-08 decommissions demo serving).
     - `P2-09` (Engine W v2 real signals end-to-end, Extra Large): Dropped.
  4. Platform roadmap focuses immediately on P0-13 (docs truth pass), P0-08 (repo consolidation), and the Engine C feasibility spike (`spikes/engine_c/`).

---

### Decision D-2: Codebase Licensing & Copyright
- **Date**: 2026-10-16
- **Decided By**: Repository Owner
- **Decision (Verbatim)**:
  > "The LICENSE file stays unchanged for now. Resolving commercial licensing is required before any paid launch and is the copyright holder's decision. Do not edit LICENSE."
- **Rationale**:
  Licensing changes are the sole legal prerogative of the copyright holder. The current non-commercial license remains effective throughout development and research. Commercial licensing will be formally resolved before any paid customer launch.
- **Evidence References**:
  - `LICENSE`
  - `UPDATE.md` Findings R2 & V-30
- **Consequences**:
  1. The `LICENSE` file remains byte-for-byte untouched.
  2. Contradictory statements in documentation (e.g. claiming "MIT License" in `README.md:204` or marketing badges) will be excised during `P0-13`, explicitly clarifying that the repository is licensed under the non-commercial terms in `LICENSE`.

---

### Decision D-10: Dataset Licensing & Model Commercialization
- **Date**: 2026-10-16
- **Decided By**: Repository Owner
- **Decision (Verbatim)**:
  > "Engine W and the BitcoinHeist/Elliptic datasets stay research-only and non-commercial until the dataset terms are checked."
- **Rationale**:
  The BitcoinHeist and Elliptic datasets originate from academic research groups. Upstream commercial use rights for trained model artifacts have not been verified. Keeping Engine W strictly non-commercial and research-only eliminates legal and intellectual property exposure.
- **Evidence References**:
  - `src/data_loading.py:42`
  - `docs/EVAL_PROTOCOL_engine_w.md:202`
  - `docs/MODEL_CARD_engine_w.md` Section 2.1
- **Consequences**:
  1. No model trained on BitcoinHeist or Elliptic will be served in production or included in a paid tier.
  2. Datasets and evaluation artifacts remain strictly within research and evaluation scopes.

---

### Status of Remaining Decisions (Appendix B)
All remaining decisions keep their Appendix B defaults and remain open until their corresponding tasks begin:
- **D-3** (Backend framework): Open (Default: FastAPI; needed before P0-07)
- **D-4** (Hosting for sandboxed workers): Open (Default: microVM / gVisor isolation; needed before P1-02)
- **D-5** (Billing provider & MoR): Open (Default: Hosted checkout / MoR; needed before P1-08)
- **D-6** (AI provider & data policy): Open (Default: Provider-neutral, no training on user code, org opt-out; needed before P1-10)
- **D-7** (Auth provider): Open (Default: First-party + OAuth/TOTP; needed before P0-11)
- **D-8** (Frontend framework): Open (Default: Vite + React + TypeScript; needed before P1-09)
- **D-9** (Human-led certification): Open (Default: No; automated results carry no certification; needed before public launch)

---

## 2026-12-10: ChainGuard-TRACE Phase 1 Compute, Tracking & Storage Plan (D-11, D-12, D-13)

### Decision D-11: Compute Budget & Hardware Tier
- **Primary Compute:** Local CPU (multi-seed tabular models, audits, feature engineering) and local GPU (RTX 2050-class laptop, full-batch small GNNs on Elliptic).
- **Cloud Fallback:** Only triggered in Phase 3 if Elliptic++ actor-graph neighbor sampling exceeds local VRAM/RAM budget (measured in Phase 3 week 1), with a strict per-experiment wall-clock cap.

### Decision D-12: Experiment Tracking & Reproducibility
- **Tracker:** Local JSON run manifests (`experiments/` and `artifacts/`) recording git commit, dirty flag, config hash, dataset manifest SHA-256, split ID, seeds, environment versions, and metrics.
- **Protocol Freeze:** All experiments reference `PROTOCOL.md` and versioned split files under `configs/splits/`.

### Decision D-13: Data & Artifact Storage
- **Raw Data:** Git-ignored under `Dataset/`, verified via `configs/data/dataset_manifest.json`.
- **Serving Registry:** `exported_models/` holds only validated, reproducible artifacts (currently empty by design after Phase 0).

---

## 2026-12-10: Post-Audit Remediation Decisions (D-14, D-15)

### Decision D-14: Public Deployment Suspension
- **Date:** 2026-12-10
- **Decision:** Suspend all public/Render deployments until Stage 3 serving wiring (`/v1/score` real inference, SHA-256 artifact allowlist enforcement, strict input schema) and Stage 6 re-audit (`RELEASE-READY`) complete.

### Decision D-15: Stage 3 Serving Scope, Champion & Framework
- **Serving Scope:** `/v1/score` scores **dataset-registered identifiers** (Elliptic `txId` / Elliptic++ `address`) from a local indexed feature store (no live-chain feature pipeline exists).
- **Champion Model:** Calibrated tabular model (`XGBoost` + Platt calibration + `AbstentionPolicy` + `StateAwareFusion`), not GNN (since H1 is negative).
- **Framework:** FastAPI + Uvicorn + Pydantic (pinned in `requirements.txt` and `requirements.lock.txt`) or hardened typed handler, enforced by contract tests in CI.

### Decision D-16: Structure & Descoped Modules (Stage 5)
- **Date:** 2026-12-10
- **Decision:** `src/chainguard_trace/models/anomaly/` and `src/chainguard_trace/training/` are formally descoped from the `chainguard_trace` package (experiment orchestration lives in `scripts/run_phase*.py`; legacy anomaly code remains in `src/anomaly_detection.py` and Engine W in `research/engine_w/`). `dashboard/index.html` is designated a static prototype pending full frontend build.

---

## 2026-12-11: ChainGuard-TRACE Web Application & Track L Architecture Decisions (D-17 through D-24)

### Decision D-17: Web Stack & Schema Contract
- **Date:** 2026-12-11
- **Decision:**
  - **Frontend (`web/`):** TypeScript + React + Vite, with local-bundled visualization/charting/graph libraries (no runtime CDN), exact dependency pins, and TypeScript types generated from the backend schema with contract tests.
  - **Backend (`api/`):** Extend the existing typed Python API using FastAPI + Uvicorn + Pydantic (matching `D-15`), versioned `/v1/*` routes, strict input schemas rejecting caller-supplied score-like keys, and SSE (`/v1/live/stream`) with polling fallback.
- **Rationale:** Matches existing Python ML runtime (`XGBoost`, `PyTorch`, `EvidenceObject` v1) while providing OpenAPI-driven type generation, strict request validation, and fast static asset delivery.

### Decision D-18: Hosting & CPU Budget
- **Date:** 2026-12-11
- **Decision:** Target a small single-VPS Docker Compose deployment (multi-stage non-root containers, Caddy/Nginx reverse proxy with automatic TLS) and a managed container platform option, documented in `DEPLOY.md`.
- **Budget & Guardrails:** Precompute heavy audited experiment artifacts from clean-`HEAD` runs and serve from SHA-256 allowlisted files. Enforce per-request timeouts, bounded concurrency/job queue for graph/batch scoring, and strict node/edge/row caps so CPU inference remains responsive.

### Decision D-19: On-Chain Provider Approach
- **Date:** 2026-12-11
- **Decision:** Single configurable Esplora-compatible REST provider URL (`CHAINGUARD_ESPLORA_URL` env var) plus an optional local-node adapter.
- **Safety:** SSRF-safe (requests allowed ONLY to the configured provider host; no user-supplied URLs), short timeouts, response-size caps, bounded pagination and 1–2 hop expansion caps, TTL cache, and circuit breaker. The Live On-Chain Check tool is hidden in the UI if no provider is configured.

### Decision D-20: Authentication, Retention & Privacy
- **Date:** 2026-12-11
- **Decision:** Anonymous access with IP and token-bucket rate limits for Benchmark Explorer, Model Lab, Row/Graph Upload, Heuristics Lab, and rate-limited Live Check. Optional accounts (`viewer`/`analyst`/`admin`) with Argon2id/bcrypt password hashing, `HttpOnly`/`Secure`/`SameSite` cookies, CSRF protection, and revocable hashed API keys.
- **Retention:** Ephemeral processing by default (`"do not store my queries"` default). Uploaded/entered data is never stored unless a signed-in user explicitly saves a session, never logged (addresses/uploads/features excluded from logs), and never used to train, tune, or calibrate any model. Live results have no public shareable links.
- **Database:** SQLite for local dev, PostgreSQL for production, with versioned migrations.

### Decision D-21: Served Models & Artifacts
- **Date:** 2026-12-11
- **Decision:** All served model artifacts load exclusively through `VerifiedArtifactLoader` (SHA-256 allowlist; no `pickle`/`joblib` in the web tier).
  - **Benchmark / Upload Tabular:** Calibrated `XGBoost` + `PlattCalibrator` + `AbstentionPolicy` + `FeatureDriftDetector`/`ScoreDriftDetector`.
  - **User Graph Upload:** Audited inductive `GraphSAGE` only (transductive-only models excluded with explicit UI explanation), gated by graph-level OOD checks and strict node/edge caps.
  - **Retired:** `Engine W` (BitcoinHeist) remains unserved.

### Decision D-22: Licence Gate & Non-Commercial Demo Banner
- **Date:** 2026-12-11
- **Decision:** Keep the site 100% free, non-commercial, and research/testing-only per `LICENSE` and `D-10`. Display a persistent `"demo, not launched"` banner until all legal, dataset-terms, provider-terms, security, and Track L gate items in `docs/LAUNCH_CHECKLIST.md` are cleared by the repository owner.

### Decision D-23: Grounded Reporting Gate
- **Date:** 2026-12-11
- **Decision:** The Reports tool (`/v1/report` UI) remains hidden unless the grounded-reporting layer is live and passes the full adversarial verifier suite (wrong units, changed `txId`s, homoglyphs, case-ID mismatch probes), always labeled `"draft - requires human review"`.

### Decision D-24: Track L (Live Model) Scope & Gate
- **Date:** 2026-12-11
- **Decision:** Track L begins with a read-only L0 feasibility spike (`docs/LIVE_MODEL_FEASIBILITY.md`). No live-model training or serving is permitted until the owner reviews L0, approves a go/no-go decision, and freezes a dated `PROTOCOL.md` amendment with pre-registered validation gates and validated-horizon rules. Until gates pass, the UI Live Model feature stays behind a feature flag and displays `"Experimental live model: not enabled (validation gates not met)"`.

### Decision D-25: Track L = Path B (Deferred)
- **Date:** 2026-12-11
- **Decision:** Defer Track L1/L2. Build the web app with the Live Model disabled (`"Experimental live model: not enabled: no validated model for current chain data"`). Keep Track L as a separate research track; revisit only with recent labeled/PU data, bulk chain access, and gates confirmed in a dated `PROTOCOL.md` amendment.

### Decision D-26: Elliptic Third-Party Mapping & Feature-Level Leakage Caveats
- **Date:** 2026-12-11
- **Decision:**
  - (a) Record in `docs/LIVE_MODEL_FEASIBILITY.md` that a third-party public mapping from Elliptic `txId`s to real tx hashes (~99.5%) is reported by the DFRWS USA 2026 paper *"The Enemy of Reproducibility is Opacity"*. Treat it as a derivative of Elliptic (CC BY-NC-ND 4.0), do not redistribute, licence UNVERIFIED; the authors' dataset builder is GPL-3, do not copy its code.
  - (b) Record as **KNOWN LIMITATIONS** in `PROTOCOL.md`, `docs/CLAIMS.md`, `docs/data/E0_DATA_AUDIT.md`, and `docs/MODEL_CARD_elliptic_trace.md` that Elliptic local features include address-level aggregates computed at one future reference time (block 575,059) and that train/test share addresses. No Elliptic result may be called `"leakage-free"`; use `"chronological split with feature-level leakage caveats"`.
  - (c) Record that Elliptic data spans 2016-01 to 2017-10, mostly pre-SegWit.

### Decision D-27: Elliptic++ Excluded from Public Web Serving
- **Date:** 2026-12-11
- **Decision:** Elliptic++ is NOT served or displayed in the web app (no licence found in its repository; wallet file contains real labeled addresses). Private research use only.

### Decision D-28: Benchmark Explorer Scope & Attribution Gate
- **Date:** 2026-12-11
- **Decision:** Benchmark Explorer shows `txId`, `time_step`, model output, abstention reason, drift/period status, and feature attribution (feature indices), NOT raw feature vectors; no bulk export; rate-limited; no preloaded Elliptic rows (synthetic examples only, clearly labeled synthetic); attribution banner on every dataset-derived page (source, CC BY-NC-ND 4.0, link, non-commercial statement). Show the dataset annotation only if `docs/LAUNCH_CHECKLIST.md` records counsel/permission; default hidden.

### Decision D-29: GraphSAGE / Hybrid Serving & Graph Upload Deferral
- **Date:** 2026-12-11
- **Decision:** GraphSAGE/hybrid models are served only as a labeled `"lower-performing comparison"` in Model Lab from audited precomputed outputs. Graph Upload (`Try Your Own Data — Graph`) is deferred until an audited inductive GNN artifact exists; hide it in the UI until then.

### Decision D-30: Legal & Privacy by Design (DPDP Act 2023 / Rules 2025)
- **Date:** 2026-12-11
- **Decision:** Add Legal and Privacy by Design requirements (DPDP Act 2023 / Rules 2025, build to full standard now; core obligations apply from 13 May 2027, verify in the Gazette) to the build scope and `docs/LAUNCH_CHECKLIST.md`: DPDP compliance map, consent notices, retention schedule, rights tooling, breach runbook, 18+ only, no query logging by default, Public Source Matches store address strings only (no names), vendor and provider list. All legal text stays `DRAFT`.

### Decision D-31: Audited Inductive GraphSAGE Artifact Enabled as Comparison Model
- **Date:** 2026-12-11
- **Decision:** Exported and SHA-256 allowlisted the inductive 2-layer `GraphSAGE` (`ConfigurableGNN`, `weights_only=True`, validation-fitted Platt calibrator) via `scripts/export_graphsage_artifact.py`, enabling `POST /v1/public/score/graph` and the `GraphSAGE (Comparison)` Playground tab with strict node/edge caps, graph-level OOD abstention, and explicit `"lower-performing comparison"` labeling (`D-29`).
