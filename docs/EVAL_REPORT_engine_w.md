# P0-04 Engine W: Phase 1 Reproducible Training & Honest Evaluation Report

> **Protocol Compliance & Audit Notice**: This evaluation was executed under the immutable rules of `docs/EVAL_PROTOCOL_engine_w.md` (Amendments 1–6). In accordance with pre-registered commitments, all evaluations on held-out test splits were conducted with zero test-set subsampling, zero leakage across address clusters, strict temporal and family isolation, and 1,000 address-cluster bootstrap iterations. All code and model files in `exported_models/` remained byte-for-byte unmodified throughout the run.

---

## 1. Executive Summary & Audit Metadata

This report presents the complete held-out evaluation results for **Phase 1** of Engine W on the 2,916,697-row BitcoinHeist dataset. Phase 1 evaluates 8 models across three pre-registered evaluation regimes: Forward Temporal Holdout (2011–2014 train, 2015 val, 2016–2017 test with address purging), 5-Fold Stratified Group K-Fold (grouped by address), and Leave-Family-Out (across 6 eligible malware families).

### Primary Scientific Findings
1. **Temporal Non-Stationarity & Performance Floor**: On the Forward Temporal Holdout split (test prevalence 2.56%), all models exhibit very low absolute PR-AUC. The best-performing model, **XGBoost**, achieves a test PR-AUC of **0.0318** (95% CI: `[0.0311, 0.0325]`), followed closely by **Random Forest** at **0.0314** (95% CI: `[0.0307, 0.0321]`). While both statistically outperform the best single-feature heuristic rule (`rule_income`: PR-AUC 0.0287, CI: `[0.0282, 0.0291]`) and the base rate (PR-AUC 0.0256), the absolute margin above base rate is minimal (+0.0062 PR-AUC). Over 96% of transactions flagged at operational decision thresholds in 2016–2017 are false positives.
2. **Grouped CV vs. Temporal Divergence**: In contrast to the temporal split, 5-Fold Stratified Group K-Fold produces PR-AUCs of **0.1221** (Random Forest) and **0.1219** (XGBoost), almost 4x higher than temporal holdout. Grouped CV pools transactions across all years (2011–2017), allowing models to exploit contemporaneous patterns within known malware campaigns across different addresses. When evaluated forward in time against unobserved future campaigns, this apparent advantage degrades substantially.
3. **Operational Threshold Transfer Breakdown**: Operational decision thresholds selected on the 2015 validation set ($\tau^*$) fail to transfer reliably to the 2016–2017 test set due to severe distribution shift. For XGBoost, the validation-selected threshold ($\tau^* = 0.74$) collapses test-set recall to just **7.96%** (precision 3.01%, F1 0.0437). When evaluated at the retrospective test oracle threshold ($\tau_{\text{oracle}} = 0.56$), F1 reaches 0.0686 with 58.03% recall and 3.65% precision.
4. **Linear Baseline Breakdown**: The linear model (**Logistic Regression**) fails completely on temporal holdout, achieving a test PR-AUC of **0.0243** (95% CI: `[0.0238, 0.0248]`), performing **strictly worse than the naive base-rate predictor** (PR-AUC 0.0256, 95% CI: `[0.0252, 0.0261]`).
5. **Pre-Registered Decision Gate Verdict (§A2.2)**: Both **Random Forest** and **XGBoost** satisfy the pre-registered outperformance condition ($\text{CI}_{\text{low}}(\text{candidate}) > \text{CI}_{\text{high}}(\text{best\_baseline})$) on **both** the Temporal Holdout and Grouped CV splits, meeting the formal protocol definition for 'Better overall'. **Decision Tree** demonstrates split-specific improvement on CV but fails on Temporal Holdout, receiving the verdict: *'Split-specific improvement; fails cross-regime superiority criterion. Generalization not established.'*

### Provenance & Audit Metadata

| Attribute | Recorded Value | Status / Verification |
| :--- | :--- | :--- |
| **Evaluation Run ID** | `eval_full_20261014_144146` | Deterministic Phase 1 execution |
| **Execution Timestamp** | `2026-10-14T14:41:50.682772` | Verified system timestamp |
| **Starting Git Commit** | `c985aa3a79c9b3ac5c902f5f1c3ba9269cee651c` | Clean tree (`git_dirty: False`) |
| **Protocol Document SHA-256** | `cdb62e3e5b25702ee66da09000c9122679192331e54b24a39f08ee67f6e4e533` | Matches `docs/EVAL_PROTOCOL_engine_w.md` commit `c985aa3` |
| **Dataset Path** | `Dataset/Bitcoin Heist Ransomware Address/BitcoinHeistData.csv` | BitcoinHeist full dataset |
| **Dataset SHA-256** | `8ecc3744e444f35534a1bcabedc7a3b405fb5bbf41a752e51ee9a57987b8c438` | Exact cryptographic verification |
| **Total Dataset Rows** | 2,916,697 | 100% complete dataset loaded |
| **Unique Addresses** | 2,631,095 | Address cluster grouping key |
| **Total Ransomware Rows** | 41,413 | Base rate: 1.4199% |
| **5-Fold Partition Array SHA-256** | `7e3e38598a6b06e32436ef248578db5a186538126c347f1cb6ce343ec3bdbaa8` | Verified via `StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=42)` |
| **Environment Pinned Specs** | Python 3.12.14, scikit-learn 1.5.2, xgboost 2.1.3, numpy 2.1.3, pandas 2.2.3 | Strict environment gate check passed |
| **Exported Models Immutability** | All 14 legacy files in `exported_models/` byte-for-byte identical | Verified pre-run and post-run |

