# Reliable by Design? A Leakage-Aware Temporal Evaluation, Calibration and Abstention Protocol for Bitcoin Transaction Risk Models

**Version:** `v0.1.1-trace` | **Commit:** `8094f61` | **Date:** 2026-12-13  
**Authors:** Mr Radix *([VERIFY: affiliation, ORCID, and AI-assistance disclosure before submission])*

## Abstract
Automated Bitcoin transaction-graph risk models frequently report optimistic cross-validation metrics without testing temporal generalization, probability calibration, selective abstention, or claim grounding. We introduce ChainGuard-TRACE, a pre-registered evaluation, calibration, and abstention protocol evaluated across Elliptic, Elliptic++ (private research use), and BitcoinHeist. Under chronological splits (train 1--34, validation 35--39, test 40--49) with documented feature-level leakage caveats (block 575,059 address aggregates and train/test address overlap), tuned tabular XGBoost (AP 0.6744 engineered, 0.6719 native) outperforms static GraphSAGE (AP 0.4235 +/- 0.0365, H1 refuted) and temporal hybrid gating (AP 0.5248 +/- 0.0533, H2 not supported on 0/4 rolling windows). Pre-shift XGBoost AP (0.8870) collapses to 0.0387 after step 43 without early feature-mean drift alerts (H3 negative), and standalone degree heuristics measure 0.0000 precision and 0.0000 recall. Validation-fitted Platt scaling reduces ECE from 0.0479 to 0.0242 (Isotonic 0.0183), abstention lowers selective risk at 0.50 coverage (0.0073 vs 0.0281), and deterministic verification reduces unsupported LLM claims from 1.0000 (S1) and 0.9056 (S2) to 0.0000 (S3).

*Evidence: `B2_manifests.txt`, `docs/CLAIMS.md`, commit `8094f61`*

## Negative Results Summary Box
- **H1 Negative:** Tuned tabular XGBoost (`0.6744`) outperforms static GraphSAGE (`0.4235 ± 0.0365`).
- **H2 Not Supported:** Hybrid temporal gating beats static-no-temporal outside 1-std on `0/4` rolling windows.
- **H3 Negative:** Unsupervised feature-mean drift `first_alert_step = None` before step-43 collapse (`0.8870 -> 0.0387`).
- **E11 Heuristics:** `fanout_ge_10` measured `0.0000` precision and `0.0000` recall on Elliptic++ test `40..49`.
- **Engine W:** BitcoinHeist PR-AUC `0.0318` vs `0.0256` base rate (>96% false alarms); retired.

## 1. Introduction
Bitcoin transaction-graph classifiers are routinely evaluated with random or optimistic splits that leak future neighborhood structure into training. When deployed in an investigative setting, those metrics overstate reliability: they hide abrupt regime shifts, miscalibrated probabilities, and unsupported narrative claims generated around a score.

Prior benchmarks established two core baselines on public Bitcoin graphs. Weber et al. (`weber2019anti`) introduced the Elliptic dataset (`203,769` transactions, `49` two-week steps) and reported that Random Forest and GCN separate labeled illicit transactions from licit ones, while Akcora et al. (`akcora2020bitcoinheist`) released BitcoinHeist for ransomware family classification. GraphSAGE (`hamilton2017inductive`) and XGBoost (`chen2016xgboost`) became standard comparison families, and Elmougy and Liu (`elmougy2023demystifying`) expanded Elliptic with actor-level features in Elliptic++. Yet Safar et al. (`safar2026opacity`) showed that Elliptic's local features already embed address-level aggregates computed at a future reference block (`575,059`), and that train and test splits share addresses.

Two practical questions remain open under strict chronological evaluation. First, do static or temporal-gated Graph Neural Networks still improve over tuned tabular trees once unknown labels are excluded and scalers are restricted to training data? Second, can validation-fitted calibration, selective abstention, unsupervised drift detectors, and deterministic claim verification make investigative leads honest when performance collapses?

We answer both questions through ChainGuard-TRACE, a pre-registered evaluation, calibration, and reporting protocol across six hypotheses (H1–H6). Outputs are strictly **investigative leads for human review**, never findings of fact, identity attribution, or proof of crime.

## 2. Methods

