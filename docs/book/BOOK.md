# ChainGuard-TRACE: Technical & Operational Reference Book

**Version:** `v0.1.1-trace` | **Commit:** `7bcb945` | **Date:** 2026-12-12  
**Licence:** Non-Commercial Personal & Educational Use License (`LICENSE`; see `DATA_LICENSES.md` & `NOTICE`)

## Standing Non-Claims
1. Outputs are **risk assessments and investigative leads for human review**, never findings of fact or proof of crime.
2. Dataset labels are annotations from a data provider, not ground truth.
3. Clusters and heuristics are probabilistic; they can be wrong, especially with CoinJoin, PayJoin, or custodial wallets.
4. Performance on historical benchmarks does not predict performance on future or live data.
5. **Bitcoin only.** Non-Bitcoin chains return `not supported`.

## How to Read This Book
- **Investigator / Analyst:** Chapters 1, 2, 7, 8, 12, 16.
- **ML Researcher:** Chapters 3, 4, 5, 6, 9, 10, 18, 19.
- **Operator / Security Engineer:** Chapters 11, 13, 17, 18.
- **Legal / Compliance Reviewer:** Chapters 14, 15, 16 & Appendix K.

## Executive Summary
- **What Works:** Tuned tabular XGBoost on Elliptic (`AP 0.6744`), validation-fitted Platt calibration (`ECE 0.0479 -> 0.0242`), selective abstention at `0.50` coverage (`0.0073` risk vs `0.0281` always-predict), SHA-256 allowlisted artifact loading, and deterministic report verification (`0.0000` unsupported claims).
- **What Does Not Work:** Static GNNs (`AP 0.4235`, **H1 Negative**), hybrid temporal gating (`0/4` windows outside 1-std, **H2 Not Supported**), unsupervised feature-mean drift lead time (`first_alert_step=None`, **H3 Negative**), Engine W BitcoinHeist (`0.0318` PR-AUC vs `0.0256` base rate), and standalone degree heuristics (`0.0000` precision/recall, **E11**).
- **What Is Disabled / Unknown:** Live 2026 chain ML scoring (`Decision D-25`: Track L deferred); Elliptic++ public serving (`Decision D-27`); dataset annotation display (`Decision D-28`, hidden pending counsel permission).

*Evidence: `B2_manifests.txt`, `A2_dataset_sha256.txt`, commit `7bcb945`*

---

# Chapter 1: Purpose and Scope

ChainGuard-TRACE is a **free, non-commercial, research-only** Bitcoin transaction-graph risk-lead workbench. It demonstrates how calibrated tabular models, abstention policies, structural heuristics, and evidence-linked reporting behave under temporal evaluation—and documents honestly where they fail.

**Non-Goals:** ChainGuard-TRACE does not perform identity attribution, ownership/control claims, guilt determination, automated enforcement, commercial SaaS scoring, or multi-chain analytics.

*Evidence: `PROTOCOL.md`, `LICENSE`, `B3_claims_banned.txt`, commit `7bcb945`*

---

# Chapter 2: Background

Bitcoin uses an Unspent Transaction Output (UTXO) ledger. Academic benchmarks such as Elliptic annotate transaction subgraphs as `illicit`, `licit`, or `unknown`. These annotations reflect provider heuristics and historical investigations from 2016–2017—they are **not** legal adjudications.

*Evidence: `docs/MODEL_CARD_elliptic_trace.md`, `docs/data/E0_DATA_AUDIT.md`, commit `7bcb945`*

---

# Chapter 3: Data, Provenance, and Leakage Caveats

## 3.1 Dataset Overview & Provenance

| Dataset | Scale | Time Span | Licence | Serving Status |
|---|---|---|---|---|
| **Elliptic** | 203,769 txs, 234,355 edges, 49 steps | 2016-01 to 2017-10 (mostly pre-SegWit) | CC BY-NC-ND 4.0 | Indexed `txId`s only; no raw feature vectors exposed (`D-28`) |
| **Elliptic++ (Txs)** | 203,769 txs, 234,355 edges, 182 features | 2016–2017 (blocks 391,200–487,975) | UNVERIFIED | Excluded from public web serving (`D-27`) |
| **Elliptic++ (Actors)** | 1,268,260 rows (822,942 unique addresses, 55 features) | 2016–2017 (49 steps) | UNVERIFIED | Private research only (`E13`); excluded from public serving (`D-27`) |
| **BitcoinHeist** | 2,916,697 rows (2,631,095 unique addresses) | 2011–2018 | CC BY 4.0 | Retired research-only (`D-1`); Engine W decayed to base rate |

## 3.2 Label & Unknown Class Distribution (`E0` Audit)

| Dataset | Illicit / Positive | Licit / Negative | Unknown / Unlabeled | Missing Cells |
|---|---|---|---|---|
| **Elliptic (Txs)** | 4,545 (`2.23%`) | 42,019 (`20.62%`) | 157,205 (`77.15%`) | 0 |
| **Elliptic++ (Txs)** | 4,545 (`2.23%`) | 42,019 (`20.62%`) | 157,205 (`77.15%`) | 16,405 (in 17 new cols) |
| **Elliptic++ (Actors)** | 28,601 (`2.26%`) | 338,871 (`26.72%`) | 900,788 (`71.03%`) | 0 |
| **BitcoinHeist** | 41,413 (`1.42%`, 20,849 addrs) | 2,875,284 (`98.58%` `white`) | 0 (PU-labeled) | 0 |

- **Unknown Labels Policy:** Unlabeled/unknown nodes (`77.15%` of Elliptic) are **never** treated as licit during training or metric evaluation.
- **Graph Integrity (`E0`):** `0` duplicate `txId`s, `0` missing edge endpoints, `0` self-loops, `0` cross-step edges (1-hop same-step graph structure), and `0.000000e+00` max absolute difference across the `165` shared features between Elliptic and Elliptic++.
- **Multi-Step Address Overlap (`E0`):** `61,487` unique addresses in Elliptic++ Actors appear in `>1` time step, requiring an **address-disjoint temporal split** (`E13`).

## 3.3 Before vs. After Preprocessing & Leakage Remediation

