# Phase 2 Evaluation Report: Elliptic Baselines (E2, E4, E5)

**Git commit:** `f1d70fad5b9acfda20c7c2f06b398607100601d1` (dirty: `False`)
**Seeds:** `[42, 43, 44, 45, 46]` | **Fixed split:** Train `1..34`, Val `35..39`, Test `40..49`

## 1. E2: Fixed Chronological Split (Rungs 0–3 + GraphSAGE)

| Rung | Model | AP (Mean ± Std) | F1 (Mean ± Std) |
|---|---|---|---|
| 0 | `base_rate` | 0.0569 ± 0.0000 | 0.1076 ± 0.0000 |
| 1 | `heuristics_only` | 0.0460 | 0.1076 |
| 2 | `logistic_regression` (native) | 0.2086 ± 0.0000 | 0.3604 ± 0.0000 |
| 2 | `random_forest` (native) | 0.6622 ± 0.0034 | 0.7136 ± 0.0051 |
| 2 | `xgboost` (native) | 0.6719 ± 0.0000 | 0.7165 ± 0.0000 |
| 3 | `logistic_regression` (engineered) | 0.2092 ± 0.0000 | 0.3723 ± 0.0000 |
| 3 | `random_forest` (engineered) | 0.6644 ± 0.0010 | 0.7177 ± 0.0064 |
| 3 | `xgboost` (engineered) | 0.6744 ± 0.0000 | 0.7078 ± 0.0000 |
| 4 | `graphsage` (64d, 30ep) | 0.3036 ± 0.0739 | 0.3254 ± 0.0698 |

## 2. E4: Rolling-Origin Evaluation (`w1`–`w4`)

| Window | `random_forest` AP | `xgboost` AP | `logistic_regression` AP |
|---|---|---|---|
| `w1` | 0.7477 ± 0.0143 | 0.7715 ± 0.0000 | 0.5432 ± 0.0000 |
| `w2` | 0.9886 ± 0.0008 | 0.9745 ± 0.0000 | 0.5150 ± 0.0000 |
| `w3` | 0.9520 ± 0.0019 | 0.9518 ± 0.0000 | 0.3684 ± 0.0000 |
| `w4` | 0.6622 ± 0.0034 | 0.6719 ± 0.0000 | 0.2086 ± 0.0000 |

## 3. E5: Pre-Shift (`40..42`) vs Post-Shift (`43..49`)

| Model | Pre-Shift AP | Pre-Shift F1 | Post-Shift AP | Post-Shift F1 |
|---|---|---|---|---|
| `random_forest` | 0.8789 | 0.8746 | 0.0488 | 0.0326 |
| `xgboost` | 0.8870 | 0.8694 | 0.0387 | 0.0297 |