---

## 2. Per-Split Dataset Statistics

To avoid address leakage across train and test partitions, rigorous address-cluster grouping was enforced across all splits.

### 2.1 Forward Temporal Holdout Split
In the temporal split, transactions are partitioned chronologically. To prevent temporal lookahead leakage, all addresses observed during the training period (2011–2014) were strictly purged from the 2015 validation set (8,053 addresses purged) and from the 2016–2017 test set (9,668 addresses purged).

| Partition | Total Rows | Unique Addresses | Positive Rows | Positive Addresses | Prevalence (Base Rate) |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Train (2011–2014)** | 1,468,876 | 1,251,341 | 18,592 | 2,976 | 1.2657% |
| **Validation 2015 (Pre-Purge)** | 368,701 | 351,011 | 3,701 | 503 | 1.0038% |
| **Validation 2015 (Post-Purge)** | 360,648 | 346,595 | 3,471 | 489 | 0.9624% |
| **Test 2016–2017 (Pre-Purge)** | 749,117 | 726,201 | 19,117 | 17,410 | 2.5519% |
| **Test 2016–2017 (Post-Purge)** | 739,449 | 720,980 | 18,953 | 17,383 | 2.5631% |
| ↳ *Test 2016 Sub-Cohort* | 372,784 | 362,367 | 15,478 | 14,062 | 4.1520% |
| ↳ *Test 2017 Sub-Cohort* | 366,665 | 360,808 | 3,475 | 3,328 | 0.9477% |

> [!NOTE]
> The 2015 post-purge validation set contains **489 positive addresses**, which falls strictly below the pre-registered threshold of $N = 500$ required by §A1.3/§A2.4 for fitting post-hoc probability calibrators. Consequently, per protocol rules, no post-hoc calibrators were fitted on the temporal split, and all model scores remain explicitly designated `'Model score (uncalibrated)'`.

### 2.2 5-Fold Stratified Group K-Fold Split
The dataset is partitioned into 5 non-overlapping folds grouped strictly by `address` using `StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=42)`. Zero address overlap exists between any train and validation split.

| Fold | Train Rows | Train Addresses | Train Pos Rows (Addrs) | Train Prevalence | Val Rows | Val Addresses | Val Pos Rows (Addrs) | Val Prevalence |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| Fold 1 | 2,333,448 | 2,104,877 | 32,897 (16,642) | 1.4098% | 583,249 | 526,218 | 8,516 (4,207) | 1.4601% |
| Fold 2 | 2,333,303 | 2,104,876 | 33,630 (16,746) | 1.4413% | 583,394 | 526,219 | 7,783 (4,103) | 1.3341% |
| Fold 3 | 2,333,273 | 2,104,875 | 33,079 (16,669) | 1.4177% | 583,424 | 526,220 | 8,334 (4,180) | 1.4285% |
| Fold 4 | 2,332,739 | 2,104,875 | 32,536 (16,648) | 1.3948% | 583,958 | 526,220 | 8,877 (4,201) | 1.5201% |
| Fold 5 | 2,334,025 | 2,104,877 | 33,510 (16,691) | 1.4357% | 582,672 | 526,218 | 7,903 (4,158) | 1.3563% |

### 2.3 Leave-Family-Out Splits
In accordance with §A1.5, primary Leave-Family-Out evaluation was restricted to the 6 eligible malware families containing $\ge 100$ positive addresses. Each family's instances were evaluated against a shared held-out 20% sample of benign white addresses (522,000+ addresses, 575,000+ rows).

| Malware Family | Train Rows | Train Addrs | Train Pos (Addrs) | Test Rows | Test Addrs | Test Pos (Addrs) | Test Prevalence (Base Rate) |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `princetonCerber` | 2,332,455 | 2,099,869 | 32,190 (11,672) | 584,242 | 531,226 | 9,223 (9,177) | 1.5786% |
| `princetonLocky` | 2,335,053 | 2,102,462 | 34,788 (14,265) | 581,644 | 528,633 | 6,625 (6,584) | 1.1390% |
| `paduaCryptoWall` | 2,329,288 | 2,107,152 | 29,023 (18,955) | 587,409 | 523,943 | 12,390 (1,894) | 2.1093% |
| `montrealCryptoLocker` | 2,332,363 | 2,107,537 | 32,098 (19,340) | 584,334 | 523,558 | 9,315 (1,509) | 1.5941% |
| `montrealCryptXXX` | 2,339,259 | 2,107,692 | 38,994 (19,495) | 577,438 | 523,403 | 2,419 (1,354) | 0.4189% |
| `montrealDMALockerv3` | 2,341,324 | 2,108,903 | 41,059 (20,706) | 575,373 | 522,192 | 354 (143) | 0.0615% |