| Benchmark / Experiment | Before (Pre-`849b901` / Legacy) | After (Clean-`HEAD` Manifests) | Root Cause of Change |
|---|---|---|---|
| **E13 Actor XGBoost (Elliptic++)** | `0.3358` | **`0.2693`** | Fixed median-imputation leakage (`preserve_nan=True`) + strict address-disjoint split |
| **E2 Logistic Regression (Native)** | `0.2103` | **`0.2086`** (`F1 0.3604`) | Strict train-only scaling & `preserve_nan=True` preprocessing (`7493c99`) |
| **E6 Hybrid Gated (Graph + Temporal)** | `0.4671` (prior draft) | **`0.5248 ± 0.0533`** | Phase 3 clean-HEAD rerun (`0/4` rolling windows outside 1-std; H2 Not Supported) |
| **Engine W (BitcoinHeist)** | In-sample CV optimistic | **`0.0318` PR-AUC** (vs `0.0256` base rate) | Chronological 2016–2017 held-out split revealed >96% false-alarm share; retired |

## 3.4 DFRWS USA 2026 Feature-Level Leakage Caveat (`Decision D-26`)
Per Safar et al. (DFRWS USA 2026), Elliptic local features include address-level aggregates computed at one future reference time (block `575,059`), and train/test splits share addresses. Additionally, Elliptic data spans `2016-01` to `2017-10` (mostly pre-SegWit). Consequently, **every Elliptic evaluation is reported as a chronological split with feature-level leakage caveats**.

## 3.5 SHA-256 Verified Dataset Checksums (`12/12` Local Files)
All `12` dataset files under `Dataset/` are verified against `configs/data/dataset_manifest.json` (`A2_dataset_sha256.txt`), including `elliptic_txs_features.csv` (`689,683,771` bytes), `elliptic_txs_classes.csv`, `elliptic_txs_edgelist.csv`, all `9` Elliptic++ CSVs, and `BitcoinHeistData.csv` (`235,882,597` bytes). Raw datasets are git-ignored and never redistributed.

*Evidence: `A2_dataset_sha256.txt`, `docs/data/MANIFEST.md`, `docs/data/E0_DATA_AUDIT.md`, `docs/CLAIMS.md`, `docs/LIVE_MODEL_FEASIBILITY.md`, commit `7bcb945`*

---

# Chapter 4: The Evaluation Protocol

All experiments follow `PROTOCOL.md` (v1.0 + Amendments A1–A8):
- **Fixed chronological split:** Train `1..34`, Validation `35..39`, Test `40..49`.
- **Pre/Post shift:** Pre-shift `40..42`, Post-shift `43..49`.
- **Rolling windows:** `w1..w4` defined in `configs/splits/elliptic_splits.json`.
- **Leakage rules:** Scalers, imputers, calibrators, and thresholds fit on train/val only; unknown (`-1`) labels excluded from metrics; 5 seeds (`[42..46]`) with time-block bootstrap 95% CIs.

*Evidence: `B1_integrity.txt`, `B2_manifests.txt`, `PROTOCOL.md`, commit `7bcb945`*

---

# Chapter 5: Models and Empirical Results

| Experiment / Model | AP (Mean ± Std) | F1 (Mean ± Std) | Verdict / Role |
|---|---|---|---|
| E2 XGBoost (engineered) | `0.6744` | `0.7078` | Top tabular benchmark |
| E2 XGBoost (native 165) | `0.6719` | `0.7165` | Served champion (`Platt` ECE `0.0242`) |
| E2 Random Forest (engineered) | `0.6644 ± 0.0010` | `0.7177` | Tabular baseline |
| E2 Logistic Regression (native) | `0.2086` | `0.3604` | Linear baseline |
| E3 GraphSAGE (2-layer both) | `0.4235 ± 0.0365` | `0.4441` | **H1 Negative** (lower-performing comparison) |
| E6 Hybrid Gated (`hybrid_full`) | `0.5248 ± 0.0533` | `0.5191` | **H2 Not Supported** (`0/4` rolling windows) |
| E13 Elliptic++ Actor XGBoost | `0.2693` | `0.3557` | Private research only (`D-27`) |

*Evidence: `experiments/phase2_baselines/manifest.json`, `experiments/phase3_graph_temporal/manifest.json`, `experiments/phase5_explain_actors/manifest.json`, `B2_manifests.txt`, commit `7bcb945`*

---

# Chapter 6: Reliability Layer (Calibration, Abstention, Drift, Fusion)

- **Step-43 Shift Collapse (E5):** XGBoost AP collapses from `0.8870` (`40..42`) to `0.0387` (`43..49`).
- **Drift Lead Time (H3 Negative):** Unsupervised feature-mean drift `first_alert_step = None` (did not fire before step 43).
- **Calibration (E7):** Platt scaling reduces pooled ECE from `0.0479` to `0.0242` (Isotonic: `0.0183`).
- **Abstention (H4):** At `0.50` coverage, selective risk `0.0073` `[0.0024, 0.0154]` is strictly below always-predict `0.0281` `[0.0182, 0.0422]`; at operating coverage `0.9874`, 95% CIs overlap (`[0.0154, 0.0391]`).
- **State-Aware Fusion (E9):** F1 `0.7193`, ECE `0.0174`.

*Evidence: `experiments/phase4_reliability/manifest.json`, `B4_evidence_50.txt`, commit `7bcb945`*

---

# Chapter 7: Explainability and Evidence Schema

- **Deletion Fidelity (E10, H5, n=100):** XGBoost local perturbation beats random-10 by `0.8030` and global-10 by `0.0988`; synthetic planted-motif recovery `1.0000`.
- **EvidenceObject v1.1.0 (`src/chainguard_trace/schema/evidence.py`):** Enforces version fields, valid decision statuses (`flag_for_review`, `low_risk_no_flag`, `insufficient_evidence`, `unreliable_period`, `pattern_only`, `model_disabled`, `model_stale`, `experimental_model_score`), explicit `not_evaluated` states (`calibrated_score=None`), non-empty `source_pointers`, and standing non-claims.

