# Phase 5 Evaluation Report: Explanations, Heuristics & Actors (E10, E11, E13)

**Git commit:** `9b68ebaf5ba594b59bbdb14b02769b87c3ef96e7`

## 1. E10: Explanation Fidelity & Stability (Elliptic XGBoost, n=50)

- **Mean deletion gap vs random-10:** `0.8030`
- **Mean deletion gap vs global-10:** `0.0988`
- **Mean insertion recovery@10:** `0.4839`
- **Mean Spearman stability (σ=0.05):** `0.4601`
- **Synthetic planted-motif recovery:** `1.0000`
- **H5 (Local evidence > global/random on deletion fidelity):** **Supported**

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
| `logistic_regression` | 0.1936 ± 0.0000 | 0.2918 ± 0.0000 |
| `random_forest` | 0.2418 ± 0.0158 | 0.3459 ± 0.0081 |
| `xgboost` | 0.3358 ± 0.0000 | 0.4016 ± 0.0000 |
