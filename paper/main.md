# Reliable by Design? A Leakage-Aware Temporal Evaluation, Calibration and Abstention Protocol for Bitcoin Transaction Risk Models

**Version:** `v0.1.1-trace` | **Commit:** `b7cc574` | **Date:** 2026-12-12  
**Authors:** *[Placeholder: Author names, affiliations, ORCID, AI-assistance disclosure to be completed before submission]*

## Abstract
Automated Bitcoin transaction-graph risk models frequently report optimistic cross-validation metrics without testing temporal generalization, probability calibration, selective abstention, or claim grounding. We introduce ChainGuard-TRACE, a pre-registered evaluation, calibration, and abstention protocol evaluated across Elliptic, Elliptic++ (private research use), and BitcoinHeist. Under chronological splits (train 1--34, validation 35--39, test 40--49) with documented feature-level leakage caveats (block 575,059 address aggregates and train/test address overlap), tuned tabular XGBoost (AP 0.6744 engineered, 0.6719 native) outperforms static GraphSAGE (AP 0.4235 +/- 0.0365, H1 refuted) and temporal hybrid gating (AP 0.5248 +/- 0.0533, H2 not supported on 0/4 rolling windows). Pre-shift XGBoost AP (0.8870) collapses to 0.0387 after step 43 without early feature-mean drift alerts (H3 negative), and standalone degree heuristics measure 0.0000 precision and 0.0000 recall. Validation-fitted Platt scaling reduces ECE from 0.0479 to 0.0242 (Isotonic 0.0183), abstention lowers selective risk at 0.50 coverage (0.0073 vs 0.0281), and deterministic verification reduces unsupported LLM claims from 1.0000 (S1) and 0.9056 (S2) to 0.0000 (S3).

*Evidence: `B2_manifests.txt`, `docs/CLAIMS.md`, commit `b7cc574`*

## Negative Results Summary Box
- **H1 Negative:** Tuned tabular XGBoost (`0.6744`) outperforms static GraphSAGE (`0.4235 ± 0.0365`).
- **H2 Not Supported:** Hybrid temporal gating beats static-no-temporal outside 1-std on `0/4` rolling windows.
- **H3 Negative:** Unsupervised feature-mean drift `first_alert_step = None` before step-43 collapse (`0.8870 -> 0.0387`).
- **E11 Heuristics:** `fanout_ge_10` measured `0.0000` precision and `0.0000` recall on Elliptic++ test `40..49`.
- **Engine W:** BitcoinHeist PR-AUC `0.0318` vs `0.0256` base rate (>96% false alarms); retired.

## 1. Introduction & Threat Model
Automated Bitcoin transaction-graph risk models frequently report optimistic cross-validation metrics without testing temporal generalization, probability calibration, selective abstention, or claim grounding. ChainGuard-TRACE evaluates Bitcoin-only transaction-graph models strictly as **investigative leads for human review**, never findings of fact, identity attribution, or proof of crime.

## 2. Data & Leakage Audit (D-26 / D-27)
- **Elliptic (CC BY-NC-ND 4.0):** 203,769 nodes across 49 two-week steps (2016-01 to 2017-10, mostly pre-SegWit). Per DFRWS USA 2026 (`D-26`), local features include address-level aggregates computed at block 575,059 and train/test share addresses; every Elliptic evaluation is reported as a chronological split with feature-level leakage caveats.
- **Elliptic++ (Private Research Only, D-27):** Not served publicly (no upstream licence found).
- **BitcoinHeist (CC BY 4.0):** Engine W decayed to near base rate (`0.0318` PR-AUC vs `0.0256` base rate) and was retired.

## 3. Evaluation Protocol & Hypotheses (H1–H6)
Chronological split (`train 1..34`, `val 35..39`, `test 40..49`), 5 seeds (`42..46`), validation-only scaling/calibration/thresholding, and time-block bootstrap 95% intervals.
- **H1 (Refuted):** Static GraphSAGE (`0.4235 ± 0.0365`) < Tuned XGBoost (`0.6744`).
- **H2 (Not Supported):** Hybrid temporal gating (`0.5248 ± 0.0533`) beats static-no-temporal on `0/4` rolling windows.
- **H3 (Negative):** Feature-mean drift `first_alert_step = None` (0-step lead time); Score PSI fires at step 43.
- **H4 (Supported at Cov 0.50):** Selective risk `0.0073 [0.0024, 0.0154]` vs always-predict `0.0281 [0.0182, 0.0422]`; inconclusive at `0.9874`.
- **H5 (Partial):** Deletion gap vs random `0.8030` / vs global `0.0988` (`n=100`).
- **H6 (Supported in E14; Reports UI Hidden Pending Adversarial Expansion):** Deterministic verifier reduces unsupported claims on `n=30` real Elliptic `txId`s across `2` local LLM families (`gemma3:4b`, `qwen3.5:4b`) from `1.0000` (S1) and `0.9056` (S2) to `0.0000` (S3).

## 4. Visual Results (Generated from Clean-HEAD Manifests)
![Model Ladder Comparison](/paper-figures/fig1_model_ladder.png)
![Per-Step XGBoost Shift](/paper-figures/fig2_step43_shift.png)
![Drift vs Score PSI](/paper-figures/fig3_drift_psi.png)
![Calibration and Abstention](/paper-figures/fig4_calibration_abstention.png)
![Missingness and Reporting](/paper-figures/fig5_missingness_e15.png)

## 5. Key Numbers (Manifest-Verified)
- XGBoost (engineered): AP `0.6744` | Native: AP `0.6719`
- Random Forest (engineered): AP `0.6644` | Logistic Regression: AP `0.2086`
- Platt ECE: `0.0242` (vs raw `0.0479`, Isotonic `0.0183`)
- State-Aware Fusion: F1 `0.7193`, ECE `0.0174`
- E14 Grounded Reporting: S1 `1.0000` / S2 `0.9056` -> S3 `0.0000`
- E15 Robustness: Clean `0.6710` -> 50% missing `0.2237`

*Evidence: `experiments/phase2_baselines`..`phase7_robustness`, `docs/CLAIMS.md`, commit `b7cc574`*