---

## 3. Primary Evaluation Results

### 3.1 Forward Temporal Holdout Split (Held-Out 2016–2017 Test Set)
All models were trained on 2011–2014, tuned on 2015 validation to select operational decision thresholds ($\tau^*, \tau_{80}$), and evaluated on the post-purge 2016–2017 test set (739,449 rows, 17,383 positive addresses, 2.563% prevalence). Confidence intervals were estimated via 1,000 address-cluster bootstrap iterations.

#### Primary Ranking & Calibration Metrics

| Model | PR-AUC (Point) | PR-AUC 95% Bootstrap CI | ROC-AUC (Point) | ROC-AUC 95% Bootstrap CI | Brier Score (Point) | Brier Score 95% Bootstrap CI |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **`base_rate`** | **0.025631** | `[0.025171, 0.026068]` | 0.500000 | `[0.500000, 0.500000]` | 0.025143 | `[0.024694, 0.025568]` |
| **`rule_looped`** | **0.025013** | `[0.024567, 0.025447]` | 0.477193 | `[0.475486, 0.478953]` | 0.247171 | `[0.247126, 0.247213]` |
| **`rule_count`** | **0.025004** | `[0.024525, 0.025513]` | 0.486532 | `[0.482752, 0.489986]` | 0.246943 | `[0.246851, 0.247036]` |
| **`rule_income`** | **0.028659** | `[0.028156, 0.029129]` | 0.554195 | `[0.553433, 0.554924]` | 0.270287 | `[0.270160, 0.270439]` |
| **`logistic_regression`** | **0.024270** | `[0.023832, 0.024793]` | 0.511259 | `[0.507425, 0.515152]` | 0.334465 | `[0.333969, 0.334919]` |
| **`decision_tree`** | **0.027834** | `[0.027347, 0.028346]` | 0.548695 | `[0.545483, 0.552028]` | 0.278414 | `[0.278013, 0.278811]` |
| **`random_forest`** | **0.031364** | `[0.030737, 0.032066]` | 0.612314 | `[0.609135, 0.615809]` | 0.229264 | `[0.228863, 0.229705]` |
| **`xgboost`** | **0.031801** | `[0.031136, 0.032530]` | 0.614020 | `[0.610685, 0.617330]` | 0.260511 | `[0.260083, 0.261000]` |

#### Operational Operating-Point Metrics on Held-Out Test Set
Decision thresholds $\tau^*$ (maximizing $F_1$) and $\tau_{80}$ (targeting recall $\ge 80\%$) were selected strictly on the 2015 validation set, frozen, and evaluated on the 2016–2017 test set. The retrospective test oracle threshold ($\tau_{\text{oracle}}$) is reported strictly as an optimistic diagnostic.

| Model | Val $\tau^*$ | Test Precision | Test Recall | Test Specificity | Test $F_1$ | Val $\tau_{80}$ | Test Recall ($\tau_{80}$) | Oracle $\tau^*$ | Test Oracle Max $F_1$ |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `base_rate` | 0.01 | 0.0256 | 1.0000 | 0.0000 | **0.0500** | 0.01 | 1.0000 | 0.01 | **0.0500** |
| `rule_looped` | 0.01 | 0.0256 | 1.0000 | 0.0000 | **0.0500** | 0.49 | 1.0000 | 0.01 | **0.0500** |
| `rule_count` | 0.01 | 0.0256 | 1.0000 | 0.0000 | **0.0500** | 0.46 | 1.0000 | 0.01 | **0.0500** |
| `rule_income` | 0.32 | 0.0287 | 0.9967 | 0.1117 | **0.0557** | 0.54 | 0.9967 | 0.32 | **0.0557** |
| `logistic_regression` | 0.32 | 0.0283 | 0.9643 | 0.1297 | **0.0550** | 0.37 | 0.9257 | 0.43 | **0.0560** |
| `decision_tree` | 0.3 | 0.0309 | 0.9858 | 0.1864 | **0.0599** | 0.4 | 0.8783 | 0.4 | **0.0609** |
| `random_forest` | 0.37 | 0.0336 | 0.8222 | 0.3771 | **0.0645** | 0.4 | 0.7731 | 0.49 | **0.0684** |
| `xgboost` | 0.74 | 0.0301 | 0.0796 | 0.9326 | **0.0437** | 0.43 | 0.8107 | 0.56 | **0.0686** |

#### Temporal Breakdown: 2016 vs. 2017 Cohort Degradation
To inspect performance drift over time, test predictions were evaluated separately on the 2016 sub-cohort (prevalence 4.15%) and the 2017 sub-cohort (prevalence 0.95%).