### 2.1 Datasets, Provenance, and Leakage Audit
We evaluated three Bitcoin datasets without redistributing raw records:
- **Elliptic (CC BY-NC-ND 4.0):** `203,769` transactions, `234,355` directed edges, `165` features across `49` steps (`2016-01` to `2017-10`, mostly pre-SegWit). Unknown labels (`-1`, `157,205` nodes / `77.15%`) were excluded from training, calibration, and metric computation rather than treated as licit. Per Decision `D-26`, all Elliptic runs are reported as chronological splits with feature-level temporal leakage caveats.
- **Elliptic++ (Private Research Only, Decision D-27):** `182` transaction features and `1,268,260` actor rows (`822,942` unique addresses). Because `61,487` addresses appeared across multiple steps, Actor evaluation (`E13`) enforced an address-disjoint temporal split (`train=245,667`, `val=30,756`, `test=82,998`; excluding `8,222` overlapping validation rows and `18,567` overlapping test rows). Not served publicly because no upstream licence was found.
- **BitcoinHeist (CC BY 4.0):** `2,916,697` rows (`2,631,095` unique addresses). Engine W decayed to near base rate (`0.0318` PR-AUC vs `0.0256` base rate, >96% false alarms) and was retired.

Data audit checks (Figure 0) confirmed `0` duplicate `txId`s, `0` self-loops, `0` cross-step edges, and `0.000000e+00` max difference across the `165` shared features between Elliptic and Elliptic++.

![Data Audit and Leakage Remediation](/paper-figures/fig0_data_audit.png)

### 2.2 Splits, Fit-Scope Discipline, and Model Families
Every Elliptic experiment used a fixed chronological split (`train 1..34`, `val 35..39`, `test 40..49`; `n=11,184` labeled test transactions, `636` illicit, base rate `0.0569`), four expanding rolling-origin windows (`w1..w4`), and a pre/post shift split (`40..42` vs `43..49`). Scalers, missing-value handling (`preserve_nan=True`), Platt/Isotonic calibrators, and decision thresholds were fitted on training or validation steps only.

We compared Logistic Regression, Random Forest, and XGBoost (native 165 features and engineered summaries; `n_estimators=150`, `max_depth=6`, `learning_rate=0.08`, `eval_metric="aucpr"`) against static 2-layer GNNs (GCN, GraphSAGE, GAT; `hidden_dim=64`, `dropout=0.2`, `lr=0.005`, `40` epochs) and `HybridGatedModel` across five random seeds (`[42..46]`), with 500 time-block bootstraps for 95% confidence intervals.

### 2.3 Calibration, Abstention, Drift, Heuristics, and Reporting
We evaluated Platt and Isotonic calibration (`E7`) via Expected Calibration Error (ECE) and Brier score; `AbstentionPolicy` (`[0.25, 0.65]` band, `max_missing_fraction=0.20`, drift gating); `FeatureDriftDetector` and `ScoreDriftDetector` (`psi_threshold=0.25`); `LocalPerturbationExplainer` (`n=100`); six structural heuristics (`E11`); missing-attribute stress (`E15`, 0–50% masking); and deterministic `verify_report` (`E14`) across `gemma3:4b` and `qwen3.5:4b` (`n=30` real test transactions, `temperature=0.0`).

## 3. Results

### 3.1 Tabular Models Outperform Static and Hybrid GNNs (H1, H2 Negative)
Tuned tabular XGBoost outperformed every tested graph and linear baseline on Elliptic test steps `40..49` (Figure 1). Engineered XGBoost reached AP `0.6744` (`F1 0.7078`) and native 165-feature XGBoost reached AP `0.6719` (`F1 0.7165`), followed by Random Forest at `0.6644` (`F1 0.7177`). Static 2-layer GraphSAGE scored `0.4235 ± 0.0365` (refuting H1). Temporal `HybridGatedModel` scored `0.5248 ± 0.0533` on the fixed split and beat `hybrid_static_no_temporal` outside 1-std on `0/4` rolling windows (H2 not supported). Logistic Regression reached `0.2086`.

![Model Ladder Comparison](/paper-figures/fig1_model_ladder.png)

### 3.2 Step-43 Regime Shift and Drift Lead Time (E5, H3 Negative)
All models collapsed after time step 43 (Figure 2). Native XGBoost AP dropped from `0.8870` on steps `40..42` to `0.0387` on steps `43..49`. Unsupervised feature-mean drift did not trigger before the collapse (`first_alert_step=None`, 0-step lead time; H3 negative), whereas Score PSI crossed `0.25` at step 43 when performance had already fallen (Figure 3).

