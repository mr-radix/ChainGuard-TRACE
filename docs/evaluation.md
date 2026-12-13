# Evaluation Protocol

All experiments follow the pre-registered rules in [PROTOCOL.md](../PROTOCOL.md) and its dated amendments.

## Hypotheses (H1–H6)

- **H1 (Graph vs. Tabular):** Do static GNNs (`GraphSAGE`, `GCN`, `GAT`) beat tuned tabular baselines (`XGBoost`, `RandomForest`) on future chronological steps? **Verdict: Negative.**
- **H2 (Temporal Hybrid):** Does a temporal-gated hybrid model beat a static-only hybrid across rolling-origin windows (`w1..w4`, 5 seeds)? **Verdict: Negative** under Amendment A2 (`0/4` windows outside 1-std).
- **H3 (Shift & Drift Detection):** Does unsupervised feature-mean drift alert before step-43 distribution collapse? **Verdict: Negative** (score PSI alerted at step 43, not before).
- **H4 (Calibration & Abstention):** Does selective abstention improve precision/accuracy on retained predictions? **Verdict: Inconclusive** at `0.9874` coverage; **Supported** at `0.50` coverage.
- **H5 (Feature-Level Explanations):** Do SHAP/feature attributions align with ground-truth/ablation importance? **Evaluated in `E10`.**
- **H6 (Grounded Reporting):** Does a deterministic claim verifier reduce unsupported claims in LLM-drafted summaries? **Verdict: Supported** (`0.0000` unsupported claims across 2 local LLM families, `n=30`).

## Splits and Leakage Rules

- **Fixed Chronological Split:** Train steps `1..34`, Validation steps `35..39`, Test steps `40..49`.
- **Pre/Post Shift Split:** Pre-shift (`40..42`) vs. post-shift (`43..49`).
- **Rolling-Origin Windows (`w1..w4`):** Expanding temporal windows ending before test steps.
- **Strict Fit Scope:** Imputers, scalers (`preserve_nan=True`), thresholds, and Platt calibrators are fitted on training/validation data only. Altering test-period rows never changes training transforms.

## Metrics and Statistics

- **Primary Metrics:** Average Precision (`PR-AUC`), `F1`, `ROC-AUC` (where defined), and Expected Calibration Error (`ECE`).
- **Uncertainty:** 5 random seeds (`[42..46]`) for stochastic models; time-block bootstrap confidence intervals on risk-coverage curves.
- **Threshold Policy:** Operating thresholds are selected on validation steps (`35..39`) and frozen before touching test steps (`40..49`).

## Dated Amendments

All protocol changes (A1–A5) are appended with dates and rationale in [PROTOCOL.md](../PROTOCOL.md) prior to the experiment runs they govern.