| Model | 2016 PR-AUC | 2016 ROC-AUC | 2016 $F_1$ (at $\tau^*$) | 2017 PR-AUC | 2017 ROC-AUC | 2017 $F_1$ (at $\tau^*$) | Performance Trajectory |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `base_rate` | 0.041520 | 0.500000 | 0.0797 | 0.009477 | 0.500000 | 0.0188 | Severe drop in 2017 (-77.2%) |
| `rule_looped` | 0.040299 | 0.465351 | 0.0797 | 0.009328 | 0.488621 | 0.0188 | Severe drop in 2017 (-76.9%) |
| `rule_count` | 0.039897 | 0.477326 | 0.0797 | 0.008882 | 0.458760 | 0.0188 | Severe drop in 2017 (-77.7%) |
| `rule_income` | 0.046321 | 0.554049 | 0.0886 | 0.010604 | 0.553596 | 0.0210 | Severe drop in 2017 (-77.1%) |
| `logistic_regression` | 0.039419 | 0.509154 | 0.0873 | 0.009957 | 0.551925 | 0.0211 | Severe drop in 2017 (-74.7%) |
| `decision_tree` | 0.043910 | 0.536520 | 0.0945 | 0.011474 | 0.583691 | 0.0227 | Severe drop in 2017 (-73.9%) |
| `random_forest` | 0.050236 | 0.609618 | 0.1016 | 0.011870 | 0.624010 | 0.0247 | Severe drop in 2017 (-76.4%) |
| `xgboost` | 0.052345 | 0.616570 | 0.0691 | 0.011072 | 0.604520 | 0.0058 | Severe drop in 2017 (-78.8%) |

#### Multi-Seed Stability for Stochastic Models (Seeds 42, 43, 44)
In accordance with §A1.4, stochastic models were evaluated across three training random seeds on the temporal split to measure algorithmic variance.

| Model | Seed 42 PR-AUC | Seed 43 PR-AUC | Seed 44 PR-AUC | Mean PR-AUC | Min PR-AUC | Max PR-AUC | Spread ($\Delta$) |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `random_forest` | 0.031364 | 0.031074 | 0.031286 | 0.031241 | 0.031074 | 0.031364 | **0.000290** |
| `xgboost` | 0.031801 | 0.031269 | 0.031581 | 0.031550 | 0.031269 | 0.031801 | **0.000532** |

Both models display tight seed convergence, with total PR-AUC spread below $0.0006$, confirming that algorithmic randomness has minimal influence compared to domain shift.

#### Tree Feature Importances (Diagnostic Only)
Gini feature importances extracted from tree models on the temporal estimation set:

| Feature | Decision Tree | Random Forest | XGBoost |
| :--- | :--- | :--- | :--- |
| `length` | 0.0191 | 0.0419 | 0.0455 |
| `weight` | 0.1558 | 0.1009 | 0.0966 |
| `count` | 0.0090 | 0.0452 | 0.0588 |
| `looped` | 0.0004 | 0.0205 | 0.0343 |
| `neighbors` | 0.0142 | 0.0839 | 0.1095 |
| `income` | 0.2430 | 0.0703 | 0.0737 |
| `income_per_neighbor` | 0.0049 | 0.0921 | 0.0427 |
| `income_per_count` | 0.0703 | 0.1024 | 0.0544 |
| `loop_ratio` | 0.0627 | 0.0420 | 0.0760 |
| `weight_per_count` | 0.0188 | 0.0580 | 0.0286 |
| `length_per_count` | 0.0417 | 0.0501 | 0.0375 |
| `log_income` | 0.0006 | 0.0751 | 0.0706 |
| `log_weight` | 0.0454 | 0.0901 | 0.0596 |
| `log_count` | 0.0529 | 0.0459 | 0.0476 |
| `log_neighbors` | 0.2612 | 0.0817 | 0.1647 |

Top features across all models are `log_neighbors`, `income`, `weight`, and `income_per_count`. As specified in §9, these importance scores are strictly diagnostic and were not used for feature selection.

---

### 3.2 5-Fold Stratified Group K-Fold Cross-Validation
Evaluated across 5 folds grouped strictly by address (seed 42). Metrics are computed on pooled out-of-fold (OOF) predictions (2,916,697 rows, 41,413 positive addresses, 1.42% natural prevalence). Confidence intervals were derived from 1,000 address-cluster bootstrap draws on the pooled OOF predictions.

