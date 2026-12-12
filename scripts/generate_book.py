"""Generate the ChainGuard-TRACE book (docs/book/NN_*.md and docs/book/BOOK.md) directly from manifests and CLAIMS.md."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path
from typing import Any


def _git_head() -> str:
    return subprocess.check_output(["git", "rev-parse", "--short", "HEAD"], text=True).strip()


def _load_manifests() -> dict[str, Any]:
    return {
        "p2": json.loads(Path("experiments/phase2_baselines/manifest.json").read_text(encoding="utf-8")),
        "p3": json.loads(Path("experiments/phase3_graph_temporal/manifest.json").read_text(encoding="utf-8")),
        "p4": json.loads(Path("experiments/phase4_reliability/manifest.json").read_text(encoding="utf-8")),
        "p5": json.loads(Path("experiments/phase5_explain_actors/manifest.json").read_text(encoding="utf-8")),
        "p6": json.loads(Path("experiments/phase6_reporting/manifest.json").read_text(encoding="utf-8")),
        "p7": json.loads(Path("experiments/phase7_robustness/manifest.json").read_text(encoding="utf-8")),
        "ds": json.loads(Path("configs/data/dataset_manifest.json").read_text(encoding="utf-8")),
    }


def generate_book() -> list[Path]:
    out_dir = Path("docs/book")
    out_dir.mkdir(parents=True, exist_ok=True)
    head = _git_head()
    m = _load_manifests()
    p2, p3, p4, p5, p6, p7 = m["p2"], m["p3"], m["p4"], m["p5"], m["p6"], m["p7"]

    non_claims = Path("docs/MODEL_CARD_elliptic_trace.md").read_text(encoding="utf-8")
    claims_md = Path("docs/CLAIMS.md").read_text(encoding="utf-8")
    decisions_md = Path("docs/DECISIONS.md").read_text(encoding="utf-8")
    protocol_md = Path("PROTOCOL.md").read_text(encoding="utf-8")
    dpdp_md = Path("docs/DPDP_COMPLIANCE_MAP.md").read_text(encoding="utf-8")
    evidence_idx = Path("docs/readiness/EVIDENCE_INDEX.md").read_text(encoding="utf-8")
    fix_log = Path("docs/readiness/FIX_LOG.md").read_text(encoding="utf-8")

    xgb_eng = p2["e2_engineered"]["xgboost"]
    xgb_nat = p2["e2_native"]["xgboost"]
    rf_eng = p2["e2_engineered"]["random_forest"]
    lr_nat = p2["e2_native"]["logistic_regression"]
    gs_both = p3["e3_static_gnn"]["graphsage_2layer_both"]
    hyb_full = p3["e6_hybrid_ablations"]["hybrid_full"]
    pre_ap = p2["e5_shift_analysis"]["xgboost"]["pre_shift_40_42"]["average_precision"]
    post_ap = p2["e5_shift_analysis"]["xgboost"]["post_shift_43_49"]["average_precision"]
    e7_platt = p4["e7_calibration"]["platt"]["pooled_ece"]
    e7_raw = p4["e7_calibration"]["uncalibrated"]["pooled_ece"]
    e9_f1 = p4["e9_fusion"]["fused"]["f1"]
    e9_ece = p4["e9_fusion"]["fused"]["ece"]
    e10_xgb = p5["e10_explanations"]["by_model"]["xgboost"]
    e11_fan = p5["e11_heuristics"]["fanout_ge_10"]
    e13_xgb = p5["e13_actors"]["models"]["xgboost"]

    chapters: list[tuple[str, str]] = [
        ("00_front_matter.md", f"""# ChainGuard-TRACE: Technical & Operational Reference Book

**Version:** `v0.1.1-trace` | **Commit:** `{head}` | **Date:** 2026-12-12  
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
- **What Works:** Tuned tabular XGBoost on Elliptic (`AP {xgb_eng['ap_mean']:.4f}`), validation-fitted Platt calibration (`ECE {e7_raw:.4f} -> {e7_platt:.4f}`), selective abstention at `0.50` coverage (`0.0073` risk vs `0.0281` always-predict), SHA-256 allowlisted artifact loading, and deterministic report verification (`0.0000` unsupported claims).
- **What Does Not Work:** Static GNNs (`AP {gs_both['ap_mean']:.4f}`, **H1 Negative**), hybrid temporal gating (`0/4` windows outside 1-std, **H2 Not Supported**), unsupervised feature-mean drift lead time (`first_alert_step=None`, **H3 Negative**), Engine W BitcoinHeist (`0.0318` PR-AUC vs `0.0256` base rate), and standalone degree heuristics (`0.0000` precision/recall, **E11**).
- **What Is Disabled / Unknown:** Live 2026 chain ML scoring (`Decision D-25`: Track L deferred); Elliptic++ public serving (`Decision D-27`); dataset annotation display (`Decision D-28`, hidden pending counsel permission).

