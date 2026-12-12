# Chapter 6: Reliability Layer (Calibration, Abstention, Drift, Fusion)

- **Step-43 Shift Collapse (E5):** XGBoost AP collapses from `0.8870` (`40..42`) to `0.0387` (`43..49`).
- **Drift Lead Time (H3 Negative):** Unsupervised feature-mean drift `first_alert_step = None` (did not fire before step 43).
- **Calibration (E7):** Platt scaling reduces pooled ECE from `0.0479` to `0.0242` (Isotonic: `0.0183`).
- **Abstention (H4):** At `0.50` coverage, selective risk `0.0073` `[0.0024, 0.0154]` is strictly below always-predict `0.0281` `[0.0182, 0.0422]`; at operating coverage `0.9874`, 95% CIs overlap (`[0.0154, 0.0391]`).
- **State-Aware Fusion (E9):** F1 `0.7193`, ECE `0.0174`.

*Evidence: `experiments/phase4_reliability/manifest.json`, `B4_evidence_50.txt`, commit `7bcb945`*