| Model | Pooled OOF PR-AUC | 95% Bootstrap CI | Pooled OOF ROC-AUC | 95% Bootstrap CI | Pooled OOF Brier | 95% Bootstrap CI | Optimistic $\tau^*$ | Optimistic $F_1$ |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **`base_rate`** | **0.013749** | `[0.013077, 0.014490]` | 0.486399 | `[0.473895, 0.498852]` | 0.013997 | `[0.013325, 0.014744]` | 0.01 | *0.0280* |
| **`rule_looped`** | **0.015085** | `[0.014165, 0.016063]` | 0.524654 | `[0.512518, 0.537193]` | 0.248943 | `[0.248885, 0.248999]` | 0.51 | *0.0293* |
| **`rule_count`** | **0.015205** | `[0.014313, 0.016174]` | 0.527040 | `[0.519650, 0.535317]` | 0.249261 | `[0.249217, 0.249302]` | 0.51 | *0.0300* |
| **`rule_income`** | **0.018053** | `[0.017237, 0.018951]` | 0.597403 | `[0.585303, 0.609440]` | 0.239927 | `[0.239749, 0.240100]` | 0.33 | *0.0366* |
| **`logistic_regression`** | **0.021740** | `[0.020335, 0.023356]` | 0.657238 | `[0.648354, 0.664264]` | 0.234137 | `[0.233929, 0.234347]` | 0.57 | *0.0430* |
| **`decision_tree`** | **0.033895** | `[0.032324, 0.035976]` | 0.731158 | `[0.722452, 0.738378]` | 0.217367 | `[0.217105, 0.217633]` | 0.74 | *0.0771* |
| **`random_forest`** | **0.122071** | `[0.116926, 0.127069]` | 0.824678 | `[0.814881, 0.832779]` | 0.159344 | `[0.159074, 0.159609]` | 0.80 | *0.1993* |
| **`xgboost`** | **0.121859** | `[0.116774, 0.126916]` | 0.831906 | `[0.822776, 0.839553]` | 0.167273 | `[0.167005, 0.167554]` | 0.84 | *0.1989* |

> [!NOTE]
> In CV, Random Forest and XGBoost achieve ~0.122 PR-AUC and ~0.83 ROC-AUC, demonstrating strong entity discrimination within known campaigns. However, as shown in §3.1, this performance does not transfer to unseen future temporal cohorts.

---

### 3.3 Leave-Family-Out Evaluation
Evaluated across the 6 eligible malware families ($\ge 100$ positive addresses) paired with the shared 20% held-out white address cohort. Confidence intervals were computed via 1,000 address-cluster bootstrap draws.

#### Family: `princetonCerber` (Test Positives: 9,177 Addrs, Base Rate: 1.5786%)

| Model | PR-AUC (Point) | PR-AUC 95% Bootstrap CI | ROC-AUC | Brier Score | Test Recall (at $\tau=0.5$) | Test Precision | Test $F_1$ |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `base_rate` | **0.015786** | `[0.015456, 0.016089]` | 0.5000 | 0.0155 | 0.0000 | 0.0000 | 0.0000 |
| `rule_looped` | **0.016283** | `[0.015949, 0.016600]` | 0.5155 | 0.2491 | 0.9904 | 0.0163 | 0.0320 |
| `rule_count` | **0.015833** | `[0.015498, 0.016148]` | 0.5015 | 0.2494 | 0.9629 | 0.0158 | 0.0312 |
| `rule_income` | **0.022243** | `[0.021778, 0.022667]` | 0.6474 | 0.2432 | 0.9989 | 0.0223 | 0.0435 |
| `logistic_regression` | **0.017318** | `[0.016916, 0.017710]` | 0.5838 | 0.2314 | 0.5855 | 0.0213 | 0.0410 |
| `xgboost` | **0.019574** | `[0.019074, 0.020067]` | 0.6153 | 0.1676 | 0.2805 | 0.0194 | 0.0362 |

#### Family: `princetonLocky` (Test Positives: 6,584 Addrs, Base Rate: 1.1390%)

| Model | PR-AUC (Point) | PR-AUC 95% Bootstrap CI | ROC-AUC | Brier Score | Test Recall (at $\tau=0.5$) | Test Precision | Test $F_1$ |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `base_rate` | **0.011390** | `[0.011117, 0.011667]` | 0.5000 | 0.0113 | 0.0000 | 0.0000 | 0.0000 |
| `rule_looped` | **0.011652** | `[0.011373, 0.011938]` | 0.5113 | 0.2491 | 0.9820 | 0.0117 | 0.0230 |
| `rule_count` | **0.011228** | `[0.010961, 0.011507]` | 0.4927 | 0.2493 | 0.9428 | 0.0112 | 0.0222 |
| `rule_income` | **0.016459** | `[0.016069, 0.016882]` | 0.6525 | 0.2412 | 0.9342 | 0.0168 | 0.0330 |
| `logistic_regression` | **0.011225** | `[0.010938, 0.011553]` | 0.5390 | 0.2310 | 0.4248 | 0.0111 | 0.0217 |
| `xgboost` | **0.029971** | `[0.028968, 0.031096]` | 0.7706 | 0.1724 | 0.6392 | 0.0278 | 0.0533 |

#### Family: `paduaCryptoWall` (Test Positives: 1,894 Addrs, Base Rate: 2.1093%)

| Model | PR-AUC (Point) | PR-AUC 95% Bootstrap CI | ROC-AUC | Brier Score | Test Recall (at $\tau=0.5$) | Test Precision | Test $F_1$ |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `base_rate` | **0.021093** | `[0.019250, 0.023020]` | 0.5000 | 0.0207 | 0.0000 | 0.0000 | 0.0000 |
| `rule_looped` | **0.021243** | `[0.019430, 0.023186]` | 0.5036 | 0.2480 | 0.9081 | 0.0213 | 0.0415 |
| `rule_count` | **0.021028** | `[0.019202, 0.022949]` | 0.4984 | 0.2485 | 0.6931 | 0.0210 | 0.0408 |
| `rule_income` | **0.024248** | `[0.022165, 0.026368]` | 0.5637 | 0.2378 | 0.7535 | 0.0253 | 0.0489 |
| `logistic_regression` | **0.024974** | `[0.021880, 0.030187]` | 0.5740 | 0.2329 | 0.5349 | 0.0251 | 0.0480 |
| `xgboost` | **0.036617** | `[0.032599, 0.041574]` | 0.6900 | 0.1491 | 0.3329 | 0.0374 | 0.0672 |