*Evidence: `B2_manifests.txt`, `A2_dataset_sha256.txt`, commit `{head}`*
"""),
        ("01_purpose_and_scope.md", f"""# Chapter 1: Purpose and Scope

ChainGuard-TRACE is a **free, non-commercial, research-only** Bitcoin transaction-graph risk-lead workbench. It demonstrates how calibrated tabular models, abstention policies, structural heuristics, and evidence-linked reporting behave under temporal evaluation—and documents honestly where they fail.

**Non-Goals:** ChainGuard-TRACE does not perform identity attribution, ownership/control claims, guilt determination, automated enforcement, commercial SaaS scoring, or multi-chain analytics.

*Evidence: `PROTOCOL.md`, `LICENSE`, `B3_claims_banned.txt`, commit `{head}`*
"""),
        ("02_background.md", f"""# Chapter 2: Background

Bitcoin uses an Unspent Transaction Output (UTXO) ledger. Academic benchmarks such as Elliptic annotate transaction subgraphs as `illicit`, `licit`, or `unknown`. These annotations reflect provider heuristics and historical investigations from 2016–2017—they are **not** legal adjudications.

*Evidence: `docs/MODEL_CARD_elliptic_trace.md`, `docs/data/E0_DATA_AUDIT.md`, commit `{head}`*
"""),
        ("03_data.md", f"""# Chapter 3: Data, Provenance, and Leakage Caveats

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

*Evidence: `A2_dataset_sha256.txt`, `docs/data/MANIFEST.md`, `docs/data/E0_DATA_AUDIT.md`, `docs/CLAIMS.md`, `docs/LIVE_MODEL_FEASIBILITY.md`, commit `{head}`*
"""),
        ("04_evaluation_protocol.md", f"""# Chapter 4: The Evaluation Protocol

All experiments follow `PROTOCOL.md` (v1.0 + Amendments A1–A8):
- **Fixed chronological split:** Train `1..34`, Validation `35..39`, Test `40..49`.
- **Pre/Post shift:** Pre-shift `40..42`, Post-shift `43..49`.
- **Rolling windows:** `w1..w4` defined in `configs/splits/elliptic_splits.json`.
- **Leakage rules:** Scalers, imputers, calibrators, and thresholds fit on train/val only; unknown (`-1`) labels excluded from metrics; 5 seeds (`[42..46]`) with time-block bootstrap 95% CIs.

*Evidence: `B1_integrity.txt`, `B2_manifests.txt`, `PROTOCOL.md`, commit `{head}`*
"""),
        ("05_models.md", f"""# Chapter 5: Models and Empirical Results

| Experiment / Model | AP (Mean ± Std) | F1 (Mean ± Std) | Verdict / Role |
|---|---|---|---|
| E2 XGBoost (engineered) | `{xgb_eng['ap_mean']:.4f}` | `{xgb_eng['f1_mean']:.4f}` | Top tabular benchmark |
| E2 XGBoost (native 165) | `{xgb_nat['ap_mean']:.4f}` | `{xgb_nat['f1_mean']:.4f}` | Served champion (`Platt` ECE `{e7_platt:.4f}`) |
| E2 Random Forest (engineered) | `{rf_eng['ap_mean']:.4f} ± {rf_eng['ap_std']:.4f}` | `{rf_eng['f1_mean']:.4f}` | Tabular baseline |
| E2 Logistic Regression (native) | `{lr_nat['ap_mean']:.4f}` | `{lr_nat['f1_mean']:.4f}` | Linear baseline |
| E3 GraphSAGE (2-layer both) | `{gs_both['ap_mean']:.4f} ± {gs_both['ap_std']:.4f}` | `{gs_both['f1_mean']:.4f}` | **H1 Negative** (lower-performing comparison) |
| E6 Hybrid Gated (`hybrid_full`) | `{hyb_full['ap_mean']:.4f} ± {hyb_full['ap_std']:.4f}` | `{hyb_full['f1_mean']:.4f}` | **H2 Not Supported** (`0/4` rolling windows) |
| E13 Elliptic++ Actor XGBoost | `{e13_xgb['ap_mean']:.4f}` | `{e13_xgb['f1_mean']:.4f}` | Private research only (`D-27`) |

