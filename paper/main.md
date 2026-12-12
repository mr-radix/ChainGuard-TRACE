# Reliable by Design? A Leakage-Aware Temporal Evaluation, Calibration and Abstention Protocol for Bitcoin Transaction Risk Models

**Version:** `v0.1.1-trace` | **Commit:** `4b09f87` | **Date:** 2026-12-12  
**Authors:** *[Placeholder: Author names, affiliations, ORCID, AI-assistance disclosure to be completed before submission]*

## Abstract
Automated Bitcoin transaction-graph risk models frequently report optimistic cross-validation metrics without testing temporal generalization, probability calibration, selective abstention, or claim grounding. We introduce ChainGuard-TRACE, a pre-registered evaluation, calibration, and abstention protocol evaluated across Elliptic, Elliptic++ (private research use), and BitcoinHeist. Under chronological splits (train 1--34, validation 35--39, test 40--49) with documented feature-level leakage caveats (block 575,059 address aggregates and train/test address overlap), tuned tabular XGBoost (AP 0.6744 engineered, 0.6719 native) outperforms static GraphSAGE (AP 0.4235 +/- 0.0365, H1 refuted) and temporal hybrid gating (AP 0.5248 +/- 0.0533, H2 not supported on 0/4 rolling windows). Pre-shift XGBoost AP (0.8870) collapses to 0.0387 after step 43 without early feature-mean drift alerts (H3 negative), and standalone degree heuristics measure 0.0000 precision and 0.0000 recall. Validation-fitted Platt scaling reduces ECE from 0.0479 to 0.0242 (Isotonic 0.0183), abstention lowers selective risk at 0.50 coverage (0.0073 vs 0.0281), and deterministic verification reduces unsupported LLM claims from 1.0000 (S1) and 0.9056 (S2) to 0.0000 (S3).

*Evidence: `B2_manifests.txt`, `docs/CLAIMS.md`, commit `4b09f87`*

## Negative Results Summary Box
- **H1 Negative:** Tuned tabular XGBoost (`0.6744`) outperforms static GraphSAGE (`0.4235 ± 0.0365`).
- **H2 Not Supported:** Hybrid temporal gating beats static-no-temporal outside 1-std on `0/4` rolling windows.
- **H3 Negative:** Unsupervised feature-mean drift `first_alert_step = None` before step-43 collapse (`0.8870 -> 0.0387`).
- **E11 Heuristics:** `fanout_ge_10` measured `0.0000` precision and `0.0000` recall on Elliptic++ test `40..49`.
- **Engine W:** BitcoinHeist PR-AUC `0.0318` vs `0.0256` base rate (>96% false alarms); retired.

## Key Numbers (Manifest-Verified)
- XGBoost (engineered): AP `0.6744` | Native: AP `0.6719`
- Random Forest (engineered): AP `0.6644` | Logistic Regression: AP `0.2086`
- Platt ECE: `0.0242` (vs raw `0.0479`, Isotonic `0.0183`)
- State-Aware Fusion: F1 `0.7193`, ECE `0.0174`
- E14 Grounded Reporting: S1 `1.0000` / S2 `0.9056` -> S3 `0.0000`
- E15 Robustness: Clean `0.6710` -> 50% missing `0.2237`

*Evidence: `experiments/phase2_baselines`..`phase7_robustness`, `docs/CLAIMS.md`, commit `4b09f87`*