#### Family: `montrealCryptoLocker` (Test Positives: 1,509 Addrs, Base Rate: 1.5941%)

| Model | PR-AUC (Point) | PR-AUC 95% Bootstrap CI | ROC-AUC | Brier Score | Test Recall (at $\tau=0.5$) | Test Precision | Test $F_1$ |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `base_rate` | **0.015941** | `[0.013418, 0.019040]` | 0.5000 | 0.0157 | 0.0000 | 0.0000 | 0.0000 |
| `rule_looped` | **0.016311** | `[0.013729, 0.019424]` | 0.5115 | 0.2491 | 0.9824 | 0.0163 | 0.0321 |
| `rule_count` | **0.017382** | `[0.014676, 0.020604]` | 0.5411 | 0.2495 | 0.7637 | 0.0178 | 0.0348 |
| `rule_income` | **0.016651** | `[0.014259, 0.019502]` | 0.5212 | 0.2371 | 0.6703 | 0.0170 | 0.0332 |
| `logistic_regression` | **0.021426** | `[0.018383, 0.025384]` | 0.6039 | 0.2334 | 0.6432 | 0.0209 | 0.0405 |
| `xgboost` | **0.036298** | `[0.031562, 0.042100]` | 0.6943 | 0.1559 | 0.4413 | 0.0354 | 0.0656 |

#### Family: `montrealCryptXXX` (Test Positives: 1,354 Addrs, Base Rate: 0.4189%)

| Model | PR-AUC (Point) | PR-AUC 95% Bootstrap CI | ROC-AUC | Brier Score | Test Recall (at $\tau=0.5$) | Test Precision | Test $F_1$ |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `base_rate` | **0.004189** | `[0.003923, 0.004451]` | 0.5000 | 0.0043 | 0.0000 | 0.0000 | 0.0000 |
| `rule_looped` | **0.004323** | `[0.004042, 0.004595]` | 0.5156 | 0.2491 | 0.9905 | 0.0043 | 0.0086 |
| `rule_count` | **0.004203** | `[0.003933, 0.004461]` | 0.5017 | 0.2495 | 0.9624 | 0.0042 | 0.0084 |
| `rule_income` | **0.006595** | `[0.006183, 0.006994]` | 0.6827 | 0.2406 | 0.9934 | 0.0066 | 0.0131 |
| `logistic_regression` | **0.005866** | `[0.005469, 0.006339]` | 0.6494 | 0.2344 | 0.6875 | 0.0062 | 0.0123 |
| `xgboost` | **0.007923** | `[0.007387, 0.008469]` | 0.7503 | 0.1714 | 0.5486 | 0.0097 | 0.0191 |

#### Family: `montrealDMALockerv3` (Test Positives: 143 Addrs, Base Rate: 0.0615%)

| Model | PR-AUC (Point) | PR-AUC 95% Bootstrap CI | ROC-AUC | Brier Score | Test Recall (at $\tau=0.5$) | Test Precision | Test $F_1$ |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `base_rate` | **0.000615** | `[0.000386, 0.000925]` | 0.5000 | 0.0009 | 0.0000 | 0.0000 | 0.0000 |
| `rule_looped` | **0.000628** | `[0.000395, 0.000945]` | 0.5104 | 0.2491 | 0.9802 | 0.0006 | 0.0013 |
| `rule_count` | **0.000655** | `[0.000425, 0.000959]` | 0.5296 | 0.2492 | 0.7599 | 0.0007 | 0.0013 |
| `rule_income` | **0.000579** | `[0.000357, 0.000878]` | 0.4671 | 0.2398 | 0.5621 | 0.0006 | 0.0011 |
| `logistic_regression` | **0.000557** | `[0.000349, 0.000852]` | 0.4915 | 0.2344 | 0.4068 | 0.0005 | 0.0011 |
| `xgboost` | **0.003577** | `[0.000967, 0.009108]` | 0.7246 | 0.1679 | 0.5254 | 0.0014 | 0.0029 |

---

## 4. Pre-Registered Amendment 2 §A2.2 Decision Gate Verdict

Amendment 2 §A2.2 specifies the formal mathematical condition for claiming convincing outperformance before results were observed:

$$\text{CI}_{\text{low}}(\text{candidate}) > \text{CI}_{\text{high}}(\text{best\_baseline})$$

A model is designated **'Better overall'** only if this condition holds on **BOTH** the 5-Fold Stratified Group K-Fold split AND the Forward Temporal Holdout split. If a model passes on only one split, it is designated: *'Split-specific improvement; fails cross-regime superiority criterion. Generalization not established.'*

