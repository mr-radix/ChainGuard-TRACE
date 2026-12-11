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

---

## 5. Protocol Amendments (2026-12-10, Post-Audit)

Written and frozen prior to Stage 4 experiment reruns. Original results remain archived under `experiments/archive/`.

| ID | Topic | Amendment |
|---|---|---|
| **A1** | Reproduction Tolerance | Deterministic models: exact to `1e-4`. Stochastic models: within `±1 std` of the 5-seed mean. Inference latency: within `3×` across hardware (informational). |
| **A2** | H2 Evaluation | `HybridGatedModel` and static GNNs must be evaluated on the same rolling-origin windows (`w1..w4`) with 5 seeds and time-block bootstrap. H2 is supported only if temporal gain holds on ≥2 windows **and** `hybrid_full` beats `hybrid_static_no_temporal` outside the interval. |
| **A3** | H4 Evaluation | Compute the full risk-coverage curve over a declared coverage grid (`[0.50, 0.60, 0.70, 0.80, 0.90, 0.95, 0.98]`) with time-block bootstrap 95% CIs. Supported only if selective risk is below always-predict risk with non-overlapping CIs at the declared operating coverage. |
| **A4** | E10 Sample Size | Evaluate at least `100` flagged cases **per model class** (tabular and graph), plus a small blinded human-usefulness mini-study with a pre-defined rubric. |
| **A5** | E14 Design | Evaluate at least `30` cases across at least two LLM families (local models acceptable) with archived prompts, settings `S1`/`S2`/`S3`, real dataset `txId` pointers, and a human audit sample. |
| **A6** | Manifest Requirements | Every reported result must come from a clean-`HEAD` run (`dirty=false`) recording `git_commit`, `dirty`, `config_hash`, `dataset_hashes`, `split_id`, `seeds`, and `environment`. |
| **A7** | Verifier Acceptance | `verify_report` must reject `100%` of the adversarial probe suite (10 audit probes + extended regression probes) before E14 is run. |
| **A8** | Drift (`H3` / `H3b`) | `H3` remains **Not Supported** as originally registered. Any improved drift detector is registered as a new hypothesis **H3b**, developed on train/validation and rolling windows excluding `40..49`, and confirmed once on Elliptic++ held-out steps. |

---

## 6. Known Limitations & Track L Status (2026-12-11, Decisions D-25 & D-26)

1. **Elliptic Feature-Level Leakage & Era Caveats (`D-26`):** As reported in *"The Enemy of Reproducibility is Opacity"* (DFRWS USA 2026), Elliptic local features include address-level aggregates computed at one future reference time (block `575,059`), and train/test splits share addresses. Therefore, **no Elliptic result may be called "leakage-free"**; describe all Elliptic evaluations as **"chronological split with feature-level leakage caveats"**. Elliptic data spans `2016-01` to `2017-10` (mostly pre-SegWit).
2. **Track L (Live Model, `D-25`):** Deferred (**Path B**). The web app runs with the Live Model disabled (`"Experimental live model: not enabled: no validated model for current chain data"`). Track L remains a separate research track and may be revisited only with recent labeled/PU data, bulk chain access, and pre-registered gates confirmed in a dated `PROTOCOL.md` amendment.
