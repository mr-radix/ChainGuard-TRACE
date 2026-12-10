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