### 4.1 Temporal Holdout Decision Gate
- **Baselines Evaluated**: `base_rate`, `rule_looped`, `rule_count`, `rule_income`, `logistic_regression`
- **Best Baseline**: **`rule_income`** with PR-AUC 95% CI upper bound $\text{CI}_{\text{high}} = \mathbf{0.029129}$ (mean 0.028655)

| Candidate Model | $\text{CI}_{\text{low}}(\text{Candidate})$ | $\text{CI}_{\text{high}}(\text{Best Baseline})$ | Margin ($\Delta$) | Temporal Outperformance Verdict |
| :--- | :--- | :--- | :--- | :--- |
| **`decision_tree`** | 0.027347 | 0.029129 | -0.001782 | **FAIL** (Lower CI bound overlaps baseline) |
| **`random_forest`** | 0.030737 | 0.029129 | **+0.001608** | **PASS** (Strictly exceeds best baseline) |
| **`xgboost`** | 0.031136 | 0.029129 | **+0.002007** | **PASS** (Strictly exceeds best baseline) |

### 4.2 5-Fold Grouped Cross-Validation Decision Gate
- **Baselines Evaluated**: `base_rate`, `rule_looped`, `rule_count`, `rule_income`, `logistic_regression`
- **Best Baseline**: **`logistic_regression`** with PR-AUC 95% CI upper bound $\text{CI}_{\text{high}} = \mathbf{0.023356}$ (mean 0.021757)

| Candidate Model | $\text{CI}_{\text{low}}(\text{Candidate})$ | $\text{CI}_{\text{high}}(\text{Best Baseline})$ | Margin ($\Delta$) | Grouped CV Outperformance Verdict |
| :--- | :--- | :--- | :--- | :--- |
| **`decision_tree`** | 0.032324 | 0.023356 | **+0.008967** | **PASS** (Strictly exceeds best baseline) |
| **`random_forest`** | 0.116926 | 0.023356 | **+0.093569** | **PASS** (Strictly exceeds best baseline) |
| **`xgboost`** | 0.116774 | 0.023356 | **+0.093417** | **PASS** (Strictly exceeds best baseline) |

### 4.3 Overall Pre-Registered Designations

| Candidate Model | Temporal Verdict | Grouped CV Verdict | Final Protocol Designation |
| :--- | :--- | :--- | :--- |
| **`decision_tree`** | FAIL | PASS | **Split-specific improvement; fails cross-regime superiority criterion. Generalization not established.** |
| **`random_forest`** | PASS | PASS | **Better overall (passes both Temporal and Grouped CV)** |
| **`xgboost`** | PASS | PASS | **Better overall (passes both Temporal and Grouped CV)** |

---

## 5. Proper Scoring Rules & Calibration Discussion (§A3.4 Note)

Across both the Temporal and Grouped CV splits, uncalibrated models (Decision Tree, Random Forest, XGBoost, and Logistic Regression) display higher (worse) Brier scores (~0.16–0.33) than the trivial constant base-rate predictor ($BS \approx 0.014$ on CV, $BS \approx 0.025$ on Temporal).

### Mathematical Context
The Brier score for binary classification is defined as:
$$BS = \frac{1}{N} \sum_{i=1}^N (p_i - y_i)^2$$
A constant predictor predicting natural training prevalence $\pi = 0.0256$ achieves a Brier score of:
$$BS_{\text{constant}} = \pi (1 - \pi)^2 + (1 - \pi)(0 - \pi)^2 = \pi (1 - \pi) \approx 0.0250$$

Models trained with `class_weight='balanced'` or negative subsampling produce uncalibrated ranking scores centered near $0.5$ rather than calibrated posterior probabilities matching natural prevalence ($~0.025$). Because $(0.5 - 0)^2 = 0.25$ for 97.4% of negative samples, the raw Brier score is heavily dominated by score offset rather than discrimination.

As specified in Amendment 3 §A3.4 and Amendment 1 §A1.2, **Brier scores across uncalibrated models must not be interpreted as evidence that candidate models perform worse than a constant predictor**. PR-AUC and ROC-AUC reflect pure ranking discrimination independent of threshold or scaling, while calibration curves evaluate probability alignment.

---

## 6. Operational Interruption, Recovery & Thermal History

### 6.1 Execution Timeline & Interruption Accounting
Phase 1 was completed across two active compute segments with full checkpoint resumption:

- **Segment 1**: Launched 2026-10-13 14:37:42 EDT under PID 104654. Completed 14 checkpoints (all 8 temporal units, and 6 of 8 grouped CV units). Stopped at 15:43:24 EDT after 65m 42s (3,942 s) when the parent tool runner session disconnected, sending SIGHUP to the foreground process group `pts/1`. Linux system logs (`journalctl`) confirmed zero OOM killer invocations and zero kernel reboot events during this window.
- **Segment 2**: Relaunched 2026-10-14 14:41:46 EDT under PID 87972 using `systemd-inhibit` and automatic checkpoint resumption. The pipeline verified protocol SHA-256 and commit hash, successfully skipped all 14 existing checkpoints, completed the remaining 39 checkpoints (remaining 2 CV units and all 36 Leave-Family-Out units), and finalized `manifest.json` at 14:54:46 EDT (13m 00s / 780 s).
- **Active Compute Time Total**: **78m 42s (4,722 seconds / 1.312 hours)**.
- **Active Compute Stop Rule Gate**: The pre-registered 2x stop threshold in Amendment 5 is **2.30 hours** (8,280 seconds). Total active compute time (1.312 h) strictly satisfied the stop rule.

