# Benchmark Results Summary

All numbers below are generated from clean-HEAD experiment manifests (`experiments/phase*/manifest.json` and `web/src/generated/claimsData.json`) on the Elliptic chronological split (Train `1..34`, Val `35..39`, Test `40..49`, with feature-level leakage caveats per [Decision D-26](DECISIONS.md)).

## Model Comparison (Elliptic Test Steps `40..49`)

| Model | Setting | PR-AUC (AP) | F1 | Manifest |
|---|---|---:|---:|---|
| **XGBoost (Engineered)** | Chronological split, native NaN | `0.6744` | `0.7078` | `experiments/phase2_baselines/manifest.json` |
| **XGBoost (Native 165)** | Chronological split, native NaN | `0.6710` | `0.7069` | `experiments/phase2_baselines/manifest.json` |
| **Random Forest (Engineered)** | 5 seeds `[42..46]` | `0.6644 ± 0.0010` | `0.7177 ± 0.0064` | `experiments/phase2_baselines/manifest.json` |
| **Hybrid Full (Gated)** | 5 seeds `[42..46]` | `0.5248 ± 0.0533` | `0.5191 ± 0.0439` | `experiments/phase3_graph_temporal/manifest.json` |
| **GraphSAGE (2-layer)** | 5 seeds `[42..46]` | `0.4235 ± 0.0365` | `0.4441 ± 0.0289` | `experiments/phase3_graph_temporal/manifest.json` |
| **Logistic Regression** | Native 165 features | `0.2086` | `0.3604` | `experiments/phase2_baselines/manifest.json` |

## Step-43 Distribution Shift (`E5`, `E8`)

- **Pre-shift (`40..42`):** XGBoost AP `0.8870`.
- **Post-shift (`43..49`):** XGBoost AP collapses to `0.0387`.
- **Drift Detection (`H3`):** Unsupervised feature-mean drift did not fire before step 43; score PSI first alerted at step `43`.

## Calibration, Fusion, and Robustness (`E7`, `E9`, `E15`)

- **Calibration (`E7`):** Platt scaling reduces XGBoost ECE from `0.0479` (raw) to `0.0242`.
- **State-Aware Fusion (`E9`):** `F1 = 0.7193`, `ECE = 0.0174`.
- **Missing Features (`E15`):** At `50%` missing features, XGBoost AP drops from `0.6710` to `0.2237`.

## Negative and Zero-Performing Results

- **H1 Negative:** Static GNNs (`0.4235` AP) underperform tuned tabular models (`0.6744` AP).
- **H2 Negative:** `hybrid_full` beats `hybrid_static_no_temporal` outside 1-std on `0/4` rolling-origin windows.
- **H3 Negative:** Feature drift failed to provide early warning prior to step 43.
- **Heuristics (`E11`):** Standalone degree/fan-out rules scored `0.0000` precision and `0.0000` recall on Elliptic++ test `40..49`.
- **Engine W (BitcoinHeist):** Leakage-free temporal evaluation (`2016–2017`) yielded PR-AUC `0.0318` vs `0.0256` base rate (>96% false alarms).
