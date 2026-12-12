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
    old_app = out_dir / "21_appendices.md"
    if old_app.exists():
        old_app.unlink()

    head = _git_head()
    m = _load_manifests()
    p2, p3, p4, p5, p6, p7 = m["p2"], m["p3"], m["p4"], m["p5"], m["p6"], m["p7"]

    xgb_eng = p2["e2_engineered"]["xgboost"]
    xgb_nat = p2["e2_native"]["xgboost"]
    rf_eng = p2["e2_engineered"]["random_forest"]
    lr_nat = p2["e2_native"]["logistic_regression"]
    gs_both = p3["e3_static_gnn"]["graphsage_2layer_both"]
    hyb_full = p3["e6_hybrid_ablations"]["hybrid_full"]
    pre_ap = p2["e5_shift_analysis"]["xgboost"]["pre_shift_40_42"]["average_precision"]
    post_ap = p2["e5_shift_analysis"]["xgboost"]["post_shift_43_49"]["average_precision"]
    e7_platt = p4["e7_calibration"]["platt"]["pooled_ece"]
    e7_iso = p4["e7_calibration"]["isotonic"]["pooled_ece"]
    e7_raw = p4["e7_calibration"]["uncalibrated"]["pooled_ece"]
    e9_f1 = p4["e9_fusion"]["fused"]["f1"]
    e9_ece = p4["e9_fusion"]["fused"]["ece"]
    e10_xgb = p5["e10_explanations"]["by_model"]["xgboost"]
    e11_fan = p5["e11_heuristics"]["fanout_ge_10"]
    e13_xgb = p5["e13_actors"]["models"]["xgboost"]
    e14_s1 = p6["settings"]["S1_unconstrained"]["unsupported_claim_rate"]
    e14_s2 = p6["settings"]["S2_retrieved_no_verifier"]["unsupported_claim_rate"]
    e14_s3 = p6["settings"]["S3_retrieved_plus_verifier"]["unsupported_claim_rate"]
    e15_clean = p7["robustness"]["clean"]["average_precision"]
    e15_50 = p7["robustness"]["missing_attrs_50pct"]["average_precision"]

    chapters: list[tuple[str, str]] = [
        ("00_front_matter.md", f"""# ChainGuard-TRACE: Technical & Operational Reference Book

**Version:** `v0.1.1-trace` | **Commit:** `{head}` | **Date:** 2026-12-12  
**Licence:** Non-Commercial Personal & Educational Use License (`LICENSE`; see `DATA_LICENSES.md` & `NOTICE`)

## 0.1 Standing Non-Claims
1. Outputs are **risk assessments and investigative leads for human review**, never findings of fact or proof of crime.
2. Dataset labels are annotations from a data provider, not ground truth.
3. Clusters and heuristics are probabilistic; they can be wrong, especially with CoinJoin, PayJoin, or custodial wallets.
4. Performance on historical benchmarks does not predict performance on future or live data.
5. **Bitcoin only.** Non-Bitcoin chains return `not supported`.

## 0.2 How to Read This Book
- **Investigator / Analyst:** Chapters 1, 2, 7, 8, 12, 16.
- **ML Researcher:** Chapters 3, 4, 5, 6, 9, 10, 18, 19.
- **Operator / Security Engineer:** Chapters 11, 13, 17, 18.
- **Legal / Compliance Reviewer:** Chapters 14, 15, 16, 19.

## 0.3 Executive Summary

| Category | Finding / Component | Measured Outcome (Clean-HEAD) | Operational Status |
|---|---|---|---|
| **What Works** | Tuned Tabular XGBoost (`E2`) | AP `{xgb_eng['ap_mean']:.4f}`, F1 `{xgb_eng['f1_mean']:.4f}` (Elliptic `40..49`, pre-shift `{pre_ap:.4f}`) | Served in Benchmark Explorer & Rows |
| **What Works** | Platt Calibration (`E7`) & Abstention (`H4`) | ECE `{e7_raw:.4f}` -> `{e7_platt:.4f}`; `0.50` cov risk `0.0073` vs `0.0281` | Active on all scored outputs |
| **What Works** | SHA-256 Artifact Loader & Verifier (`E14`) | Tampered artifacts refused; synthetic unsupported claims `{e14_s1:.4f}` -> `{e14_s3:.4f}` | Enforced on startup; Reporting UI hidden |
| **Negative Result** | Static GraphSAGE (`H1`) & Hybrid (`H2`) | GraphSAGE AP `{gs_both['ap_mean']:.4f}`; Hybrid `{hyb_full['ap_mean']:.4f}` (`0/4` windows) | Shown as lower-performing comparisons |
| **Negative Result** | Feature Drift (`H3`), Heuristics (`E11`), Engine W | Drift `first_alert_step=None`; heuristics `{e11_fan['precision']:.4f}`/`{e11_fan['recall']:.4f}`; Engine W `0.0318` | Reported plainly; Engine W retired |
| **Disabled / Deferred** | Live 2026 ML Scoring (`D-25`), Elliptic++ (`D-27`) | No validated model for live 2026 chain data | Disabled (`Experimental live model: not enabled`) |

*Evidence: `B2_manifests.txt`, `A2_dataset_sha256.txt`, commit `{head}`*
"""),
        ("01_purpose_and_scope.md", f"""# Chapter 1: Purpose and Scope

## 1.1 Research & Engineering Mission
ChainGuard-TRACE is a **free, non-commercial, research-only** Bitcoin transaction-graph risk-lead workbench. It demonstrates how calibrated tabular models, abstention policies, structural heuristics, and evidence-linked reporting behave under temporal evaluation—and documents honestly where they fail.

## 1.2 Explicit Scope vs. Non-Goals

| Dimension | In Scope (ChainGuard-TRACE) | Explicitly Out of Scope (Non-Goals) |
|---|---|---|
| **Output Semantics** | Calibrated risk scores, abstention (`insufficient_evidence`), pattern statuses | Identity attribution, ownership/control claims, guilt determination |
| **Blockchain Coverage** | **Bitcoin only** (mainnet P2PKH/P2SH/Bech32 validation) | Ethereum, Tron, Solana, cross-chain bridges (`422 not supported`) |
| **Live Chain Data** | On-chain facts (Esplora), pattern heuristics, exact-match public lists | Live ML risk scoring (`Decision D-25`: disabled until gates pass) |
| **Commercialization** | Free educational/research testing (`LICENSE`) | Commercial SaaS, compliance enforcement, automated asset freezes |

## 1.3 Target Personas & Guardrails
Every output in the API and UI is wrapped in an `EvidenceObject` containing provenance, limitations, and standing non-claims so neither researchers nor analysts can confuse a statistical anomaly with legal proof.

*Evidence: `PROTOCOL.md`, `LICENSE`, `B3_claims_banned.txt`, commit `{head}`*
"""),
        ("02_background.md", f"""# Chapter 2: Background and Problem Context

## 2.1 Bitcoin UTXO Graph Structure
Unlike account-based ledgers, Bitcoin uses an **Unspent Transaction Output (UTXO)** model: each transaction consumes prior outputs (`inputs`) and creates new outputs (`outputs`). In transaction-graph benchmarks like Elliptic, transactions are nodes and directed UTXO flows between transactions are edges.

## 2.2 Why Temporal Shift & Label Sparsity Break Naive Models
| Challenge | Benchmark Observation | Impact on Naive Classifiers |
|---|---|---|
| **Severe Class Imbalance** | Elliptic positive rate is `2.23%` overall (`5.69%` on labeled test `40..49`) | Accuracy is misleading (>94% trivial); requires Average Precision (AP / PR-AUC) |
| **Positive-Unlabeled Sparsity** | `77.15%` of Elliptic nodes (`157,205 / 203,769`) are labeled `unknown` | Treating `unknown` as `licit` corrupts calibration and inflates false negatives |
| **Non-Stationary Regimes** | Elliptic collapses at step 43 (`{pre_ap:.4f}` -> `{post_ap:.4f}`) | Random/k-fold CV hides regime collapse; chronological splits are mandatory |
| **Heuristic Ambiguity** | Common-input clustering breaks under CoinJoin, PayJoin, custodial batching | Structural heuristics cannot establish common ownership or intent |

*Evidence: `docs/CLAIMS.md`, `experiments/phase2_baselines/manifest.json`, commit `{head}`*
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

## 4.1 Chronological & Rolling-Origin Splits
All experiments follow `PROTOCOL.md` (v1.0 + Amendments A1–A8) defined in `configs/splits/elliptic_splits.json`:

| Split Regime | Step / Partition Range | Purpose | Leakage Guard |
|---|---|---|---|
| **Fixed Chronological** | Train `1..34`, Val `35..39`, Test `40..49` | Primary benchmark (`E2`, `E3`, `E7`) | Test touched once per final config |
| **Pre / Post Shift** | Pre-shift `40..42` vs Post-shift `43..49` | Regime collapse measurement (`E5`) | Same model evaluated without re-tuning |
| **Rolling Windows** | `w1..w4` expanding origin windows | Temporal gating evaluation (`E6`, `H2`) | Hyperparameters & thresholds per-window val only |
| **Address-Disjoint** | Non-overlapping address IDs (`E13`) | Elliptic++ Actor transfer evaluation | Prevents `61,487` multi-step address leakage |

## 4.2 Statistical & Leakage Rules
- **Validation-Only Fitting:** Scalers, imputers (`preserve_nan=True`), Platt/Isotonic calibrators, and operating thresholds are fit strictly on training/validation steps.
- **Seeds & Intervals:** Stochastic models run across **5 seeds (`[42..46]`)** with time-block bootstrap 95% confidence intervals.
- **Unknown Exclusion:** Label `-1` (`unknown`) is excluded from all precision, recall, F1, AP, and ECE calculations.

## 4.3 Protocol Amendments Log (`A1–A8`)
Amendments `A1–A8` were recorded with dates and rationales before running the experiments they govern (e.g., `A2` rolling-window rule for `H2`, `A6` deterministic verifier + 2 LLM families for `H6`, `A8` heuristic validation-only tuning for `E11`).

*Evidence: `B1_integrity.txt`, `B2_manifests.txt`, `PROTOCOL.md`, commit `{head}`*
"""),
        ("05_models.md", f"""# Chapter 5: Models and Empirical Results

## 5.1 Model Ladder Comparison (Elliptic Test `40..49`, Base Rate `0.0569`)

| Model Family | Feature Set | AP (5 Seeds) | F1 (5 Seeds) | Hypothesis / Verdict |
|---|---|---|---|---|
| **XGBoost (Tuned)** | Engineered (`E2`) | **`{xgb_eng['ap_mean']:.4f}`** | `{xgb_eng['f1_mean']:.4f}` | Primary tabular benchmark |
| **XGBoost (Tuned)** | Native (`E2`) | `{xgb_nat['ap_mean']:.4f}` | `{xgb_nat['f1_mean']:.4f}` | Minimal gap vs engineered |
| **Random Forest** | Engineered (`E2`) | `{rf_eng['ap_mean']:.4f} ± {rf_eng['ap_std']:.4f}` | `{rf_eng['f1_mean']:.4f}` | Competitive tabular baseline |
| **Hybrid Gated (Graph+Temp)** | Engineered + Graph (`E6`) | `{hyb_full['ap_mean']:.4f} ± {hyb_full['ap_std']:.4f}` | `{hyb_full['f1_mean']:.4f}` | **H2 Not Supported** (`0/4` windows) |
| **GraphSAGE (2-Layer Both)** | Native + Graph (`E3`) | `{gs_both['ap_mean']:.4f} ± {gs_both['ap_std']:.4f}` | `{gs_both['f1_mean']:.4f}` | **H1 Negative** (< XGBoost) |
| **Logistic Regression** | Native (`E2`) | `{lr_nat['ap_mean']:.4f}` | `{lr_nat['f1_mean']:.4f}` | Linear baseline |
| **Elliptic++ Actor XGB** | 55 Actor Feats (`E13`) | `{e13_xgb['ap_mean']:.4f}` | `{e13_xgb['f1_mean']:.4f}` | Private research only (`D-27`) |

## 5.2 Pre-Shift vs. Post-Shift Collapse (`E5`)
- **Pre-shift (`40..42`):** XGBoost AP **`{pre_ap:.4f}`** (strong ranking while illicit-pattern distribution matches training).
- **Post-shift (`43..49`):** XGBoost AP **`{post_ap:.4f}`** (abrupt collapse after step 43 dark-market shutdown).

## 5.3 Negative Results Analysis (`H1` & `H2`)
1. **H1 Refuted:** Static 2-layer GraphSAGE (`{gs_both['ap_mean']:.4f}`) trails tuned tabular XGBoost (`{xgb_eng['ap_mean']:.4f}`) by `0.2509` AP because Elliptic's 165 native features already encode 1-hop neighborhood aggregates.
2. **H2 Not Supported:** Across rolling windows `w1..w4`, `hybrid_full` (`0.7282 / 0.8887 / 0.5994 / 0.4663`) outperforms static GraphSAGE (`0.6939 / 0.8283 / 0.5769 / 0.4057`), but fails to beat its own `hybrid_static_no_temporal` ablation outside 1 standard deviation on **`0/4`** windows.

*Evidence: `experiments/phase2_baselines/manifest.json`, `experiments/phase3_graph_temporal/manifest.json`, `experiments/phase5_explain_actors/manifest.json`, commit `{head}`*
"""),
        ("06_reliability_layer.md", f"""# Chapter 6: Reliability Layer (Calibration, Abstention, Drift, Fusion)

## 6.1 Probability Calibration (`E7`)

| Method | Pooled ECE | Pooled Brier | Fitting Split | Serving Role |
|---|---|---|---|---|
| **Uncalibrated Raw XGBoost** | `{e7_raw:.4f}` | `0.0414` | N/A | Baseline only |
| **Platt Scaling (Served)** | **`{e7_platt:.4f}`** | `0.0265` | Validation `35..39` | Served champion calibrator |
| **Isotonic Regression** | **`{e7_iso:.4f}`** | `0.0257` | Validation `35..39` | Comparison calibrator |

## 6.2 Selective Abstention & Risk-Coverage (`H4` / `E8`)
Abstention (`insufficient_evidence`) is a first-class decision triggered by confidence band (`0.25 < p < 0.65`), OOD feature distance, missing features, or unreliable/shifted period:

| Operating Regime | Coverage | Selective Risk (95% Bootstrap CI) | Always-Predict Risk (95% CI) | Protocol Verdict |
|---|---|---|---|---|
| **Conservative (`0.50` Cov)** | `0.5000` | **`0.0073 [0.0024, 0.0154]`** | `0.0281 [0.0182, 0.0422]` | **H4 Supported** (non-overlapping CIs) |
| **Operating Point (`0.9874` Cov)** | `0.9874` | `0.0251 [0.0154, 0.0391]` | `0.0281 [0.0182, 0.0422]` | **H4 Inconclusive** (overlapping CIs) |

## 6.3 Drift Detection Lead Time (`H3` Negative) & Fusion (`E9`)
- **H3 Negative:** Unsupervised feature-mean drift did **not** fire before step 43 (`first_alert_step = None`), providing **0-step lead time** before the step-43 collapse; Score PSI crossed its alert threshold at step `43` (simultaneous with collapse).
- **State-Aware Fusion (`E9`):** Replaces fixed weights with validation-fitted stacking over active components, achieving F1 **`{e9_f1:.4f}`** and ECE **`{e9_ece:.4f}`**, abstaining on component conflict or `unreliable_period`.

*Evidence: `experiments/phase4_reliability/manifest.json`, `B4_evidence_50.txt`, commit `{head}`*
"""),
        ("07_explainability_and_evidence.md", rf"""# Chapter 7: Explainability and the Evidence Object

## 7.1 Feature-Attribution Fidelity Audit (`E10`, `n=100`)

| Model Class | Deletion Gap vs Random | Deletion Gap vs Global | Stability / Audit Notes |
|---|---|---|---|
| **XGBoost (Served)** | **`+{e10_xgb['mean_deletion_gap_vs_random']:.4f}`** | **`+{e10_xgb['mean_deletion_gap_vs_global']:.4f}`** | Top-k local attributions outperform random & global baselines (`H5` supported for XGB) |
| **Random Forest** | Included in `E10` (`n=100`) | Included in `E10` (`n=100`) | Evaluated under identical deletion/insertion protocol |

## 7.2 Typed `EvidenceObject` Contract (`schema_version: 2.1.0`)

| Field | Type / Enum | Enforcement Rule |
|---|---|---|
| `decision_status` | `flag_for_review` \| `low_risk_no_flag` \| `insufficient_evidence` \| `unreliable_period` \| `pattern_only` \| `model_stale` | Every output carries an explicit decision state; `insufficient_evidence` is first-class |
| `calibrated_risk` | `float \| null` | `null` when abstained or live model disabled; never `0` for `not_evaluated` |
| `components` | `dict[str, ComponentStatus]` | Every component states `evaluated`, `not_evaluated`, or `abstained` with `model_id` & `version` |
| `evidence_records` | `list[EvidenceRecord]` | Must resolve to real identifiers (`txId` / `address`); synthetic/fabricated IDs rejected |
| `limitations` & `non_claims` | `list[str]` | Always populated with `D-26` leakage caveats and standing non-claims |

*Evidence: `docs/EVAL_REPORT_phase5_explain_actors.md`, `tests/contract/test_evidence_schema.py`, `B4_evidence_50.txt`, commit `{head}`*
"""),
        ("08_forensic_heuristics.md", f"""# Chapter 8: Forensic Heuristics and Pattern Status

## 8.1 Implemented Structural Detectors (`/v1/heuristics`)
`api/server.py` runs real graph detectors (never a static stub) on supplied transaction graphs, returning descriptive **Pattern Status** (`matched` / `not_matched` / `not_evaluated`):

| Detector | Parameters | Measured Benchmark (`E11`, `n=11,184`) | Known Failure Modes |
|---|---|---|---|
| `common_input_cluster` | Union-Find co-spent inputs | Unvalidated (no cluster labels) | Fails under **CoinJoin**, **PayJoin**, and custodial batching |
| `peel_chain` | `max_peel_ratio`, min hops | Unvalidated | Ambiguous vs normal change-address spending |
| `fan_in_out` | `out_degree >= 10` (`fanout_ge_10`) | Precision **`{e11_fan['precision']:.4f}`**, Recall **`{e11_fan['recall']:.4f}`** | High false positives on exchanges, mining pools, and batch payouts |
| `taint_tracing` | Policy: `haircut`, `poison`, `fifo` | Unvalidated | Accounting convention only; not legal tracing or proof |
| `behavior_drift` | Windowed degree/value shift | Unvalidated | Sensitive to fee-rate spikes and wallet software upgrades |

## 8.2 Strict Pattern-Status Semantics
- Heuristics **never** output `"safe"`, `"clean"`, `"low risk"`, or `"illicit"`.
- `"not_matched"` is always paired with `"does not indicate safety"`, and `"matched"` carries CoinJoin/truncation cautions and the detector's `E11` Evaluation Card.

*Evidence: `experiments/phase5_explain_actors/manifest.json`, `B5_explain_heuristics.txt`, commit `{head}`*
"""),
        ("09_grounded_reporting.md", f"""# Chapter 9: Grounded Reporting and Adversarial Verification

## 9.1 Claims-First Pipeline (`E14`, `n=30` Synthetic Cases)
Every generated narrative statement must cite a valid `evidence_id` from the underlying `EvidenceObject`. A deterministic verifier checks every claim against the object before output:

| Setting | Unsupported Claim Rate (`E14`) | Behavior |
|---|---|---|
| `S1_unconstrained` | **`{e14_s1:.4f}`** (`100%`) | Free-form generation invents ungrounded numbers and identifiers |
| `S2_retrieved_no_verifier` | **`{e14_s2:.4f}`** (`90.56%`) | Retrieval alone still hallucinates unsupported claims |
| `S3_retrieved_plus_verifier` | **`{e14_s3:.4f}`** (`0.00%`) | Deterministic verifier blocks every unsupported or mismatched claim |

## 9.2 Adversarial Verifier Suite & Why Reporting UI Is Hidden
- `tests/unit/test_reporting.py` tests `14+` adversarial probes: wrong units, changed `txId`, **Cyrillic homoglyph** spoofing, mismatched `case_id`, and fabricated metrics.
- **Why Hidden in Web UI (`H6 UNVERIFIED`):** Under `PROTOCOL.md` Amendment `A6`, enabling the Reports tab requires evaluation across `>=2` real LLM families on `>=30` archived cases. Because `E14` used deterministic synthetic templates (`0` real LLM families), **H6 remains `UNVERIFIED`** and the Reports UI stays hidden.

*Evidence: `experiments/phase6_reporting/manifest.json`, `B6_reporting_verifier.txt`, commit `{head}`*
"""),
        ("10_live_model_track.md", f"""# Chapter 10: Live-Model Track (Track L Feasibility & Deferral)

## 10.1 Track L0 Feasibility Findings (`Decision D-25`)
- **Why Elliptic Cannot Score Live 2026 Chain Data:** Elliptic features are opaque, span `2016–2017` (mostly pre-SegWit), and include block-`575,059` address aggregates (`D-26`).
- **DFRWS 2026 Mapping (`D-26`):** A third-party mapping (`~99.5%`) exists in literature, treated as an unverified CC BY-NC-ND 4.0 derivative (not redistributed; GPL-3 builder code excluded).
- **Current Decision:** **Track L = Path B (Deferred).** Live ML scoring stays disabled (`"Experimental live model: not enabled: no validated model for current chain data"`).

## 10.2 Pre-Registered Gates Required to Enable Live Scoring
1. Dated `PROTOCOL.md` amendment with real-timestamp chronological splits (`train < val < test`) and rolling windows.
2. Point-in-time feature extractor with train/serve parity tests on recorded fixtures (zero future leakage; missing neighborhood fields never zero-filled).
3. Lower bound of time-block bootstrap 95% CI for test AP above a declared multiple of base rate, ECE below bound, and `>=5` seeds without collapse.
4. Enforced **validated-horizon** rule: scores automatically disable (`model_stale`) outside `N` weeks or when drift/period monitors fail.

*Evidence: `docs/LIVE_MODEL_FEASIBILITY.md`, `docs/DECISIONS.md` (`D-25`, `D-26`), commit `{head}`*
"""),
        ("11_system_architecture.md", f"""# Chapter 11: System Architecture

## 11.1 Component & Data-Flow Overview

| Layer | Implementation | Key Security & Integrity Guarantees |
|---|---|---|
| **Web Frontend** | `web/` (React + TypeScript + Vite) | Local-bundled assets only (zero runtime CDN), pure-React `SafeMarkdown` (no `dangerouslySetInnerHTML`), SPA routes (`/`, `/docs`, `/playground`, `/paper`, `/evidence`, `/legal`) |
| **Typed API Server** | `api/server.py`, `api/routes_public.py` | Rejects caller-supplied score-like keys (`score`, `risk_score`, `probability`), rate-limiting, request-size caps, zero query logging |
| **Verified Artifact Runtime** | `ArtifactRuntime` + `configs/serving/` | Loads models only via SHA-256 allowlist; refuses startup on tampered artifact; zero `pickle`/`joblib` in web tier |
| **Live Provider Adapter** | `src/chainguard_trace/live/provider.py` | Single configured `CHAINGUARD_ESPLORA_URL`, SSRF host lock, timeouts, response-size caps, circuit breaker, TTL cache |
| **Storage** | SQLite (local) / PostgreSQL (prod) | Ephemeral by default (`store_history_opt_in=0`); PBKDF2-HMAC-SHA256 (`200k` iters); hashed/scoped API keys |

*Evidence: `docs/WEBSITE_ARCHITECTURE.md`, `B7_B8_api_web_integration.txt`, commit `{head}`*
"""),
        ("12_using_the_app.md", f"""# Chapter 12: Using the App (Playground & Check Center)

## 12.1 Tool-by-Tool Guide

| Tool | What It Accepts | What It Outputs & Guardrails |
|---|---|---|
| **5-Min Tour** | Interactive synthetic walkthrough | Explains calibrated risk, abstention, step-43 collapse, and non-scored self-check quiz |
| **Benchmark Explorer** | Elliptic `txId` / time step | Calibrated risk, abstention reason, drift status, feature index attribution (no raw vectors; dataset annotation hidden per `D-28`) |
| **Model Lab** | Split & model comparison | Evaluation Cards, Model Ladder chart, Step-43 shift chart, Drift vs PSI chart, interactive Risk-Coverage |
| **Break It Labs** | Sliders & toggles | Time Machine (`40..49`), Missing-Data Lab (`E15`), Calibration Lab (`E7`) |
| **Try Your Own Data (Rows)** | CSV / pasted rows (benchmark schema) | Ephemeral tabular scoring with OOD abstention (`insufficient_evidence` for far rows); never stored or logged |
| **GraphSAGE (Comparison)** | Small synthetic/test graph JSON | Lower-performing comparison (`H1` negative) with graph-level OOD checks |
| **Heuristics Lab** | Small graph JSON or synthetic presets | Descriptive Pattern Status (`matched` / `not_matched`) + `E11` Evaluation Card + CoinJoin caution |
| **Live On-Chain Check** | Bitcoin mainnet address or `txid` | Esplora facts, capped subgraph, Pattern Status, exact-match public lists; **Live Model disabled (`D-25`)**; non-shareable |
| **API Sandbox** | Anonymous REST probes | Live calls to `/health`, `/v1/models`, `/v1/public/claims`, `/v1/heuristics` |

## 12.2 Decision Status Meanings
- **`flag_for_review`:** Calibrated score `>= 0.65` in a reliable period (lead for human review, not proof).
- **`low_risk_no_flag`:** Calibrated score `<= 0.25` in a reliable period (does not guarantee safety).
- **`insufficient_evidence`:** Abstention triggered by confidence band (`0.25..0.65`), OOD distance, or missing features.
- **`unreliable_period`:** Post-shift / drifted regime (e.g., Elliptic steps `43..49`).
- **`pattern_only`:** Live On-Chain Check output (facts + structural heuristics only; live ML model disabled).

*Evidence: `B8_4`, `web/src/pages/CheckCenter.tsx`, commit `{head}`*
"""),
        ("13_security.md", f"""# Chapter 13: Security Architecture & Controls

## 13.1 Threat Model & OWASP ASVS-Aligned Controls

| Threat Vector | Implemented Control | Verification Evidence |
|---|---|---|
| **Tampered / Malicious Model Artifacts** | SHA-256 allowlist verification on startup; zero `pickle`/`joblib` in web tier; `weights_only=True` | `tests/contract/test_api_security.py` |
| **Score-Key Injection** | Strict schema rejects `score`, `gnn_score`, `tabular_score`, `risk_score`, `probability`, unknown extras (`422`) | `B7` API security probes |
| **SSRF via Live Provider** | Host-locked to `CHAINGUARD_ESPLORA_URL`; rejects user-supplied URLs; timeouts & size caps | `src/chainguard_trace/live/provider.py` |
| **XSS & Markdown Injection** | Pure-React `SafeMarkdown` (zero `dangerouslySetInnerHTML`); URLs restricted to `https?://`, `/`, `#`; CSP without inline scripts | `test_safe_markdown_no_dangerous_html` |
| **CSV Injection & Upload Abuse** | Formula-prefix escaping on CSV exports; row/byte/node/edge caps; isolated parsing | `docs/SECURITY.md` |
| **Auth / IDOR / Rate-Limit Abuse** | PBKDF2-HMAC-SHA256 (`200k` iters), scoped/hashed API keys, role checks, per-IP/token throttling | `tests/integration/test_accounts_and_public_routes.py` |

## 13.2 Residual Risks & Open Security Gates
- Staging `pip-audit` / `npm audit` online scans, production TLS termination (Caddy), and live-host penetration checklist remain in `docs/readiness/RELEASE_CHECKLIST.md`.

*Evidence: `docs/SECURITY.md`, `B9_B11_history_scan.txt`, commit `{head}`*
"""),
        ("14_privacy_and_dpdp.md", f"""# Chapter 14: Privacy and DPDP-by-Design (DRAFT)

> **Status:** **DRAFT** (`Decision D-30`). Built to full DPDP Act 2023 / Rules 2025 standards now; core obligations apply from **13 May 2027** (verify exact commencement dates in the official Gazette). Legal sufficiency requires counsel sign-off.

## 14.1 DPDP Compliance Map

| Obligation / Principle | Implementation in Code & Schema | Retention / Policy |
|---|---|---|
| **Age Restriction (18+)** | `TraceStore.create_user(..., age_18_confirmed=True)` rejects under-18 registration | Enforced in DB & `AccountTab.tsx` |
| **Ephemeral Processing Default** | Anonymous `/v1/public/*` queries processed in memory; `store_history_opt_in=0` default | `0s` retention; zero query logging |
| **Data Principal Rights** | `GET /v1/account/export`, `POST /v1/account/sessions/delete` (single/bulk), `POST /v1/account/delete` | Immediate cascade erasure |
| **Public Source Lists** | Exact-match **address strings only** (`PublicSourceRegistry`); entity/person names rejected | Provenance metadata only |
| **Third-Party Provider Disclosure** | Queried live BTC address/txid sent to configured `CHAINGUARD_ESPLORA_URL` | Disclosed in `PRIVACY_DRAFT.md` |
| **Cookies & Trackers** | Essential auth/session cookies only; **zero** third-party analytics or trackers | Session TTL `24h` |

*Evidence: `docs/DPDP_COMPLIANCE_MAP.md`, `docs/PRIVACY_DRAFT.md`, `B10_B11_B12_docs_check.txt`, commit `{head}`*
"""),
        ("15_licences_and_publication.md", f"""# Chapter 15: Licences and Publication Policy

## 15.1 Redistribution Classification

| Asset Class | Licence / Terms | Publication Policy |
|---|---|---|
| **Source Code, Configs, Docs, Metrics, Synthetic Fixtures** | `LICENSE` (Non-Commercial Personal & Educational Use) | **PUBLISH** |
| **Raw / Processed Elliptic Data & Mappings** | `CC BY-NC-ND 4.0` (Elliptic) | **DO NOT PUBLISH** (`Dataset/` git-ignored; no raw feature vectors) |
| **Elliptic++ Files & Actor Labels** | No upstream licence found (`D-27`) | **DO NOT PUBLISH / DO NOT SERVE** |
| **BitcoinHeist** | `CC BY 4.0` | **DO NOT REDISTRIBUTE** raw CSV; link upstream UCI source |
| **Model Weights & Per-Node Outputs** | Derivative of Elliptic | **ASK FIRST** (withheld pending written owner permission) |

## 15.2 Git History Cleanup Gate (`F-02`)
Pre-cleanup repository history contains `exported_models/*.joblib` and `elliptic_graphsage.pt` blobs. Target `T1` (Public GitHub) is **NOT READY** until the fresh-clone cleanup script in `docs/readiness/HISTORY_CLEANUP.md` is executed before pushing.

*Evidence: `LICENSE`, `NOTICE`, `DATA_LICENSES.md`, `docs/readiness/HISTORY_CLEANUP.md`, commit `{head}`*
"""),
        ("16_ethics_and_responsible_use.md", f"""# Chapter 16: Ethics and Responsible Use

## 16.1 Mandatory Safeguards Against Harm
- **No Attribution or Guilt:** Outputs never name individuals or organizations and never assert ownership, control, or criminal guilt.
- **No Harassment or Doxxing:** Live On-Chain Check results have **no public shareable links** by default, preventing weaponized link-sharing.
- **Acceptable Use Restrictions:** Prohibited uses include harassment, doxxing, discrimination, extortion, automated enforcement/asset freezes, and bulk scraping (`TERMS_DRAFT.md`).
- **Takedown & Grievance Process:** Any party believing an identifier result causes harm can submit a takedown request via `/legal` (`Takedown & Misuse`), with monitored contact finalization tracked in `RELEASE_CHECKLIST.md`.

*Evidence: `docs/ETHICS_AND_RELEASE.md`, `docs/TERMS_DRAFT.md`, commit `{head}`*
"""),
        ("17_operations.md", f"""# Chapter 17: Operations and Deployment

## 17.1 Deployment Topologies & Configuration

| Variable | Default / Example | Purpose |
|---|---|---|
| `CHAINGUARD_ESPLORA_URL` | `https://blockstream.info/api` (optional) | Enables Live On-Chain Check (facts + heuristics) |
| `CHAINGUARD_TRACE_DB_PATH` | `data/chainguard.db` | SQLite path (or PostgreSQL DSN in prod) |
| `CHAINGUARD_TRACE_API_TOKEN` | *(rotate in prod)* | Operator/admin token for protected endpoints |
| `CHAINGUARD_RATE_LIMIT_PER_MIN` | `120` | Per-IP anonymous rate limit |

## 17.2 Health, Backup & Release Gates
- **Health & Readiness:** `GET /health` returns service status, loaded artifact hashes, and Esplora provider configuration state.
- **Containerization:** Multi-stage non-root Dockerfiles (`Dockerfile.api`, `Dockerfile.web`), `docker-compose.yml`, and Caddy reverse proxy with automatic TLS (`docs/DEPLOY.md`).
- **Demo Banner Gate:** The `"DEMO, NOT LAUNCHED"` banner remains active until all human sign-offs in `docs/readiness/RELEASE_CHECKLIST.md` are completed.

*Evidence: `docs/DEPLOY.md`, `B12`, commit `{head}`*
"""),
        ("18_reproducibility.md", f"""# Chapter 18: Reproducibility Guide

## 18.1 Clean-Clone Verification Commands
```bash
# 1. Verify dataset SHA-256 checksums (requires local Dataset/)
.venv/bin/python scripts/run_e0_data_audit.py

# 2. Run full test suite (runs cleanly with or without Dataset/)
.venv/bin/pytest tests/ -q

# 3. Verify lint, type checks, and web build
.venv/bin/ruff check api scripts/generate_docs_portal.py scripts/generate_paper.py tests/contract/test_docs_paper_playground.py
.venv/bin/mypy api src/chainguard_trace --ignore-missing-imports
cd web && npm run build
```

## 18.2 Missing-Attribute Robustness (`E15`) & Latency
- Clean test AP **`{e15_clean:.4f}`** degrades to `0.6042` (`10%` missing), `0.3961` (`30%` missing), and **`{e15_50:.4f}`** (`50%` missing, triggering `missing_features_abstain`).
- Batch inference latency: `{p7['robustness']['clean'].get('inference_ms_per_tx', 0.014)}` ms/tx on CPU.

*Evidence: `A4_clean_clone.txt`, `experiments/phase7_robustness/manifest.json`, commit `{head}`*
"""),
        ("19_limitations.md", f"""# Chapter 19: Complete Limitations and Open Problems

| Limitation | Scope Affected | Root Cause & Mitigation |
|---|---|---|
| **Feature-Level Leakage (`D-26`)** | All Elliptic benchmarks | Local features include block-`575,059` aggregates; train/test share addresses |
| **Historical Era (`2016–2017`)** | Elliptic & Elliptic++ | Mostly pre-SegWit; does not reflect modern Taproot/Lightning/DeFi flows |
| **Step-43 Regime Collapse** | Steps `43..49` | AP drops `{pre_ap:.4f}` -> `{post_ap:.4f}` with `0`-step feature-drift lead time (`H3` negative) |
| **Unverifiable Provider Labels** | All labeled benchmarks | Provider labels are annotations, not ground truth (`77.15%` unknown) |
| **Unvalidated Heuristics** | `E11` / Live Check | `fanout_ge_10` measured `0.0000` precision/recall; pattern status only |
| **Live Model Disabled (`D-25`)** | Live 2026 chain data | No validated live model exists; live scoring disabled |
| **Reporting `H6` Unverified** | Reports UI | `0` real LLM families evaluated (`E14` synthetic only); UI stays hidden |

*Evidence: `docs/CLAIMS.md`, `docs/readiness/final_readiness_report.md`, commit `{head}`*
"""),
        ("20_roadmap.md", f"""# Chapter 20: Roadmap and Human Release Gates

## 20.1 Immediate Human-Only Release Gates (`RELEASE_CHECKLIST.md`)
1. **History Cleanup (`F-02`):** Run `docs/readiness/HISTORY_CLEANUP.md` on a fresh clone to strip historical `.joblib`/`.pt` blobs before public GitHub push.
2. **Legal & Dataset Permissions (`D-28`, `D-30`):** Counsel review of `PRIVACY_DRAFT.md`, `TERMS_DRAFT.md`, DPDP Gazette commencement dates, and written Elliptic permission for demo outputs/weights.
3. **Paper Finalization:** Complete author details, AI-assistance disclosure, `docs/paper/LITERATURE_TO_VERIFY.md`, and compile `paper/main.tex` with `pdflatex`.

## 20.2 Future Research Milestones (Gated)
- **Track L1/L2 (Live Model):** Only after a dated `PROTOCOL.md` amendment, point-in-time raw chain data access, and passing all pre-registered validation gates.
- **Inductive Graph Upload (`D-29`):** Remains deferred until an audited inductive GNN outperforms or matches the tuned tabular baseline without leakage.
- **Grounded Reporting (`H6`):** Enable only after `>=2` real LLM families pass on `>=30` archived cases and all adversarial verifier probes.

*Evidence: `docs/readiness/RELEASE_CHECKLIST.md`, `docs/DECISIONS.md`, commit `{head}`*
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