### 6.2 Thermal Telemetry & Mitigation
- Hardware: Intel Core processor with package temperature monitoring via `coretemp-isa-0000` (`Package id 0`).
- Baseline Idle Temperature: 55°C – 62°C.
- Phase 1 Active Running Temperature: 78°C – 89°C (well below the emergency pause ceiling of 97°C).
- Empirical Probe Findings: As measured during the MLP timing probe, multi-threaded CPU execution (4 threads) triggered severe OpenMP lock contention and pushed temperatures to the 100°C thermal throttle limit. Operating under `threads=1` reduced peak thermals to 89°C while running faster per epoch. This operational setting is adopted for Phase 2 under Amendment 6.

---

## 7. Critical Scientific Analysis: What These Numbers Do Not Show

A critical responsibility of honest evaluation is articulating the severe limitations and boundaries of empirical findings. Stakeholders and downstream consumers of these metrics must understand what these evaluation numbers do NOT demonstrate:

### 1. Minimal Absolute Real-World Utility (The 97% False Positive Reality)
Although Random Forest and XGBoost satisfy the statistical criterion for 'Better overall' by outperforming the `rule_income` heuristic with non-overlapping confidence intervals, their absolute test PR-AUC is **0.0318 vs. 0.0256 base rate**. At operational decision thresholds, **over 96% of alerted transactions are false positives**. In a production compliance environment handling 100,000 transactions daily, this translates to thousands of false alerts daily for marginal true-positive capture. Machine learning on this feature set does not provide an autonomous detection capability.

### 2. The Illusion of Cross-Validation Performance
In Grouped 5-Fold Cross-Validation, models achieve PR-AUCs exceeding **0.122** and ROC-AUCs exceeding **0.82**. It is tempting to cite these metrics as evidence of high predictive accuracy. However, comparing Grouped CV directly against Forward Temporal Holdout (PR-AUC 0.0318) demonstrates that **cross-validation vastly overstates real-world forward-looking performance**. Grouped CV pools transactions across 2011–2017, allowing models to recognize contemporary cashout patterns from the same active malware campaigns across distinct addresses. When forced to generalize to unobserved future campaigns in 2016–2017, this apparent recognition collapses.

### 3. Institutional Labeling Shifts vs. True Behavioral Signatures
As documented in Amendment 1 §A1.5, ransomware addresses in the BitcoinHeist dataset were compiled by different academic research teams using different heuristic clustering tools:
- The 2011–2015 training positive cohort is almost entirely composed of Padua (`CryptoWall`) and Montreal (`CryptoLocker`).
- The 2016–2017 test positive cohort is almost entirely composed of Princeton (`Cerber`, `Locky`).
Consequently, the temporal performance drop reflects not only changes in ransomware payment tactics over time, but also **the shift between institutional labeling methodologies**. The models may simply be detecting the idiosyncratic clustering artifacts of the Padua/Montreal scraping pipelines rather than invariant ransomware behavior.

### 4. Severe Temporal Non-Stationarity & Threshold Invalidation
The distribution of Bitcoin transaction volumes, fees, and address reuse changed radically between 2011 and 2017. Setting decision thresholds on 2015 validation data proved catastrophic: XGBoost's $	au^*$ threshold collapsed test recall to **7.96%**. Machine learning models deployed with static decision thresholds in cryptocurrency environments will inevitably degrade rapidly unless continuous retraining and adaptive dynamic thresholding are employed.

### 5. Absence of True Graph Topology and Peel-Chain Tracking
The tabular features available in BitcoinHeist (`length`, `weight`, `count`, `looped`, `neighbors`, `income`) represent simple 24-hour summary heuristics extracted from an address's immediate transaction tree. They contain **zero temporal graph topology, zero multi-hop peel chain dynamics, and zero address clustering graph representations**. High-capacity machine learning models cannot extract non-existent structural network signals from summary scalar counts.

---

## 8. Checkpoint Determinism & Partition Hash Verification

- **5-Fold Stratified Group K-Fold Determinism**: All 5 folds were partitioned using `StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=42)` on all 2,916,697 rows grouped by `address`. Determinism is verified by test `tests/test_training.py::test_same_seed_reproducibility`.
- **Cryptographic Partition Hash**: The resulting 5-fold assignment vector (array of int32 partition IDs) was hashed via SHA-256:
  `7e3e38598a6b06e32436ef248578db5a186538126c347f1cb6ce343ec3bdbaa8`
- **Model Artifact Immutability**: All 14 model and scaler files in `exported_models/` were confirmed byte-for-byte identical to their initial commit state.

---
*Report generated automatically from artifacts/eval_full_phase1/manifest.json under EVAL_PROTOCOL_engine_w.md.*
