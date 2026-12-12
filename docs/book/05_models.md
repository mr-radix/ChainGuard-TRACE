# Chapter 5: Models and Empirical Results

## 5.1 Model Ladder Comparison (Elliptic Test `40..49`, Base Rate `0.0569`)

| Model Family | Feature Set | AP (5 Seeds) | F1 (5 Seeds) | Hypothesis / Verdict |
|---|---|---|---|---|
| **XGBoost (Tuned)** | Engineered (`E2`) | **`0.6744`** | `0.7078` | Primary tabular benchmark |
| **XGBoost (Tuned)** | Native (`E2`) | `0.6719` | `0.7165` | Minimal gap vs engineered |
| **Random Forest** | Engineered (`E2`) | `0.6644 ± 0.0010` | `0.7177` | Competitive tabular baseline |
| **Hybrid Gated (Graph+Temp)** | Engineered + Graph (`E6`) | `0.5248 ± 0.0533` | `0.5191` | **H2 Not Supported** (`0/4` windows) |
| **GraphSAGE (2-Layer Both)** | Native + Graph (`E3`) | `0.4235 ± 0.0365` | `0.4441` | **H1 Negative** (< XGBoost) |
| **Logistic Regression** | Native (`E2`) | `0.2086` | `0.3604` | Linear baseline |
| **Elliptic++ Actor XGB** | 55 Actor Feats (`E13`) | `0.2693` | `0.3557` | Private research only (`D-27`) |

## 5.2 Pre-Shift vs. Post-Shift Collapse (`E5`)
- **Pre-shift (`40..42`):** XGBoost AP **`0.8870`** (strong ranking while illicit-pattern distribution matches training).
- **Post-shift (`43..49`):** XGBoost AP **`0.0387`** (abrupt collapse after step 43 dark-market shutdown).

## 5.3 Negative Results Analysis (`H1` & `H2`)
1. **H1 Refuted:** Static 2-layer GraphSAGE (`0.4235`) trails tuned tabular XGBoost (`0.6744`) by `0.2509` AP because Elliptic's 165 native features already encode 1-hop neighborhood aggregates.
2. **H2 Not Supported:** Across rolling windows `w1..w4`, `hybrid_full` (`0.7282 / 0.8887 / 0.5994 / 0.4663`) outperforms static GraphSAGE (`0.6939 / 0.8283 / 0.5769 / 0.4057`), but fails to beat its own `hybrid_static_no_temporal` ablation outside 1 standard deviation on **`0/4`** windows.

*Evidence: `experiments/phase2_baselines/manifest.json`, `experiments/phase3_graph_temporal/manifest.json`, `experiments/phase5_explain_actors/manifest.json`, commit `c0c80de`*
