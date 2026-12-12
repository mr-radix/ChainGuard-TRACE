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

*Evidence: `experiments/phase2_baselines/manifest.json`, `experiments/phase3_graph_temporal/manifest.json`, `experiments/phase5_explain_actors/manifest.json`, `B2_manifests.txt`, commit `fe53629`*
