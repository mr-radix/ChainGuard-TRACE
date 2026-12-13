# Model Card: ChainGuard-TRACE (Elliptic & Elliptic++ Benchmark)

**Version:** 1.0 (2026-12-10)
**Scope:** Historical Bitcoin transaction risk-lead research on Elliptic & Elliptic++ only.

## 1. Intended Use and Non-Claims

- **Intended Use:** Calibrated decision-support risk leads for human review with abstention states (`flag_for_review`, `low_risk_no_flag`, `insufficient_evidence`, `unreliable_period`) and source-linked `EvidenceObject` v1.1 outputs.
- **Non-Claims:** Outputs are not findings of fact, identity, ownership, or guilt. Benchmark models never score live Bitcoin data.

## 2. Data and Period

- **Primary:** Elliptic (`203,769` transactions, `234,355` edges, `49` steps; Train `1..34`, Val `35..39`, Test `40..49`; `77.15%` unknown labels excluded from metrics).
- **Secondary:** Elliptic++ (`182` transaction features; `822,942` unique addresses across `1,268,260` rows evaluated on an address-disjoint temporal split; excluded from public web serving).
- **Manifest:** `configs/data/dataset_manifest.json`, [docs/data/E0_DATA_AUDIT.md](../data/E0_DATA_AUDIT.md).

## 3. Quantitative Performance (5 Seeds `[42..46]`)

- **XGBoost (Engineered):** AP `0.6744`, F1 `0.7078` (Native 165 features: AP `0.6710`, F1 `0.7069`).
- **Random Forest (Engineered):** AP `0.6644 ± 0.0010`, F1 `0.7177 ± 0.0064`.
- **Logistic Regression (Native):** AP `0.2086`, F1 `0.3604`.
- **Static GraphSAGE (2-layer):** AP `0.4235 ± 0.0365`, F1 `0.4441 ± 0.0289` (H1 Negative).
- **Hybrid Full (Gated):** AP `0.5248 ± 0.0533`, F1 `0.5191 ± 0.0439` (H2 Negative: `0/4` rolling windows outside 1-std).
- **Calibration (`E7`) & Fusion (`E9`):** Platt-calibrated XGBoost ECE `0.0242` (vs `0.0479` raw); `state_aware_fusion` F1 `0.7193`, ECE `0.0174`.

## 4. Failure Periods and Limitations

- **Feature-Level Leakage (`D-26`):** Elliptic spans `2016-01` to `2017-10` with address-level aggregates computed at block `575,059`.
- **Step-43 Shift (`E5`, `E8`):** Pre-shift (`40..42`) XGBoost AP `0.8870` collapses to `0.0387` post-shift (`43..49`).
- **Missing Features (`E15`):** At `50%` missing features, XGBoost AP drops to `0.2237`.
- **Artifact Hash:** Verified at startup against `artifacts/release/` allowlist (`api/artifact_loader.py`).
