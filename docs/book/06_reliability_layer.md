# Chapter 6: Reliability Layer (Calibration, Abstention, Drift, Fusion)

## 6.1 Probability Calibration (`E7`)

| Method | Pooled ECE | Pooled Brier | Fitting Split | Serving Role |
|---|---|---|---|---|
| **Uncalibrated Raw XGBoost** | `0.0479` | `0.0414` | N/A | Baseline only |
| **Platt Scaling (Served)** | **`0.0242`** | `0.0265` | Validation `35..39` | Served champion calibrator |
| **Isotonic Regression** | **`0.0183`** | `0.0257` | Validation `35..39` | Comparison calibrator |

## 6.2 Selective Abstention & Risk-Coverage (`H4` / `E8`)
The policy returns `insufficient_evidence` whenever a prediction falls inside the uncertainty band (`0.25 < p < 0.65`), shows high OOD feature distance, lacks required features, or lands in an unreliable or shifted period:

| Operating Regime | Coverage | Selective Risk (95% Bootstrap CI) | Always-Predict Risk (95% CI) | Protocol Verdict |
|---|---|---|---|---|
| **Conservative (`0.50` Cov)** | `0.5000` | **`0.0073 [0.0024, 0.0154]`** | `0.0281 [0.0182, 0.0422]` | **H4 Supported** (non-overlapping CIs) |
| **Operating Point (`0.9874` Cov)** | `0.9874` | `0.0251 [0.0154, 0.0391]` | `0.0281 [0.0182, 0.0422]` | **H4 Inconclusive** (overlapping CIs) |

## 6.3 Drift Detection Lead Time (`H3` Negative) & Fusion (`E9`)
- **H3 Negative:** Unsupervised feature-mean drift did **not** fire before step 43 (`first_alert_step = None`), providing **0-step lead time** before the step-43 collapse; Score PSI crossed its alert threshold at step `43` (simultaneous with collapse).
- **State-Aware Fusion (`E9`):** Replaces fixed weights with validation-fitted stacking over active components, achieving F1 **`0.7193`** and ECE **`0.0174`**, abstaining on component conflict or `unreliable_period`.

*Evidence: `experiments/phase4_reliability/manifest.json`, `B4_evidence_50.txt`, commit `c0c80de`*