*Evidence: `experiments/phase2_baselines/manifest.json`, `experiments/phase3_graph_temporal/manifest.json`, `experiments/phase5_explain_actors/manifest.json`, `B2_manifests.txt`, commit `{head}`*
"""),
        ("06_reliability.md", f"""# Chapter 6: Reliability Layer (Calibration, Abstention, Drift, Fusion)

- **Step-43 Shift Collapse (E5):** XGBoost AP collapses from `{pre_ap:.4f}` (`40..42`) to `{post_ap:.4f}` (`43..49`).
- **Drift Lead Time (H3 Negative):** Unsupervised feature-mean drift `first_alert_step = None` (did not fire before step 43).
- **Calibration (E7):** Platt scaling reduces pooled ECE from `{e7_raw:.4f}` to `{e7_platt:.4f}` (Isotonic: `{p4['e7_calibration']['isotonic']['pooled_ece']:.4f}`).
- **Abstention (H4):** At `0.50` coverage, selective risk `0.0073` `[0.0024, 0.0154]` is strictly below always-predict `0.0281` `[0.0182, 0.0422]`; at operating coverage `0.9874`, 95% CIs overlap (`[0.0154, 0.0391]`).
- **State-Aware Fusion (E9):** F1 `{e9_f1:.4f}`, ECE `{e9_ece:.4f}`.

*Evidence: `experiments/phase4_reliability/manifest.json`, `B4_evidence_50.txt`, commit `{head}`*
"""),
        ("07_explainability_and_evidence.md", f"""# Chapter 7: Explainability and Evidence Schema

- **Deletion Fidelity (E10, H5, n=100):** XGBoost local perturbation beats random-10 by `{e10_xgb['mean_deletion_gap_vs_random']:.4f}` and global-10 by `{e10_xgb['mean_deletion_gap_vs_global']:.4f}`; synthetic planted-motif recovery `1.0000`.
- **EvidenceObject v1.1.0 (`src/chainguard_trace/schema/evidence.py`):** Enforces version fields, valid decision statuses (`flag_for_review`, `low_risk_no_flag`, `insufficient_evidence`, `unreliable_period`, `pattern_only`, `model_disabled`, `model_stale`, `experimental_model_score`), explicit `not_evaluated` states (`calibrated_score=None`), non-empty `source_pointers`, and standing non-claims.

*Evidence: `B1_integrity.txt`, `B4_evidence_50.txt`, `B5_explain_heuristics.txt`, commit `{head}`*
"""),
        ("08_forensic_heuristics.md", f"""# Chapter 8: Forensic Heuristics

`src/chainguard_trace/forensics/runner.py` executes 6 structural detectors (`common_input_clustering`, `coinjoin_heuristic`, `taint_trace` with `haircut`/`poison`/`fifo`, `monotonic_peel_chain`, `fanout_ge_10`, `behavior_drift`).
- **E11 Benchmark:** `fanout_ge_10` measured precision `{e11_fan['precision']:.4f}`, recall `{e11_fan['recall']:.4f}` at base rate `{e11_fan['base_rate']:.4f}` on Elliptic++ test `40..49`.
- **Semantics:** Outputs are **pattern statuses** (`matched` / `not_matched` / `not_evaluable`), never verdicts; `not_matched` is always accompanied by *"does not indicate safety"*.

*Evidence: `B5_explain_heuristics.txt`, `experiments/phase5_explain_actors/manifest.json`, commit `{head}`*
"""),
        ("09_grounded_reporting.md", f"""# Chapter 9: Grounded Reporting & Adversarial Verifier

Across `n={p6['n_cases']}` real Elliptic cases and 2 local LLM families (`gemma3:4b`, `qwen3.5:4b`):
- `S1` (unconstrained) unsupported-claim rate: `{p6['settings']['S1_unconstrained']['unsupported_claim_rate']:.4f}`
- `S2` (retrieved, no verifier): `{p6['settings']['S2_retrieved_no_verifier']['unsupported_claim_rate']:.4f}`
- `S3` (retrieved + hardened `verify_report`): `{p6['settings']['S3_retrieved_plus_verifier']['unsupported_claim_rate']:.4f}`

The deterministic verifier (`src/chainguard_trace/reporting/pipeline.py`) rejects 24/24 adversarial probes including Cyrillic homoglyphs, wrong units, case/tx ID mismatches, and prohibited terms (`F-05`). The Reports UI remains hidden (`Decision D-23`).

