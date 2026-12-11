# Phase 5 Evaluation Report: Explanations, Heuristics & Actors (E10, E11, E13)

**Git commit:** `a8eb296a32e711fa03869b0db79d83fffc858952`

## 1. E10: Explanation Fidelity & Stability (Elliptic XGBoost & Random Forest, n=100)

| Model | n | Mean Deletion Gap vs Random-10 | Mean Deletion Gap vs Global-10 | Mean Insertion Recovery@10 | Mean Spearman Stability (σ=0.05) |
|---|---|---|---|---|---|
| `xgboost` | 100 | `0.8030` | `0.0988` | `0.4839` | `0.4601` |
| `random_forest` | 100 | `0.5130` | `-0.0184` | `0.1168` | `0.3285` |

- **Synthetic planted-motif recovery:** `1.0000`
- **H5 (Local evidence > global/random on deletion fidelity):** **Supported (XGBoost) / Mixed (Random Forest)**

## 2. E11: Heuristic Detector Validation (Elliptic++ Test `40..49`)

| Detector | Precision | Recall | F1 | AP | Status |
|---|---|---|---|---|---|
| `fanout_ge_10` | 0.0000 | 0.0000 | 0.0000 | 0.0569 | `validated_low_precision` |
| `out_degree_ge_5` | 0.0000 | 0.0000 | 0.0000 | 0.0569 | `validated_low_precision` |

## 3. E13: Elliptic++ Address-Level Task (Address-Disjoint Temporal Split)

- **Split sizes:** Train `245,667`, Val `30,756`, Test `82,998` (excluded overlapping rows: `{'val': 8222, 'test': 18567}`)

| Model | AP (Mean ± Std) | F1 (Mean ± Std) |
|---|---|---|
| `base_rate` | 0.0595 ± 0.0000 | 0.1122 ± 0.0000 |
| `logistic_regression` | 0.1989 ± 0.0000 | 0.3051 ± 0.0000 |
| `random_forest` | 0.2418 ± 0.0158 | 0.3458 ± 0.0082 |
| `xgboost` | 0.2693 ± 0.0000 | 0.3557 ± 0.0000 |