![Per-Step XGBoost Shift](/paper-figures/fig2_step43_shift.png)
![Drift vs Score PSI](/paper-figures/fig3_drift_psi.png)

### 3.3 Calibration, Abstention, Heuristics, Robustness, and Reporting (E7–E15)
Validation-fitted calibration reduced probability error without retraining (Figure 4): raw XGBoost pooled ECE (`0.0479`) fell to `0.0242` under Platt scaling and `0.0183` under Isotonic regression. `StateAwareFusion` reached F1 `0.7193` and ECE `0.0174`. Selective abstention lowered selective risk at `0.50` coverage to `0.0073 [0.0024, 0.0154]` versus `0.0281 [0.0182, 0.0422]` when always predicting (H4 supported at `0.50` coverage, inconclusive at `0.9874`).

![Calibration and Abstention](/paper-figures/fig4_calibration_abstention.png)

Local perturbation explanations (`n=100`) achieved a deletion gap of `+0.8030` over random-10 deletion and `+0.0988` over global ranking (H5 partial). Under missing-attribute stress (`E15`; Figure 5), clean XGBoost AP (`0.6710`) fell to `0.2237` at `50%` missing features. In grounded reporting (`E14`, `n=30`), unconstrained generation (`S1`) and unverified retrieval (`S2`) produced unsupported-claim rates of `1.0000` and `0.9056`, which deterministic `verify_report` reduced to `0.0000` (`S3`; H6 supported). Standalone degree heuristics (`fanout_ge_10`) measured `0.0000` precision and `0.0000` recall on Elliptic++ test `40..49`, and address-disjoint Elliptic++ Actor XGBoost reached `0.2693`.

![Missingness and Reporting](/paper-figures/fig5_missingness_e15.png)

## 4. System and Operational Safeguards
The serving layer (`api/server.py`, `api/validation.py`, `api/artifact_loader.py`) enforces strict per-route allowlist schemas, rejects caller-supplied score keys and non-Bitcoin chains with HTTP `422`, verifies model artifacts by SHA-256 allowlist, and keeps live 2026 ML scoring disabled (`Decision D-25`) until point-in-time validation gates pass.

## 5. Discussion
Under chronological evaluation on Elliptic, tuned tabular XGBoost (`0.6744` AP) outperformed static GraphSAGE (`0.4235 ± 0.0365`) and temporal hybrid gating (`0.5248 ± 0.0533`), and all models collapsed after time step 43 (`0.8870` to `0.0387`). One reason is that Elliptic's 165 features already embed local neighborhood and block-575,059 address-level aggregates, leaving 1-hop message passing with `77.15%` unlabeled nodes little extra structural signal.

We cannot rule out two alternative explanations: deeper multi-hop UTXO graphs beyond Elliptic's 1-hop same-step edges might alter that ranking if reconstructed from raw blocks, and the step-43 collapse may reflect an unmeasured label-shift or market-closure event rather than covariate drift. Confidence in real-world generalization remains bounded by the 2016–2017 pre-SegWit era, upstream feature leakage (`D-26`), and zero-performing degree heuristics (`E11`). Point-in-time raw chain extraction without future aggregates is required before any live-scoring model can be evaluated.

## 6. Limitations, Ethics, and Author Disclosures
- **Limitations:** Historical 2016–2017 pre-SegWit span, block-575,059 feature leakage, `77.15%` unknown labels, 1-hop truncation, step-43 collapse, unvalidated heuristics, and disabled live scoring.
- **Ethics and Non-Claims:** Outputs are investigative leads for human review only, never findings of fact, identity, ownership, or legal guilt.
- **Data and Code Availability:** Code is released under `LICENSE` (Non-Commercial Personal & Educational Use License); raw datasets and trained weights are withheld pending upstream permissions.
- **Author Disclosures:** All results trace to clean-HEAD manifests (`dirty=false`). Affiliation, ORCID, funding, competing interests, and AI-assistance disclosure remain `[VERIFY]` items to be completed by the human author prior to submission.

*Evidence: `experiments/phase2_baselines`..`phase7_robustness`, `docs/CLAIMS.md`, commit `8094f61`*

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
