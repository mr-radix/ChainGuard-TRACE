# Reliable by Design? A Leakage-Aware Temporal Evaluation, Calibration and Abstention Protocol for Bitcoin Transaction Risk Models

**Version:** `v0.1.1-trace` | **Commit:** `9f1be83` | **Date:** 2026-12-13  
**Authors:** Mr Radix *([VERIFY: affiliation, ORCID, and AI-assistance disclosure before submission])*

## Abstract
Automated Bitcoin transaction-graph risk models frequently report optimistic cross-validation metrics without testing temporal generalization, probability calibration, selective abstention, or claim grounding. We introduce ChainGuard-TRACE, a pre-registered evaluation, calibration, and abstention protocol evaluated across Elliptic, Elliptic++ (private research use), and BitcoinHeist. Under chronological splits (train 1--34, validation 35--39, test 40--49) with documented feature-level leakage caveats (block 575,059 address aggregates and train/test address overlap), tuned tabular XGBoost (AP 0.6744 engineered, 0.6719 native) outperforms static GraphSAGE (AP 0.4235 +/- 0.0365, H1 refuted) and temporal hybrid gating (AP 0.5248 +/- 0.0533, H2 not supported on 0/4 rolling windows). Pre-shift XGBoost AP (0.8870) collapses to 0.0387 after step 43 without early feature-mean drift alerts (H3 negative), and standalone degree heuristics measure 0.0000 precision and 0.0000 recall. Validation-fitted Platt scaling reduces ECE from 0.0479 to 0.0242 (Isotonic 0.0183), abstention lowers selective risk at 0.50 coverage (0.0073 vs 0.0281), and deterministic verification reduces unsupported LLM claims from 1.0000 (S1) and 0.9056 (S2) to 0.0000 (S3).

*Evidence: `B2_manifests.txt`, `docs/CLAIMS.md`, commit `9f1be83`*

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

## 6. Discussion
Under chronological evaluation on Elliptic, tuned tabular XGBoost (`0.6744` AP) outperformed static GraphSAGE (`0.4235 ± 0.0365`) and temporal hybrid gating (`0.5248 ± 0.0533`), and all models collapsed after time step 43 (`0.8870` to `0.0387`). One reason is that Elliptic's 165 features already embed local neighborhood and block-575,059 address-level aggregates, leaving 1-hop message passing with `77.15%` unlabeled nodes little extra structural signal. We cannot rule out that multi-hop raw UTXO graphs would alter that ranking, nor that the step-43 drop reflects an unmeasured label-shift event rather than covariate drift. Confidence in real-world generalization remains limited by the 2016–2017 pre-SegWit span, feature-level leakage (`D-26`), and zero-performing standalone heuristics (`E11`). Future work requires point-in-time raw chain data without future aggregates before any live-scoring model can be evaluated.

*Evidence: `experiments/phase2_baselines`..`phase7_robustness`, `docs/CLAIMS.md`, commit `9f1be83`*

---

## Appendices (Primary-Source Verification Dossier)

### Appendix A: Claims-to-Primary-Sources Map
- **E2 Tabular (`experiments/phase2_baselines/manifest.json`):** XGBoost engineered AP `0.6744` (F1 `0.7078`), XGBoost native AP `0.6719` (F1 `0.7165`), RF engineered AP `0.6644` (F1 `0.7177`), LogReg native AP `0.2086` (F1 `0.3604`), test base rate `0.0569` (`n=11,184`, `636` illicit).
- **E3 / E6 Graph & Hybrid (`experiments/phase3_graph_temporal/manifest.json`):** GraphSAGE AP `0.4235 ± 0.0365` (H1 refuted); Hybrid Gated AP `0.5248 ± 0.0533`, beating `hybrid_static_no_temporal` outside 1-std on `0/4` rolling windows (`H2` not supported).
- **E5 / E7 / E8 / E9 (`phase2`, `phase4_reliability`):** Pre-shift (`40..42`) `0.8870` -> post-shift (`43..49`) `0.0387`; ECE raw `0.0479` -> Platt `0.0242` -> Isotonic `0.0183`; feature drift `first_alert_step=None` vs Score PSI step `43` (`H3` negative); selective risk at `0.50` cov `0.0073 [0.0024, 0.0154]` vs always-predict `0.0281 [0.0182, 0.0422]`; Fusion F1 `0.7193`, ECE `0.0174`.
- **E10 / E11 / E13 / E14 / E15 / Engine W:** Deletion gap `+0.8030` vs random / `+0.0988` vs global (`n=100`); `fanout_ge_10` Prec `0.0000` / Rec `0.0000`; E13 Actor XGBoost (private) AP `0.2693` (base rate `0.0595`); E14 (`gemma3:4b`, `qwen3.5:4b`, `n=30`) S1 `1.0000` / S2 `0.9056` -> S3 `0.0000`; E15 clean `0.6710` -> 50% `0.2237`; Engine W PR-AUC `0.0318` vs `0.0256` base rate.

### Appendix B: Split Definitions, Seeds, and Hyperparameters
- **Splits (`configs/splits/elliptic_splits.json`):** Fixed chronological (`1..34` / `35..39` / `40..49`), pre/post shift (`40..42` / `43..49`), rolling windows `w1..w4`, E13 address-disjoint (`train=245,667`, `val=30,756`, `test=82,998`; overlapping excluded: `val=8,222`, `test=18,567`). Unknown (`-1`) excluded.
- **Seeds & Bootstrap:** `seeds=[42..46]`, `n_bootstraps=500` (E2, E3, E4, E6, E12, E13); seed `42` for deterministic runs (E7–E10, E14, E15).
- **Hyperparameters:** `baselines.py` XGBoost (`n_estimators=150`, `max_depth=6`, `learning_rate=0.08`, `early_stopping_rounds=20`, `eval_metric="aucpr"` + `PlattCalibrator`); Phase 4/7 scripts (`n_estimators=100`, `eval_metric="logloss"`). GNNs (`hidden_dim=64`, `dropout=0.2`, `lr=0.005`, `40` epochs fixed / `30` rolling). Reliability (`[0.25, 0.65]` band, `max_missing_fraction=0.20`, `psi_threshold=0.25`). E14 LLMs (`gemma3:4b`, `qwen3.5:4b`, `temperature=0.0`).

### Appendix C: Primary Citations & Author Notes
- **Verified in Repo Docs:** `weber2019anti` (`arXiv:1908.02591`), `safar2026opacity` (DFRWS USA 2026).
- **Tracked for External Cross-Check (`docs/paper/LITERATURE_TO_VERIFY.md`):** `elmougy2023demystifying`, `bellei2024elliptic2` (expand `and others` co-authors), `akcora2020bitcoinheist`, `hamilton2017inductive`, `chen2016xgboost`.
- **Full Verification Dossier:** `docs/paper/PAPER_PRIMARY_SOURCES_RESEARCH.md`.