*Evidence: `B6_reporting_verifier.txt`, `experiments/phase6_reporting/manifest.json`, commit `{head}`*
"""),
        ("10_live_model_track.md", f"""# Chapter 10: Live-Model Track (Track L — Path B Deferred)

Per `docs/LIVE_MODEL_FEASIBILITY.md` and `Decision D-25`, Track L1/L2 is **deferred**:
- Elliptic `txId`s are anonymized integers (DFRWS 2026 reports a third-party ~99.5% mapping, treated as unverified derivative, never redistributed).
- Elliptic++ addresses span 2016–2017 (~9 years stale in 2026) and lack a verified repository licence (`D-27`).
- Live Model scoring stays disabled in the UI (`"Experimental live model: not enabled: no validated model for current chain data"`).

*Evidence: `docs/LIVE_MODEL_FEASIBILITY.md`, `docs/DECISIONS.md` (`D-25`–`D-27`), commit `{head}`*
"""),
        ("11_system_architecture.md", f"""# Chapter 11: System Architecture

See `docs/WEBSITE_ARCHITECTURE.md` for full route details. The web tier (`api/server.py`, `api/routes_public.py`) serves the local-bundled React 19 + TypeScript SPA (`web/dist/`) and versioned `/v1/*` JSON endpoints, loading models strictly via SHA-256 allowlist (`api/artifact_loader.py`).

*Evidence: `B7_B8_api_web_integration.txt`, `docs/WEBSITE_ARCHITECTURE.md`, commit `{head}`*
"""),
        ("12_using_the_app.md", f"""# Chapter 12: Using the Web Application

1. **Overview:** Short hero intro, clickable Playground tool cards, Live Model status.
2. **Playground:**
   - *Benchmark Explorer:* Browse capped Elliptic `txId`s, score via `elliptic_xgb_platt_champion`, inspect `EvidenceObject` and 1-hop interactive graph.
   - *Model Lab:* Compare Evaluation Cards, Step-43 shift chart, and H4 selective-risk explorer.
   - *Try Your Own Data (Rows):* Download 165-feature CSV template, score up to 50 rows with OOD abstention.
   - *GraphSAGE (Comparison):* Score synthetic or custom graphs (`<=100` nodes, `<=300` edges) with inductive GraphSAGE (`lower_performing_comparison`).
   - *Heuristics Lab:* Run 6 structural detectors with interactive graph visual and Evaluation Cards.
   - *Live On-Chain Check:* Real-time BTC address/txid lookup via Esplora with SHA-256 input/facts hashes and dual GUI + JSON report.
3. **Evidence & Claims** and **Paper** and **Footer Legal/DPDP Pages.**

*Evidence: `B7_B8_api_web_integration.txt`, `A3_baselines.txt`, commit `{head}`*
"""),
        ("13_security.md", f"""# Chapter 13: Security Controls and Residual Risks

Controls documented in `docs/SECURITY.md`: SHA-256 artifact allowlist (no `pickle`/`joblib` in web tier), `ALLOWED_SCORE_KEYS`, SSRF host allowlist + circuit breaker, path-traversal guard on static files, CSV-injection escaping, PBKDF2-HMAC-SHA256 (`200k` iters), CSP/HSTS headers, zero query logging, and `0` secrets found in git history (`B9_B11_history_scan.txt`).

*Evidence: `B9_B11_history_scan.txt`, `docs/SECURITY.md`, commit `{head}`*
"""),
        ("14_privacy_and_dpdp.md", f"""# Chapter 14: Privacy and DPDP Act 2023 / Rules 2025

All legal documents remain `DRAFT` (`Decision D-30`). Core DPDP obligations apply from 13 May 2027 (verify in Gazette). Full mapping in `docs/DPDP_COMPLIANCE_MAP.md` and `docs/PRIVACY_DRAFT.md`.

*Evidence: `B10_B11_B12_docs_check.txt`, `docs/DPDP_COMPLIANCE_MAP.md`, commit `{head}`*
"""),
        ("15_licences_and_publication.md", f"""# Chapter 15: Licences and Publication Policy

- **Code:** Non-Commercial Personal & Educational Use License (`LICENSE`).
- **Datasets:** See `DATA_LICENSES.md` and `NOTICE`. Raw datasets and historical `.joblib`/`.pt` blobs must NOT be published to public GitHub (`F-02`, see `HISTORY_CLEANUP.md`).

