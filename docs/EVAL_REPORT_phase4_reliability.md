# Phase 4 Evaluation Report: Reliability Layer (E7, E8, E9)

**Git commit:** `9b68ebaf5ba594b59bbdb14b02769b87c3ef96e7`

## 1. E7: Calibration Comparison (XGBoost on Elliptic Test `40..49`)

| Method | Pooled ECE | Pooled Brier | Pre-Shift (`40..42`) ECE | Post-Shift (`43..49`) ECE |
|---|---|---|---|---|
| `uncalibrated` | 0.0479 | 0.0414 | 0.0349 | 0.0567 |
| `platt` | 0.0242 | 0.0265 | 0.0185 | 0.0294 |
| `temperature` | 0.0464 | 0.0414 | 0.0339 | 0.0548 |
| `isotonic` | 0.0183 | 0.0257 | 0.0151 | 0.0223 |

## 2. E8: Drift Detection & Selective Prediction

- **Drift Threshold (val max × 1.25):** `0.9936` (Val false alarms: `0`)
- **First Test Drift Alert Step:** `None`
- **Confidence-Only Abstention:** coverage `0.9874`, selective risk `0.0251` vs always-predict risk `0.0281`
- **Full Policy (with Drift Alert) Abstention:** coverage `0.9874`, selective risk `0.0251` vs always-predict risk `0.0281`

| Step | Drift Score | Alert | Platt AP | Platt F1 |
|---|---|---|---|---|
| 40 | 0.8852 | `False` | 0.7778 | 0.7474 |
| 41 | 0.5968 | `False` | 0.9672 | 0.9689 |
| 42 | 0.6355 | `False` | 0.8948 | 0.8756 |
| 43 | 0.6589 | `False` | 0.0363 | 0.0000 |
| 44 | 0.5455 | `False` | 0.0360 | 0.0476 |
| 45 | 0.6536 | `False` | 0.0142 | 0.0000 |
| 46 | 0.8238 | `False` | 0.0721 | 0.1538 |
| 47 | 0.6879 | `False` | 0.0491 | 0.0000 |
| 48 | 0.6418 | `False` | 0.1993 | 0.0000 |
| 49 | 0.6414 | `False` | 0.2411 | 0.0333 |

## 3. E9: State-Aware Fusion vs Single Calibrated Models

| Model | AP | F1 | Brier | ECE |
|---|---|---|---|---|
| `xgboost` (Platt) | 0.6710 | 0.7038 | 0.0265 | 0.0242 |
| `random_forest` (Platt) | 0.6645 | 0.7151 | 0.0259 | 0.0221 |
| `graphsage` (Platt) | 0.2323 | 0.2685 | 0.0619 | 0.0618 |
| `state_aware_fusion` | 0.6619 | 0.7205 | 0.0248 | 0.0171 |

- **Component Conflict Rate (`disagreement > 0.4`):** `0.0883`

## 4. Pre-Registered Hypothesis Decisions (PROTOCOL.md)

- **H3 (Drift precedes collapse):** **Negative / Lagged (first alert at step None)**
- **H4 (Abstention lowers selective risk):** **Inconclusive (overlapping 95% CIs at operating coverage 0.9874: [0.015431533916352786, 0.03911316464803856] vs [0.018192603275495094, 0.042223511677824815])**