*Evidence: `B1_integrity.txt`, `B4_evidence_50.txt`, `B5_explain_heuristics.txt`, commit `7bcb945`*

---

# Chapter 8: Forensic Heuristics

`src/chainguard_trace/forensics/runner.py` executes 6 structural detectors (`common_input_clustering`, `coinjoin_heuristic`, `taint_trace` with `haircut`/`poison`/`fifo`, `monotonic_peel_chain`, `fanout_ge_10`, `behavior_drift`).
- **E11 Benchmark:** `fanout_ge_10` measured precision `0.0000`, recall `0.0000` at base rate `0.0569` on Elliptic++ test `40..49`.
- **Semantics:** Outputs are **pattern statuses** (`matched` / `not_matched` / `not_evaluable`), never verdicts; `not_matched` is always accompanied by *"does not indicate safety"*.

*Evidence: `B5_explain_heuristics.txt`, `experiments/phase5_explain_actors/manifest.json`, commit `7bcb945`*

---

# Chapter 9: Grounded Reporting & Adversarial Verifier

Across `n=30` real Elliptic cases and 2 local LLM families (`gemma3:4b`, `qwen3.5:4b`):
- `S1` (unconstrained) unsupported-claim rate: `1.0000`
- `S2` (retrieved, no verifier): `0.9056`
- `S3` (retrieved + hardened `verify_report`): `0.0000`

The deterministic verifier (`src/chainguard_trace/reporting/pipeline.py`) rejects 24/24 adversarial probes including Cyrillic homoglyphs, wrong units, case/tx ID mismatches, and prohibited terms (`F-05`). The Reports UI remains hidden (`Decision D-23`).

*Evidence: `B6_reporting_verifier.txt`, `experiments/phase6_reporting/manifest.json`, commit `7bcb945`*

---

# Chapter 10: Live-Model Track (Track L — Path B Deferred)

Per `docs/LIVE_MODEL_FEASIBILITY.md` and `Decision D-25`, Track L1/L2 is **deferred**:
- Elliptic `txId`s are anonymized integers (DFRWS 2026 reports a third-party ~99.5% mapping, treated as unverified derivative, never redistributed).
- Elliptic++ addresses span 2016–2017 (~9 years stale in 2026) and lack a verified repository licence (`D-27`).
- Live Model scoring stays disabled in the UI (`"Experimental live model: not enabled: no validated model for current chain data"`).

*Evidence: `docs/LIVE_MODEL_FEASIBILITY.md`, `docs/DECISIONS.md` (`D-25`–`D-27`), commit `7bcb945`*

---

# Chapter 11: System Architecture

See `docs/WEBSITE_ARCHITECTURE.md` for full route details. The web tier (`api/server.py`, `api/routes_public.py`) serves the local-bundled React 19 + TypeScript SPA (`web/dist/`) and versioned `/v1/*` JSON endpoints, loading models strictly via SHA-256 allowlist (`api/artifact_loader.py`).

*Evidence: `B7_B8_api_web_integration.txt`, `docs/WEBSITE_ARCHITECTURE.md`, commit `7bcb945`*

---

# Chapter 12: Using the Web Application

1. **Overview:** Short hero intro, clickable Playground tool cards, Live Model status.
2. **Playground:**
   - *Benchmark Explorer:* Browse capped Elliptic `txId`s, score via `elliptic_xgb_platt_champion`, inspect `EvidenceObject` and 1-hop interactive graph.
   - *Model Lab:* Compare Evaluation Cards, Step-43 shift chart, and H4 selective-risk explorer.
   - *Try Your Own Data (Rows):* Download 165-feature CSV template, score up to 50 rows with OOD abstention.
   - *GraphSAGE (Comparison):* Score synthetic or custom graphs (`<=100` nodes, `<=300` edges) with inductive GraphSAGE (`lower_performing_comparison`).
   - *Heuristics Lab:* Run 6 structural detectors with interactive graph visual and Evaluation Cards.
   - *Live On-Chain Check:* Real-time BTC address/txid lookup via Esplora with SHA-256 input/facts hashes and dual GUI + JSON report.
3. **Evidence & Claims** and **Paper** and **Footer Legal/DPDP Pages.**

*Evidence: `B7_B8_api_web_integration.txt`, `A3_baselines.txt`, commit `7bcb945`*

---

# Chapter 13: Security Controls and Residual Risks

Controls documented in `docs/SECURITY.md`: SHA-256 artifact allowlist (no `pickle`/`joblib` in web tier), `ALLOWED_SCORE_KEYS`, SSRF host allowlist + circuit breaker, path-traversal guard on static files, CSV-injection escaping, PBKDF2-HMAC-SHA256 (`200k` iters), CSP/HSTS headers, zero query logging, and `0` secrets found in git history (`B9_B11_history_scan.txt`).

*Evidence: `B9_B11_history_scan.txt`, `docs/SECURITY.md`, commit `7bcb945`*

---

# Chapter 14: Privacy and DPDP Act 2023 / Rules 2025

All legal documents remain `DRAFT` (`Decision D-30`). Core DPDP obligations apply from 13 May 2027 (verify in Gazette). Full mapping in `docs/DPDP_COMPLIANCE_MAP.md` and `docs/PRIVACY_DRAFT.md`.

*Evidence: `B10_B11_B12_docs_check.txt`, `docs/DPDP_COMPLIANCE_MAP.md`, commit `7bcb945`*

---

# Chapter 15: Licences and Publication Policy

- **Code:** Non-Commercial Personal & Educational Use License (`LICENSE`).
- **Datasets:** See `DATA_LICENSES.md` and `NOTICE`. Raw datasets and historical `.joblib`/`.pt` blobs must NOT be published to public GitHub (`F-02`, see `HISTORY_CLEANUP.md`).

*Evidence: `B9_B11_history_scan.txt`, `DATA_LICENSES.md`, `NOTICE`, commit `7bcb945`*

---

# Chapter 16: Ethics and Responsible Use

See `docs/ETHICS_AND_RELEASE.md` and `docs/TERMS_DRAFT.md`. Prohibited: automated enforcement, identity attribution, harassment, doxxing, or commercial tiers. Takedown process is documented in the footer and `TERMS_DRAFT.md`.

