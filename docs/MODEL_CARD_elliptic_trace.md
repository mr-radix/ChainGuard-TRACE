# Model Card: ChainGuard-TRACE (Elliptic & Elliptic++ Risk Assessment)

**Version:** 1.0 (2026-12-10)  
**Scope:** Bitcoin transaction and address risk-lead scoring on Elliptic & Elliptic++ only.

## 1. Intended Use & Non-Claims
- **Intended Use:** Decision-support risk leads for human investigators with calibrated probabilities, abstention states (`flag_for_review`, `low_risk_no_flag`, `insufficient_evidence`, `unreliable_period`), and source-linked `EvidenceObject` v1 outputs.
- **Standing Non-Claims:**
  1. Outputs are risk assessments and investigative leads, not findings of fact.
  2. Dataset labels are annotations from a data provider, not ground truth about criminal behavior.
  3. Clusters and heuristics are probabilistic; they can be wrong, especially with CoinJoin or custodial patterns.
  4. Performance on historical benchmarks does not predict performance on future or different data.
  5. Only Bitcoin on the listed datasets is validated.

## 2. Training & Evaluation Data
- **Primary:** Elliptic (`203,769` transactions, `234,355` edges, `49` steps; Train `1..34`, Val `35..39`, Test `40..49`; unknown `-1` labels excluded from metrics).
- **Secondary:** Elliptic++ (`182` transaction features; `822,942` unique addresses across `1,268,260` rows evaluated on an address-disjoint temporal split).
- **Manifest:** `configs/data/dataset_manifest.json`, `docs/data/E0_DATA_AUDIT.md`.

## 3. Quantitative Performance (5 Seeds `[42..46]`)
- **Tabular (Elliptic Test `40..49`, chronological split with feature-level leakage caveats):** `xgboost` (engineered) AP `0.6744` / F1 `0.7078` (native AP `0.6710` / F1 `0.7069`); `random_forest` (engineered) AP `0.6644 ± 0.0010` / F1 `0.7177 ± 0.0064`; `logistic_regression` (native) AP `0.2086` / F1 `0.3604`.
- **Static GNNs (Elliptic Test `40..49`):** `graphsage_2layer_both` AP `0.4235 ± 0.0365` / F1 `0.4441 ± 0.0289` (**H1 Negative**: tabular models beat static GNNs).
- **Hybrid Gated Model:** `hybrid_full` AP `0.5248 ± 0.0533` / F1 `0.5191 ± 0.0439` (**H2 Not Supported / Negative**: rolling-origin windows `w1..w4` run across 5 seeds; `hybrid_full` beats static GNN on `4/4` windows, but beats `hybrid_static_no_temporal` outside 1-std on `0/4` windows).
- **Elliptic++ Transfer & Actors (Private Research Only, `D-27`):** `xgboost` TX AP `0.6823`; Actor (address-disjoint) AP `0.2693` / F1 `0.3557`.
- **Calibration & Fusion (E7, E9):** Platt-calibrated XGBoost ECE `0.0242` (vs `0.0479` raw); `state_aware_fusion` F1 `0.7193`, ECE `0.0174`.
- **Grounded Reporting (E14, Amendment A5):** Across `gemma3:4b` and `qwen3.5:4b` (`n=30`, real `txId`s), unsupported-claim rate drops from `1.0000` (`S1`) and `0.9056` (`S2`) to `0.0000` (`S3` with hardened `verify_report`).

## 4. Known Failure Modes & Limitations
- **Feature-Level Leakage & Era (`Decision D-26`):** Elliptic spans `2016-01` to `2017-10` (mostly pre-SegWit). Local features include address-level aggregates computed at one future reference time (block `575,059`) and train/test splits share addresses; evaluations are chronological splits with feature-level leakage caveats, not leakage-free.
- **Step-43 Distribution Shift (E5, E8):** Pre-shift (`40..42`) XGBoost AP `0.8870` collapses to `0.0387` post-shift (`43..49`). Unsupervised feature-mean drift did not fire before step 43 (**H3 Negative**).
- **Missing Attributes (E15):** At `50%` missing features, XGBoost AP drops from `0.6710` to `0.2237`.
- **Heuristics (E11):** Standalone degree/fan-out rules achieved `0.0000` precision/recall on Elliptic++ test `40..49`.
