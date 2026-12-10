# ChainGuard-TRACE Research Protocol

**Version:** 1.0 (2026-12-10)
**Status:** Active — frozen before Phase 2+ model comparisons

---

## 1. Research Questions

| ID | Question |
|---|---|
| **RQ1** | Does graph information improve illicit-transaction detection over strong tabular models under temporal evaluation? |
| **RQ2** | Does temporal modeling improve performance on later periods compared with static models? |
| **RQ3** | How badly and when does performance degrade under distribution shift (including the step-43-style collapse), and can degradation be detected before labels arrive? |
| **RQ4** | Does calibration plus abstention reduce error among cases the system chooses to predict? |
| **RQ5** | Do explanations faithfully reflect model behavior and remain stable? |
| **RQ6** | Do evidence-grounded reports contain fewer unsupported claims than unconstrained summaries? |
| **RQ7** | Do findings on Elliptic transfer to Elliptic++ (transaction level) and to the address-level task? |

---

## 2. Pre-Committed Hypotheses & Decision Rules

| ID | Hypothesis | Supported If | Refuted / Negative Result If |
|---|---|---|---|
| **H1** | Graph models beat the best tabular model | Mean AP over test steps (excluding post-shift window) is higher by > time-block bootstrap CI across >=5 seeds | Tuned tabular model matches or exceeds within CI |
| **H2** | Temporal models beat static graph models on later periods | Gain holds on at least two rolling-origin windows | No consistent gain |
| **H3** | A drift signal precedes metric collapse | Drift metric crosses threshold at or before the step where rolling F1 falls below a fixed fraction of early value in most rolling-origin runs | Drift signal lags or fires without collapse |
| **H4** | Abstention lowers selective risk | At matched coverage levels, selective risk is below always-predict error with non-overlapping CIs | Risk curve is flat |
| **H5** | Evidence-linked explanations beat global importance on fidelity | Deletion tests change model output more for top-ranked evidence than random/global-ranked evidence | No difference |
| **H6** | Grounded generation cuts unsupported claims | Unsupported-claim rate is lower with retrieval + deterministic verifier than unconstrained | No difference or higher |

**Negative-result rule:** Negative results are published with equal prominence. A tuned Random Forest or XGBoost that matches/beats GNNs is a finding, not a failure.

---

## 3. Splits & Leakage Rules

All splits are defined in `configs/splits/elliptic_splits.json`.
1. **Fixed chronological:** Train steps `1..34`, Validation steps `35..39`, Test steps `40..49`.
2. **Pre/post shift:** Pre-shift `40..42`, Post-shift `43..49`.
3. **Rolling origin:** Sliding train/val/test windows defined in `configs/splits/elliptic_splits.json`.
4. **Leakage invariants (enforced in CI by `tests/leakage/`):**
   - Scalers, imputers, and encoders fit strictly on training steps.
   - Early stopping, hyperparameter selection, calibrators, and operating thresholds fit strictly on validation steps.
   - Unknown labels (`-1`) remain in the graph where required for message passing but are **excluded** from all metric computations.
   - No future step influences features, normalization, or thresholds for an earlier step.

---

## 4. Metrics & Statistical Protocol

- **Primary ranking metric:** Average Precision (AP / PR-AUC) on the illicit class.
- **Secondary ranking:** ROC-AUC.
- **Thresholded:** Precision, Recall, F1 (illicit), Macro-F1, MCC, Balanced Accuracy (thresholds selected on validation only).
- **Workload:** False Positive Rate (FPR), Precision@k, Alerts per 1,000 transactions.
- **Calibration:** Expected Calibration Error (ECE), Brier Score.
- **Selective prediction:** Coverage, Selective Risk, Risk-Coverage AUC.
- **Statistics:** Minimum 5 seeds per stochastic model (`[42, 43, 44, 45, 46]`); 95% confidence intervals via **time-block bootstrap** resampling whole time steps.