*Evidence: `docs/ETHICS_AND_RELEASE.md`, `docs/TERMS_DRAFT.md`, commit `7bcb945`*

---

# Chapter 17: Operations and Deployment

See `docs/DEPLOY.md`, `deployment/Dockerfile.web`, `deployment/Caddyfile`, and `docker-compose.yml` for non-root container build, automatic TLS, backup/restore, and rollback procedures.

*Evidence: `B10_B11_B12_docs_check.txt`, `docs/DEPLOY.md`, commit `7bcb945`*

---

# Chapter 18: Reproducibility Guide

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.lock.txt
python scripts/reproduce_all.py
python scripts/export_release_artifact.py
python scripts/export_graphsage_artifact.py
```
Batch XGBoost latency: `0.00047 ms/tx`; 50% missing attributes degrades AP `0.6710 -> 0.2237`.

*Evidence: `A2_dataset_sha256.txt`, `A4_clean_clone.txt`, `experiments/phase7_robustness/manifest.json`, commit `7bcb945`*

---

# Chapter 19: Limitations and Open Problems

1. Elliptic 2016–2017 pre-SegWit era + block `575,059` future address aggregates (`D-26`).
2. Step-43 regime shift collapse without unsupervised drift lead time (`H3 Negative`).
3. No recent labeled dataset for 2026 live scoring (`D-25`).
4. Elliptic++ lacks a verified licence (`D-27`).
5. Legal, counsel, and hosting items remain `HUMAN-ONLY` in `RELEASE_CHECKLIST.md`.

*Evidence: `PROTOCOL.md`, `docs/CLAIMS.md`, `docs/LAUNCH_CHECKLIST.md`, commit `7bcb945`*

---

# Chapter 20: Roadmap

1. Complete `HISTORY_CLEANUP.md` on a fresh clone before any public GitHub push (`T1`).
2. Clear `HUMAN-ONLY` legal, dataset-permission, and provider-terms items (`T2`).
3. Revisit Track L only with recent labeled/PU data, bulk chain access, and a dated `PROTOCOL.md` amendment.

*Evidence: `docs/DECISIONS.md`, `docs/readiness/HISTORY_CLEANUP.md`, commit `7bcb945`*

---

# Appendices

## Appendix A: Claims Register (`docs/CLAIMS.md`)
# ChainGuard-TRACE Claims Register

> **Status:** **UPDATED (`v0.1.1-trace`, 2026-12-11)** — Reconciled against clean-`HEAD` manifests (`experiments/phase*/manifest.json`, `dirty=false`) after preprocessing commits `849b901` / `7493c99` (`preserve_nan=True`, OOF stacking, PSI drift) and `Decision D-26`.
> **Rule:** No claim enters `README.md`, documentation, dashboard, or API text without a register entry here.
> **Known Limitation (`D-26`):** Elliptic evaluations use a chronological split with feature-level leakage caveats (local features include address-level aggregates computed at block `575,059`; train/test share addresses; data spans `2016-01` to `2017-10`, mostly pre-SegWit). No Elliptic result may be called "leakage-free".

| Claim | Source `file:line` | Status | Evidence |
|---|---|---|---|
| "enterprise-grade" / "court-ready" / "immediate asset freeze / FIU escalation" | `README.md:8`, `notes.md:23,268` (prior) | **Unsupported** (Removed/Softened) | No calibration, auth, or legal validation; Engine W false-alarm share >96% (`docs/EVAL_REPORT_engine_w.md:15`). |
| Multi-chain scanning for ETH/USDT/SOL/XRP/XMR | `docs/MULTI_CHAIN_ARCHITECTURE.md:3`, `README.md:8,23` (prior) | **Unsupported** (Banner added; README softened) | Only Bitcoin datasets exist; `src/model_serving.py:463,533` rejects non-BTC with HTTP 422; `src/multichain_pipeline.py` is schema normalization only. |
| "zero temporal data leakage" on Elliptic GNN | `README.md:15,198`, `notes.md:65` (prior) | **Unsupported** (Softened; open Phase 0 debt) | `src/models/elliptic_gnn.py:198-200` standardizes across ALL nodes (including val/test steps). |
| "Temporal Graph Neural Network" for Elliptic model | `notes.md:12,170` (prior) | **Unsupported** (Softened) | `src/models/elliptic_gnn.py:45-60` is a static 2-layer GraphSAGE evaluated on a chronological split. |
| "peel-chain ... incremental decay" | `README.md:19` (prior) | **Unsupported** (Softened) | `src/graph_analysis.py:297-299` checks `peel_ratio <= max_peel_ratio` per hop; no monotonic decay check; unvalidated against labels. |
| "proven to be the same entity" (common-input clustering) | `notes.md:218` (prior) | **Unsupported** (Softened) | `src/graph_analysis.py:31-47` is a heuristic that breaks under CoinJoin/PayJoin. |
| "XGBoost highest PR-AUC" (legacy tabular) | `notes.md:165` | **Unsupported** (In-sample/CV only) | On held-out 2016–2017 temporal split, XGBoost PR-AUC is `0.0318` vs `0.0256` base rate (`docs/EVAL_REPORT_engine_w.md:113,121`). |
| `exported_models/model_registry.json` benchmark numbers | `exported_models/model_registry.json:3-103` | **Unsupported** (Marked STALE) | Generated from `sample_size=500` with `train == test` (7 positives); cannot be reproduced on held-out data. |
| `/predict/risk` derives `gnn_score`/`anomaly_score` from ransomware score | `origin/main:src/model_serving.py:336-337` | **Fixed locally** (on `HEAD`) | `src/model_serving.py:609-620` passes caller values (`None` by default); `src/risk_scoring.py:81-154` renormalizes over active signals. |
| Engine W temporal collapse on BitcoinHeist (2016–2017) | `docs/EVAL_REPORT_engine_w.md:15-19` | **Supported** | Reproducible via `src/training/pipeline.py` (`eval_full_20261014_144146` / `161123`): XGBoost PR-AUC `0.0318`, RF `0.0314`, base rate `0.0256`. |
| Elliptic held-out temporal split: RF F1 `0.6551` (AP `0.6638`) vs GraphSAGE F1 `0.3566` (AP `0.2813`); collapse from step 43 | `audit_output/eval_elliptic_and_bh.py` | **Superseded by E2/E5** | Re-measured 5-seed in `experiments/phase2_baselines/manifest.json` (`dirty=false`): XGBoost (engineered) AP `0.6744` / F1 `0.7078` (native AP `0.6710` / F1 `0.7069`), RF (engineered) AP `0.6644` / F1 `0.7177`, LogReg (native) AP `0.2086` / F1 `0.3604` (engineered AP `0.2092` / F1 `0.3723`); GraphSAGE AP `0.3036` / F1 `0.3254`; pre-shift `40..42` XGB AP `0.8870` vs post-shift `43..49` AP `0.0387`. Chronological split with feature-level leakage caveats (`D-26`). |
| H1: Static GNNs vs Tabular baselines (E3) | `docs/EVAL_REPORT_phase3_graph_temporal.md` | **Supported (Negative Result)** | Best static GNN (`graphsage_2layer_both`, 5-seed) AP `0.4235 ± 0.0365` < XGBoost AP `0.6744` (engineered) / `0.6710` (native); H1 refuted per `PROTOCOL.md`. |
| H2: Hybrid Gated Model vs Static GNNs (E6, Amendment A2) | `docs/EVAL_REPORT_phase3_graph_temporal.md` | **Negative / Not Supported** | On rolling windows `w1..w4` (`5` seeds), `hybrid_full` beats static GNN (`0.7282/0.8887/0.5994/0.4663` vs `0.6939/0.8283/0.5769/0.4057`), but `hybrid_static_no_temporal` (`0.6166`, `0.4882`) beats `hybrid_full` on `w3`/`w4` (`0/4` windows outside 1-std). |
| E12: Elliptic++ 182-feature TX transfer | `docs/EVAL_REPORT_phase3_graph_temporal.md` | **Supported (Private Research Only, `D-27`)** | `xgboost` AP `0.6823` / F1 `0.7139`; `random_forest` AP `0.6615 ± 0.0030` / F1 `0.7112`. |
| E7/E9: Calibration & State-Aware Fusion | `docs/EVAL_REPORT_phase4_reliability.md` | **Supported** | Platt ECE `0.0242` / Isotonic `0.0183` vs raw `0.0479`; `state_aware_fusion` F1 `0.7193`, ECE `0.0174` (updated via OOF stacking in `849b901`). |
| H3/H4: Drift lead-time & Abstention (E8, Amendment A3) | `docs/EVAL_REPORT_phase4_reliability.md` | **H3 Negative / H4 Inconclusive at 0.9874 cov (Supported at 0.50 cov)** | Feature-mean drift did not fire before step 43 (`first_alert_step=None`). At operating coverage `0.9874`, 95% CIs overlap (`[0.0154, 0.0391]` vs `[0.0182, 0.0422]`); at `0.50` coverage, selective risk `0.0073` `[0.0024, 0.0154]` is strictly below always-predict `[0.0182, 0.0422]`. |
| H5: Local explanation deletion fidelity (E10, Amendment A4) | `docs/EVAL_REPORT_phase5_explain_actors.md` | **Supported (XGBoost) / Mixed (RF)** | `n=100` flagged cases per class: XGBoost deletion gap vs random `0.8030`, vs global `0.0988`; Random Forest vs random `0.5130`, vs global `-0.0184`; planted-motif `1.0000`. |
| E11/E13: Heuristics validation & Actor task | `docs/EVAL_REPORT_phase5_explain_actors.md` | **Supported (Actor Private Research Only, `D-27`)** | `fanout_ge_10` & `out_degree_ge_5` precision/recall `0.0000`; address-disjoint Actor `xgboost` AP `0.2693` / F1 `0.3557`, `random_forest` AP `0.2418` / F1 `0.3458`, `logistic_regression` AP `0.1989` / F1 `0.3051` (updated from `0.3358` after `preserve_nan=True` in `849b901`/`7493c99`). |
| H6: Grounded reporting + Verifier (E14, Amendment A5) | `docs/EVAL_REPORT_phase6_reporting.md` | **Supported** *(Rerun with 2 local LLM families, n=30)* | Pooled across `gemma3:4b` and `qwen3.5:4b` (`n=30`, real `txId`s): unsupported-claim rate `1.0000` (`S1`) and `0.9056` (`S2`, `0.8111` Gemma / `1.0000` Qwen due to paraphrased feature indices) -> `0.0000` (`S3` with hardened `verify_report`, survival `0.1889` Gemma / `0.0000` Qwen). |
| E15: Efficiency & Missing-Data Robustness | `docs/EVAL_REPORT_phase7_robustness.md` | **Supported** | Batch latency `0.00047 ms/tx` (`3.107s` train); AP degrades `0.6710` (clean) -> `0.6042` (`10%`) -> `0.3961` (`30%`) -> `0.2237` (`50%` missing). |


## Appendix B: Decision Log (`docs/DECISIONS.md`)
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


## Appendix C: Protocol & Amendments (`PROTOCOL.md`)
# ChainGuard-TRACE Research Protocol

**Version:** 1.0 (2026-12-10)
**Status:** Active — frozen before Phase 2+ model comparisons

---

## 1. Research Questions

| ID | Question |
|---|---|
| **RQ1** | Does graph information improve illicit-transaction detection over strong tabular models under temporal evaluation? |
| **RQ2** | Does temporal modeling improve performance on later periods compared with static models? |
| **RQ3** | How badly and when does performance degrade under distribution shift (including the step-43-style collapse), and can degradation be detected before labels arrive? |
| **RQ4** | Does calibration plus abstention reduce error among cases the system chooses to predict? |
| **RQ5** | Do explanations faithfully reflect model behavior and remain stable? |
| **RQ6** | Do evidence-grounded reports contain fewer unsupported claims than unconstrained summaries? |
| **RQ7** | Do findings on Elliptic transfer to Elliptic++ (transaction level) and to the address-level task? |

---

## 2. Pre-Committed Hypotheses & Decision Rules

| ID | Hypothesis | Supported If | Refuted / Negative Result If |
|---|---|---|---|
| **H1** | Graph models beat the best tabular model | Mean AP over test steps (excluding post-shift window) is higher by > time-block bootstrap CI across >=5 seeds | Tuned tabular model matches or exceeds within CI |
| **H2** | Temporal models beat static graph models on later periods | Gain holds on at least two rolling-origin windows | No consistent gain |
| **H3** | A drift signal precedes metric collapse | Drift metric crosses threshold at or before the step where rolling F1 falls below a fixed fraction of early value in most rolling-origin runs | Drift signal lags or fires without collapse |
| **H4** | Abstention lowers selective risk | At matched coverage levels, selective risk is below always-predict error with non-overlapping CIs | Risk curve is flat |
| **H5** | Evidence-linked explanations beat global importance on fidelity | Deletion tests change model output more for top-ranked evidence than random/global-ranked evidence | No difference |
| **H6** | Grounded generation cuts unsupported claims | Unsupported-claim rate is lower with retrieval + deterministic verifier than unconstrained | No difference or higher |

**Negative-result rule:** Negative results are published with equal prominence. A tuned Random Forest or XGBoost that matches/beats GNNs is a finding, not a failure.

---

## 3. Splits & Leakage Rules

All splits are defined in `configs/splits/elliptic_splits.json`.
1. **Fixed chronological:** Train steps `1..34`, Validation steps `35..39`, Test steps `40..49`.
2. **Pre/post shift:** Pre-shift `40..42`, Post-shift `43..49`.
3. **Rolling origin:** Sliding train/val/test windows defined in `configs/splits/elliptic_splits.json`.
4. **Leakage invariants (enforced in CI by `tests/leakage/`):**
   - Scalers, imputers, and encoders fit strictly on training steps.
   - Early stopping, hyperparameter selection, calibrators, and operating thresholds fit strictly on validation steps.
   - Unknown labels (`-1`) remain in the graph where required for message passing but are **excluded** from all metric computations.
   - No future step influences features, normalization, or thresholds for an earlier step.

---

## 4. Metrics & Statistical Protocol

- **Primary ranking metric:** Average Precision (AP / PR-AUC) on the illicit class.
- **Secondary ranking:** ROC-AUC.
- **Thresholded:** Precision, Recall, F1 (illicit), Macro-F1, MCC, Balanced Accuracy (thresholds selected on validation only).
- **Workload:** False Positive Rate (FPR), Precision@k, Alerts per 1,000 transactions.
- **Calibration:** Expected Calibration Error (ECE), Brier Score.
- **Selective prediction:** Coverage, Selective Risk, Risk-Coverage AUC.
- **Statistics:** Minimum 5 seeds per stochastic model (`[42, 43, 44, 45, 46]`); 95% confidence intervals via **time-block bootstrap** resampling whole time steps.

---

## 5. Protocol Amendments (2026-12-10, Post-Audit)

Written and frozen prior to Stage 4 experiment reruns. Original results remain archived under `experiments/archive/`.

| ID | Topic | Amendment |
|---|---|---|
| **A1** | Reproduction Tolerance | Deterministic models: exact to `1e-4`. Stochastic models: within `±1 std` of the 5-seed mean. Inference latency: within `3×` across hardware (informational). |
| **A2** | H2 Evaluation | `HybridGatedModel` and static GNNs must be evaluated on the same rolling-origin windows (`w1..w4`) with 5 seeds and time-block bootstrap. H2 is supported only if temporal gain holds on ≥2 windows **and** `hybrid_full` beats `hybrid_static_no_temporal` outside the interval. |
| **A3** | H4 Evaluation | Compute the full risk-coverage curve over a declared coverage grid (`[0.50, 0.60, 0.70, 0.80, 0.90, 0.95, 0.98]`) with time-block bootstrap 95% CIs. Supported only if selective risk is below always-predict risk with non-overlapping CIs at the declared operating coverage. |
| **A4** | E10 Sample Size | Evaluate at least `100` flagged cases **per model class** (tabular and graph), plus a small blinded human-usefulness mini-study with a pre-defined rubric. |
| **A5** | E14 Design | Evaluate at least `30` cases across at least two LLM families (local models acceptable) with archived prompts, settings `S1`/`S2`/`S3`, real dataset `txId` pointers, and a human audit sample. |
| **A6** | Manifest Requirements | Every reported result must come from a clean-`HEAD` run (`dirty=false`) recording `git_commit`, `dirty`, `config_hash`, `dataset_hashes`, `split_id`, `seeds`, and `environment`. |
| **A7** | Verifier Acceptance | `verify_report` must reject `100%` of the adversarial probe suite (10 audit probes + extended regression probes) before E14 is run. |
| **A8** | Drift (`H3` / `H3b`) | `H3` remains **Not Supported** as originally registered. Any improved drift detector is registered as a new hypothesis **H3b**, developed on train/validation and rolling windows excluding `40..49`, and confirmed once on Elliptic++ held-out steps. |

---

## 6. Known Limitations & Track L Status (2026-12-11, Decisions D-25 & D-26)

1. **Elliptic Feature-Level Leakage & Era Caveats (`D-26`):** As reported in *"The Enemy of Reproducibility is Opacity"* (DFRWS USA 2026), Elliptic local features include address-level aggregates computed at one future reference time (block `575,059`), and train/test splits share addresses. Therefore, **no Elliptic result may be called "leakage-free"**; describe all Elliptic evaluations as **"chronological split with feature-level leakage caveats"**. Elliptic data spans `2016-01` to `2017-10` (mostly pre-SegWit).
2. **Track L (Live Model, `D-25`):** Deferred (**Path B**). The web app runs with the Live Model disabled (`"Experimental live model: not enabled: no validated model for current chain data"`). Track L remains a separate research track and may be revisited only with recent labeled/PU data, bulk chain access, and pre-registered gates confirmed in a dated `PROTOCOL.md` amendment.


## Appendix D: Evidence Index (`docs/readiness/EVIDENCE_INDEX.md`)
# ChainGuard-TRACE Readiness Evidence Index

**Branch:** `release/readiness` | **Base Tag:** `pre-readiness` (`07ab01a`)

| Check ID | Area | Command / Procedure | Evidence File | Result | Severity | Finding |
|---|---|---|---|---|---|---|
| **A1** | Git & Env Snapshot | `git status`, `git log`, `git ls-files` | `evidence/A1_snapshot.txt` | **PASS** | — | — |
| **A2** | Lock & Dataset SHA-256 | Python `importlib.metadata` + SHA-256 vs `dataset_manifest.json` | `evidence/A2_dataset_sha256.txt` | **PASS** | — | — |
| **A3** | Baseline Suite | `ruff`, `mypy`, `vite build`, `pytest tests/ -q` | `evidence/A3_baselines.txt` | **FAIL** | S2 | `F-01` |
| **A4** | Clean Clone (No `Dataset/`) | `git clone` in `~/readiness_workdir/repo` + `pytest` | `evidence/A4_clean_clone.txt` | **PASS** | — | — |
| **B1.1** | Integrity & Leakage | `pytest tests/leakage tests/contract/test_evidence_schema.py tests/regression -q` | `evidence/B1_integrity.txt` | **PASS** | — | — |
| **B2.1** | Clean-HEAD Manifests | Inspect `experiments/phase*/manifest.json` & `champion_metadata.json` | `evidence/B2_manifests.txt` | **PASS** | — | — |
| **B3.1** | Banned Terms & Caveats | Regex scan of `README.md`, `PROTOCOL.md`, `CLAIMS.md`, `MODEL_CARD`, `web/src` | `evidence/B3_claims_banned.txt` | **PARTIAL** | S2 | `F-08` |
| **B4.1** | Evidence Contract (>=50) | `TraceArtifactRuntime.score_subject` on 50 cases + 20 source pointers | `evidence/B4_evidence_50.txt` | **PARTIAL** | S3 | `F-06` |
| **B5.1** | Explainability & Heuristics | `pytest tests/unit/test_phase5_modules.py tests/unit/test_heuristics_runner.py -q` | `evidence/B5_explain_heuristics.txt` | **PASS** | — | — |
| **B6.1** | Reporting Verifier | `pytest tests/unit/test_reporting.py -q` (check expanded adversarial probes) | `evidence/B6_reporting_verifier.txt` | **PARTIAL** | S2 | `F-05` |
| **B7.1** | API & Web Integration | `pytest tests/integration/test_phase2_backend_endpoints.py test_accounts_and_public_routes.py test_graphsage_parity.py -q` | `evidence/B7_B8_api_web_integration.txt` | **PASS** | — | — |
| **B8.1** | Web Build & Copy/Claims | `tsc --noEmit && vite build` + `test_web_copy_and_claims.py` | `evidence/A3_baselines.txt` | **PASS** | — | — |
| **B8.2** | Lighthouse Offline | `command -v lighthouse` | `evidence/B13_engineering.txt` | **UNVERIFIED** | — | Offline |
| **B9.1** | Git History Secrets Scan | `git log --all -S` for AWS/GitHub/OpenAI/PEM patterns | `evidence/B9_B11_history_scan.txt` | **PASS** | — | — |
| **B10.1** | DPDP Compliance Map | Check `docs/DPDP_COMPLIANCE_MAP.md`, `PRIVACY_DRAFT.md`, `TERMS_DRAFT.md` | `evidence/B10_B11_B12_docs_check.txt` | **FAIL** | S2 | `F-03`, `F-07` |
| **B11.1** | Git History Binary/Data Scan | `git rev-list --objects --all` + `cat-file` | `evidence/B9_B11_history_scan.txt` | **FAIL** | S1 | `F-02` |
| **B11.2** | Licence / NOTICE / Attribution | Check `LICENSE`, `NOTICE`, `DATA_LICENSES.md` | `evidence/B10_B11_B12_docs_check.txt` | **FAIL** | S2 | `F-04` |
| **B12.1** | Docs & Deployment | Check `README.md`, `DEPLOY.md`, `SECURITY.md`, `Dockerfile.web`, `compose` | `evidence/B10_B11_B12_docs_check.txt` | **PARTIAL** | S2 | `F-08` |
| **B13.1** | Engineering & Test Layers | Collect counts across `unit`/`leakage`/`contract`/`integration`/`regression` | `evidence/B13_engineering.txt` | **PASS** | — | — |
| **B8.3** | Docs Portal & SafeMarkdown | `scripts/generate_docs_portal.py`, `test_docs_index_integrity`, `test_safe_markdown_no_dangerous_html` | `docs/readiness/docs_paper_playground_report.md` | **PASS** | — | — |
| **B8.4** | Playground & SPA Routes | `tsc --noEmit && vite build` + `test_server_serves_spa_routes_and_downloads` | `docs/readiness/docs_paper_playground_report.md` | **PASS** | — | — |
| **B12.2** | Research Paper & Manifest Sync | `scripts/generate_paper.py`, `test_paper_sources_exist_and_sync_with_manifests`, `test_paper_and_book_have_no_banned_terms` | `docs/readiness/docs_paper_playground_report.md` | **PASS** | — | — |


## Appendix E: Fix Log (`docs/readiness/FIX_LOG.md`)
# ChainGuard-TRACE Readiness Fix Log

| Finding ID | Category | Root Cause | Regression Test / Verification | Commit | Re-Check Result |
|---|---|---|---|---|---|
| `F-01` | AUTO-FIXABLE | `test_live_scoring_with_release_artifact` asserted `len(models) == 1` after GraphSAGE (`D-31`) was added to `/v1/models` | Updated assertion in `tests/contract/test_api_security.py` to check both `elliptic_xgb_platt_champion` and `elliptic_graphsage_2layer_both` | Pending | Pending |
| `F-02` | HISTORY-BLOCKER | Pre-cleanup git history contains `exported_models/*.joblib` & `elliptic_graphsage.pt` blobs | Documented fresh-clone cleanup in `docs/readiness/HISTORY_CLEANUP.md` (main repo history untouched per Rule 1) | N/A | **NOT READY** (`T1`) |
| `F-03` | AUTO-FIXABLE | `docs/DPDP_COMPLIANCE_MAP.md` missing on disk | Created `docs/DPDP_COMPLIANCE_MAP.md` verified against `db.py` & `routes_public.py` | Pending | Pending |
| `F-04` | AUTO-FIXABLE | `NOTICE` and `DATA_LICENSES.md` missing | Created `NOTICE` and `DATA_LICENSES.md` with dataset attributions | Pending | Pending |
| `F-05` | AUTO-FIXABLE | `tests/unit/test_reporting.py` lacked wrong-unit, changed-`txId`, Cyrillic-homoglyph, mismatched-case-ID + >=10 new adversarial probes | Added failing test probes in `tests/unit/test_reporting.py`, hardened `verify_report` if needed | Pending | Pending |
| `F-06` | AUTO-FIXABLE | `B4_evidence_50.txt` only sampled 2 of 4 decision statuses | Expanded B4 probe to verify all 4 decision statuses (`flag_for_review`, `low_risk_no_flag`, `insufficient_evidence`, `unreliable_period`) | Pending | Pending |
| `F-07` | HUMAN-ONLY | Legal review of `PRIVACY_DRAFT.md`, `TERMS_DRAFT.md`, DPDP Gazette date, provider country, takedown contact | Listed in `docs/readiness/RELEASE_CHECKLIST.md` | N/A | **HUMAN-ONLY** |
| `F-08` | AUTO-FIXABLE | `README.md` still cited `0.6728` and lacked `D-26` leakage caveat | Synced `README.md` with `docs/CLAIMS.md` (`v0.1.1-trace`) and `D-26` | Pending | Pending |


## Appendix F: Plain-Language Glossary
- **Average Precision (AP / PR-AUC):** Area under the precision-recall curve; primary ranking metric for rare-class detection.
- **Calibration / ECE:** How closely predicted probabilities match observed frequencies (Expected Calibration Error).
- **Abstention:** Returning `insufficient_evidence` instead of a risky guess.
- **Common-Input Group:** Addresses spent together in one transaction; a heuristic that breaks under CoinJoin, PayJoin, and custodial wallets.

## Appendix G: Metric Definitions in Words
Precision (fraction of flagged cases that are positive), Recall (fraction of positives flagged), F1 (harmonic mean of precision and recall), Brier Score (mean squared probability error).

## Appendix H: Dataset Manifest
See `docs/data/MANIFEST.md` and `configs/data/dataset_manifest.json` (12/12 SHA-256 verified in `A2_dataset_sha256.txt`).

## Appendix I: API Reference
See `docs/WEBSITE_ARCHITECTURE.md` and `api/server.py` / `api/routes_public.py`.

## Appendix J: UI Copy Inventory
Centralized in `web/src/content/copy.ts` and `web/src/generated/claimsData.json`, verified by `tests/contract/test_web_copy_and_claims.py`.

## Appendix K: DPDP Compliance Map
# DPDP Act 2023 / DPDP Rules 2025 Compliance Map (DRAFT)

> **Status:** **DRAFT** (`Decision D-30`). Built to full standard now; core obligations apply from **13 May 2027** (verify exact commencement dates in the official Gazette before public launch). Legal sufficiency requires formal legal counsel sign-off.

| Obligation / Principle | Implementation in Code & Schema | Verification Evidence | Open Human Item |
|---|---|---|---|
| **Age Restriction (18+)** | `TraceStore.create_user(..., age_18_confirmed=True)` rejects under-18 registration (`src/chainguard_trace/storage/db.py`); UI enforces checkbox (`AccountTab.tsx`) | `tests/integration/test_accounts_and_public_routes.py` | Legal review of age-gating sufficiency |
| **Itemized Consent Notice** | `consent_accepted=True` + `consent_at` timestamp stored in `users` table; `"do not store my queries"` default (`store_history_opt_in=0`) | `src/chainguard_trace/storage/db.py` | Counsel sign-off on `docs/PRIVACY_DRAFT.md` |
| **Data Minimization & Zero Query Logging** | Anonymous `/v1/public/*` endpoints process ephemerally in memory; `audit_log` records `(actor, action, status, created_at)` only (zero addresses, uploads, or feature values) | `api/routes_public.py`, `src/chainguard_trace/storage/db.py` | Runtime log review on target host |
| **Retention Schedule** | Ephemeral queries: `0s`; Session tokens: `24h` TTL; Opt-in saved sessions: until user deletes or deletes account | `src/chainguard_trace/storage/db.py` | Automated expired-session cleanup cron in prod |
| **Data Principal Rights (Access, Export, Erasure)** | `GET /v1/account/export`, `POST /v1/account/sessions/delete` (single & bulk), `POST /v1/account/api-keys/revoke`, `POST /v1/account/delete` (cascade delete) | `tests/integration/test_accounts_and_public_routes.py` | None |
| **Public Source Lists (Address-Only)** | `PublicSourceRegistry.import_list` accepts plain BTC address strings only; rejects entity/person names | `src/chainguard_trace/live/public_lists.py` | Counsel review of imported list terms |
| **Security & Breach Runbook** | PBKDF2-HMAC-SHA256 (`200k` iters), SHA-256 allowlisted artifacts, SSRF guard, CSP/HSTS; breach runbook in `docs/SECURITY.md` | `docs/SECURITY.md` Section 2 | CERT-In / DPB notification workflow review |
| **Vendor & Provider Disclosure** | Configured Esplora provider (`CHAINGUARD_ESPLORA_URL`), local SQLite / VPS host | `docs/PRIVACY_DRAFT.md` Section 5 | Finalize provider country & hosting vendor |
| **Grievance / Takedown Contact** | Dedicated Takedown & Misuse view in `LegalAndPrivacyPage.tsx` | `web/src/pages/LegalAndPrivacyPage.tsx` | Replace placeholder email in `LAUNCH_CHECKLIST.md` |


## Appendix L: How to Cite
See `web/src/pages/PaperPage.tsx` (BibTeX `chainguard_trace_2026`, `v0.1.1-trace`).

## Appendix M: Readiness Summary
See `docs/readiness/final_readiness_report.md`.