*Evidence: `B9_B11_history_scan.txt`, `DATA_LICENSES.md`, `NOTICE`, commit `{head}`*
"""),
        ("16_ethics_and_responsible_use.md", f"""# Chapter 16: Ethics and Responsible Use

See `docs/ETHICS_AND_RELEASE.md` and `docs/TERMS_DRAFT.md`. Prohibited: automated enforcement, identity attribution, harassment, doxxing, or commercial tiers. Takedown process is documented in the footer and `TERMS_DRAFT.md`.

*Evidence: `docs/ETHICS_AND_RELEASE.md`, `docs/TERMS_DRAFT.md`, commit `{head}`*
"""),
        ("17_operations.md", f"""# Chapter 17: Operations and Deployment

See `docs/DEPLOY.md`, `deployment/Dockerfile.web`, `deployment/Caddyfile`, and `docker-compose.yml` for non-root container build, automatic TLS, backup/restore, and rollback procedures.

*Evidence: `B10_B11_B12_docs_check.txt`, `docs/DEPLOY.md`, commit `{head}`*
"""),
        ("18_reproducibility_guide.md", f"""# Chapter 18: Reproducibility Guide

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.lock.txt
python scripts/reproduce_all.py
python scripts/export_release_artifact.py
python scripts/export_graphsage_artifact.py
```
Batch XGBoost latency: `{p7['efficiency']['inference_ms_per_tx']} ms/tx`; 50% missing attributes degrades AP `{p7['robustness']['clean']['average_precision']:.4f} -> {p7['robustness']['missing_attrs_50pct']['average_precision']:.4f}`.

*Evidence: `A2_dataset_sha256.txt`, `A4_clean_clone.txt`, `experiments/phase7_robustness/manifest.json`, commit `{head}`*
"""),
        ("19_limitations_and_open_problems.md", f"""# Chapter 19: Limitations and Open Problems

1. Elliptic 2016–2017 pre-SegWit era + block `575,059` future address aggregates (`D-26`).
2. Step-43 regime shift collapse without unsupervised drift lead time (`H3 Negative`).
3. No recent labeled dataset for 2026 live scoring (`D-25`).
4. Elliptic++ lacks a verified licence (`D-27`).
5. Legal, counsel, and hosting items remain `HUMAN-ONLY` in `RELEASE_CHECKLIST.md`.

*Evidence: `PROTOCOL.md`, `docs/CLAIMS.md`, `docs/LAUNCH_CHECKLIST.md`, commit `{head}`*
"""),
        ("20_roadmap.md", f"""# Chapter 20: Roadmap

1. Complete `HISTORY_CLEANUP.md` on a fresh clone before any public GitHub push (`T1`).
2. Clear `HUMAN-ONLY` legal, dataset-permission, and provider-terms items (`T2`).
3. Revisit Track L only with recent labeled/PU data, bulk chain access, and a dated `PROTOCOL.md` amendment.

*Evidence: `docs/DECISIONS.md`, `docs/readiness/HISTORY_CLEANUP.md`, commit `{head}`*
"""),
        ("21_appendices.md", f"""# Appendices

## Appendix A: Claims Register (`docs/CLAIMS.md`)
{claims_md}

## Appendix B: Decision Log (`docs/DECISIONS.md`)
{decisions_md}

## Appendix C: Protocol & Amendments (`PROTOCOL.md`)
{protocol_md}

## Appendix D: Evidence Index (`docs/readiness/EVIDENCE_INDEX.md`)
{evidence_idx}

## Appendix E: Fix Log (`docs/readiness/FIX_LOG.md`)
{fix_log}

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
{dpdp_md}

## Appendix L: How to Cite
See `web/src/pages/PaperPage.tsx` (BibTeX `chainguard_trace_2026`, `v0.1.1-trace`).

## Appendix M: Readiness Summary
See `docs/readiness/final_readiness_report.md`.
"""),
    ]

    written: list[Path] = []
    combined_parts: list[str] = []
    for fname, body in chapters:
        p = out_dir / fname
        p.write_text(body.strip() + "\n", encoding="utf-8")
        written.append(p)
        combined_parts.append(body.strip())

    book_path = out_dir / "BOOK.md"
    book_path.write_text("\n\n---\n\n".join(combined_parts) + "\n", encoding="utf-8")
    written.append(book_path)
    print(f"[generate_book] Wrote {len(written)} files to {out_dir}")
    return written


if __name__ == "__main__":
    generate_book()
