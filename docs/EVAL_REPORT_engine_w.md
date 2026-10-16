# P0-04 Engine W: Complete Reproducible Training & Honest Evaluation Report

> **Protocol Compliance & Audit Notice**: This evaluation was executed under the immutable rules of `docs/EVAL_PROTOCOL_engine_w.md` (Amendments 1–6). In accordance with pre-registered commitments, all evaluations on held-out test splits were conducted with zero test-set subsampling, zero leakage across address clusters, strict temporal and family isolation, and 1,000 address-cluster bootstrap iterations. All code and model files in `exported_models/` remained byte-for-byte unmodified throughout the run. This documentation differs from the run's starting commit (`c985aa3`) only in documentation and report files.

---

## 1. Executive Summary & Audit Metadata

This report presents the complete held-out evaluation results for **Engine W** on the 2,916,697-row BitcoinHeist dataset across Phase 1 (8 models: `base_rate`, 3 single-feature rules, `logistic_regression`, `decision_tree`, `random_forest`, `xgboost`) and Phase 2 (`deep_mlp`). Models were evaluated across three pre-registered evaluation regimes:
1. **Forward Temporal Holdout**: 2011–2014 train, 2015 validation with frozen threshold selection, and 2016–2017 test with address purging.
2. **5-Fold Stratified Group K-Fold**: Partitioned strictly by address (seed 42) with pooled out-of-fold (OOF) evaluation.
3. **Leave-Family-Out**: Evaluated across 6 eligible malware families ($\ge 100$ positive addresses) against a shared held-out 20% sample of benign addresses.

### Primary Scientific Findings
1. **Temporal Non-Stationarity & Performance Floor**: On the Forward Temporal Holdout split (test prevalence 2.56%), all models exhibit very low absolute PR-AUC. The best-performing model, **XGBoost**, achieves a test PR-AUC of **0.0318** (95% CI: `[0.0311, 0.0325]`, 1.24x lift over base rate), followed by **Random Forest** at **0.0314** (95% CI: `[0.0307, 0.0321]`, 1.22x lift), and `rule_income` at **0.0287** (95% CI: `[0.0282, 0.0291]`, 1.12x lift). Neural Net (`deep_mlp`) achieves **0.0272** (95% CI: `[0.0267, 0.0277]`, 1.06x lift). Over 96% of address-day records flagged at operational decision thresholds in 2016–2017 are false alarms.
2. **Grouped CV vs. Temporal Divergence**: In contrast to the temporal split, 5-Fold Stratified Group K-Fold produces PR-AUCs of **0.1221** (Random Forest, 8.60x lift) and **0.1219** (XGBoost, 8.58x lift), roughly 8-9x higher than the base rate (0.0142). Grouped CV pools address-day records across all years (2011–2017), allowing models to exploit contemporaneous patterns within known malware campaigns across different addresses. When evaluated forward in time against unobserved future campaigns, this apparent advantage degrades substantially.
3. **Operational Threshold Transfer Breakdown**: Operational decision thresholds selected on the 2015 validation set ($\tau^*$) fail to transfer reliably to the 2016–2017 test set due to severe distribution shift. For XGBoost, the validation-selected threshold ($\tau^* = 0.74$) yields test recall of **7.96%**, precision of **3.01%**, and false-alarm share of **96.99%** ($F_1 = 0.0437$, which scores strictly below the trivial 'flag everything' rule of $F_1 = 0.04998$). Similarly, Deep MLP at its validated threshold ($\tau^* = 0.03$) yields recall of **11.55%**, precision of **1.87%**, and false-alarm share of **98.13%** ($F_1 = 0.0322$).
4. **Linear Baseline Breakdown**: The linear model (**Logistic Regression**) fails on temporal holdout, achieving a test PR-AUC of **0.0243** (95% CI: `[0.0238, 0.0248]`, 0.95x lift), performing **strictly worse than the naive base-rate predictor** (PR-AUC 0.0256, 95% CI: `[0.0252, 0.0261]`).
5. **Pre-Registered Decision Gate Verdict (§A2.2)**: Under the pre-registered mathematical criterion ($\text{CI}_{\text{low}}(\text{candidate}) > \text{CI}_{\text{high}}(\text{best\_baseline})$), **Random Forest** and **XGBoost** are formally designated 'Better overall' because their 95% bootstrap intervals strictly exceed the best baseline on both splits. However, this is strictly a mathematical statement about evaluation sampling uncertainty; the temporal gain is modest (+0.0062 PR-AUC over base rate, +0.0031 over single-feature income heuristic), and false-alarm shares remain 96.6%–97.0%. **Decision Tree** and **Deep MLP** pass on CV but fail on Temporal Holdout, receiving the verdict: *'Split-specific improvement; fails cross-regime superiority criterion. Generalization not established.'*

### Provenance & Audit Metadata

| Attribute | Recorded Value | Status / Verification |
| :--- | :--- | :--- |
| **Phase 1 Run ID** | `eval_full_20261014_144146` | Deterministic Phase 1 execution |
| **Phase 2 Run ID** | `eval_full_20261014_161123` | Deterministic Phase 2 execution |
| **Starting Git Commit** | `c985aa3a79c9b3ac5c902f5f1c3ba9269cee651c` | Clean tree (`git_dirty: False`) |
| **Protocol Document SHA-256** | `cdb62e3e5b25702ee66da09000c9122679192331e54b24a39f08ee67f6e4e533` | Matches `docs/EVAL_PROTOCOL_engine_w.md` commit `c985aa3` |
| **Dataset Path** | `Dataset/Bitcoin Heist Ransomware Address/BitcoinHeistData.csv` | BitcoinHeist full dataset |
| **Dataset SHA-256** | `8ecc3744e444f35534a1bcabedc7a3b405fb5bbf41a752e51ee9a57987b8c438` | Exact cryptographic verification |
| **Total Dataset Rows** | 2,916,697 | 100% complete dataset loaded |
| **Total Unique Addresses** | 2,631,095 | Address cluster grouping key |
| **Total Ransomware Rows** | 41,413 | Base rate: 1.4199% |
| **Total Unique Ransomware Addresses** | **20,849** | `df[df['is_ransomware']==1]['address'].nunique()` |
| **5-Fold Partition Array SHA-256** | `7e3e38598a6b06e32436ef248578db5a186538126c347f1cb6ce343ec3bdbaa8` | Verified via `StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=42)` |
| **Environment Pinned Specs** | Python 3.12.14, scikit-learn 1.5.2, xgboost 2.1.3, numpy 2.1.3, pandas 2.2.3 | Strict environment gate check passed |
| **Exported Models Immutability** | All 14 legacy files in `exported_models/` byte-for-byte identical | Verified pre-run and post-run |

---

## 2. Per-Split Dataset Statistics & Address Accounting

### 2.1 Computation of Positive Addresses Across Splits
To ensure statistical integrity, all address counts in this report are computed strictly as unique address identifiers:
$$\text{Positive Addresses} = \left| \{ \text{address} \mid y_i = 1 \} \right|$$
In the overall dataset of 2,916,697 rows, there are **41,413 positive rows** spanning **20,849 unique positive addresses** (averaging ~1.99 address-day records per ransomware address).

### 2.2 Forward Temporal Holdout Split
In the temporal split, address-day records are partitioned chronologically. To prevent temporal lookahead leakage, all addresses observed during the training period (2011–2014) were strictly purged from the 2015 validation set (8,053 addresses purged) and from the 2016–2017 test set (9,668 addresses purged).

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

### 2.3 Temporal Positive Family Composition Before and After Purge
The distribution of positive ransomware families reveals near-total campaign turnover between training and testing periods:

| Cohort | Top Malware Families | Total Positive Rows | Total Positive Addrs | Key Observation |
| :--- | :--- | :--- | :--- | :--- |
| **Train (2011–2014)** | `montrealCryptoLocker` (9,313), `paduaCryptoWall` (9,157), `montrealNoobCrypt` (111) | 18,592 | 2,976 | 99.3% of positives belong to CryptoLocker and CryptoWall |
| **Val Pre-Purge (2015)** | `paduaCryptoWall` (3,233), `montrealNoobCrypt` (300), `montrealDMALocker` (73) | 3,701 | 503 | CryptoWall continues; early 2015 variants emerge |
| **Val Post-Purge (2015)** | `paduaCryptoWall` (3,232), `montrealNoobCrypt` (113), `montrealDMALocker` (73) | 3,471 | 489 | 230 rows / 14 addrs purged due to 2011–2014 overlap |
| **Test Pre-Purge (2016–2017)** | `princetonCerber` (9,223), `princetonLocky` (6,625), `montrealCryptXXX` (2,419), `montrealDMALockerv3` (354) | 19,117 | 17,410 | 95.5% of positives belong to Cerber, Locky, CryptXXX |
| **Test Post-Purge (2016–2017)** | `princetonCerber` (9,223), `princetonLocky` (6,625), `montrealCryptXXX` (2,419), `montrealDMALockerv3` (354) | 18,953 | 17,383 | 164 rows / 27 addrs purged; **0% overlap with train families** |

In the 2016–2017 test set, `montrealCryptoLocker` and `paduaCryptoWall` have completely disappeared. Over 96% of test instances belong to families (`princetonCerber`, `princetonLocky`, `montrealCryptXXX`) never seen during training, originating from a different academic research group (Princeton vs. Padua/Montreal).

### 2.4 5-Fold Stratified Group K-Fold Split
The dataset is partitioned into 5 non-overlapping folds grouped strictly by `address` using `StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=42)`. Zero address overlap exists between any train and validation split.

| Fold | Train Rows | Train Addresses | Train Pos Rows | Train Pos Addrs | Val Rows | Val Addresses | Val Pos Rows | Val Pos Addrs | Val Prevalence |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| Fold 1 | 2,333,448 | 2,104,877 | 32,897 | 16,642 | 583,249 | 526,218 | 8,516 | 4,207 | 1.4601% |
| Fold 2 | 2,333,303 | 2,104,876 | 33,630 | 16,746 | 583,394 | 526,219 | 7,783 | 4,103 | 1.3341% |
| Fold 3 | 2,333,273 | 2,104,875 | 33,079 | 16,669 | 583,424 | 526,220 | 8,334 | 4,180 | 1.4285% |
| Fold 4 | 2,332,739 | 2,104,875 | 32,536 | 16,648 | 583,958 | 526,220 | 8,877 | 4,201 | 1.5201% |
| Fold 5 | 2,334,025 | 2,104,877 | 33,510 | 16,691 | 582,672 | 526,218 | 7,903 | 4,158 | 1.3563% |

Notice that the sum of validation positive addresses across all 5 folds is exactly: $4,207 + 4,103 + 4,180 + 4,201 + 4,158 = \mathbf{20,849}$, precisely partitioning the dataset's unique positive addresses.

### 2.5 Leave-Family-Out Splits
In accordance with §A1.5, primary Leave-Family-Out evaluation was restricted to the 6 eligible malware families containing $\ge 100$ positive addresses. Each family's instances were evaluated against a shared held-out 20% sample of benign white addresses (522,000+ addresses, 575,000+ rows).

| Malware Family | Train Rows | Train Addrs | Train Pos Rows (Addrs) | Test Rows | Test Addrs | Test Pos Rows | Test Pos Addrs | Test Prevalence (Base Rate) |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `princetonCerber` | 2,332,455 | 2,099,869 | 32,190 (11,672) | 584,242 | 531,226 | 9,223 | **9,177** | 1.5786% |
| `princetonLocky` | 2,335,053 | 2,102,462 | 34,788 (14,265) | 581,644 | 528,633 | 6,625 | **6,584** | 1.1390% |
| `paduaCryptoWall` | 2,329,288 | 2,107,152 | 29,023 (18,955) | 587,409 | 523,943 | 12,390 | **1,894** | 2.1093% |
| `montrealCryptoLocker` | 2,332,363 | 2,107,537 | 32,098 (19,340) | 584,334 | 523,558 | 9,315 | **1,509** | 1.5941% |
| `montrealCryptXXX` | 2,339,259 | 2,107,692 | 38,994 (19,495) | 577,438 | 523,403 | 2,419 | **1,354** | 0.4189% |
| `montrealDMALockerv3` | 2,341,324 | 2,108,903 | 41,059 (20,706) | 575,373 | 522,192 | 354 | **143** | 0.0615% |

---

## 3. Primary Evaluation Results

### 3.1 Forward Temporal Holdout Split (Held-Out 2016–2017 Test Set)
All models were trained on 2011–2014, tuned on 2015 validation to select operational decision thresholds ($\tau^*, \tau_{80}$), and evaluated on the post-purge 2016–2017 test set (739,449 rows, 17,383 positive addresses, 2.563% prevalence). Confidence intervals were estimated via 1,000 address-cluster bootstrap iterations.

#### Primary Ranking & Discrimination Metrics with Effect Size (Lift)

| Model | PR-AUC (Point) | 95% Bootstrap CI | Lift over Base Rate | ROC-AUC (Point) | 95% Bootstrap CI | Brier Score (Uncalibrated) | 95% Bootstrap CI |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **`base_rate`** | **0.025631** | `[0.025171, 0.026068]` | **1.00x** | 0.500000 | `[0.500000, 0.500000]` | 0.025143 | `[0.024694, 0.025568]` |
| **`rule_looped`** | **0.025013** | `[0.024567, 0.025447]` | **0.98x** | 0.477193 | `[0.475486, 0.478953]` | 0.247171 | `[0.247126, 0.247213]` |
| **`rule_count`** | **0.025004** | `[0.024525, 0.025513]` | **0.98x** | 0.486532 | `[0.482752, 0.489986]` | 0.246943 | `[0.246851, 0.247036]` |
| **`rule_income`** | **0.028659** | `[0.028156, 0.029129]` | **1.12x** | 0.554195 | `[0.553433, 0.554924]` | 0.270287 | `[0.270160, 0.270439]` |
| **`logistic_regression`** | **0.024270** | `[0.023832, 0.024793]` | **0.95x** | 0.511259 | `[0.507425, 0.515152]` | 0.334465 | `[0.333969, 0.334919]` |
| **`decision_tree`** | **0.027834** | `[0.027347, 0.028346]` | **1.09x** | 0.548695 | `[0.545483, 0.552028]` | 0.278414 | `[0.278013, 0.278811]` |
| **`deep_mlp`** | **0.027201** | `[0.026655, 0.027722]` | **1.06x** | 0.566979 | `[0.563387, 0.570391]` | 0.038596 | `[0.038106, 0.039086]` |
| **`random_forest`** | **0.031364** | `[0.030737, 0.032066]` | **1.22x** | 0.612314 | `[0.609135, 0.615809]` | 0.229264 | `[0.228863, 0.229705]` |
| **`xgboost`** | **0.031801** | `[0.031136, 0.032530]` | **1.24x** | 0.614020 | `[0.610685, 0.617330]` | 0.260511 | `[0.260083, 0.261000]` |

#### Effect Size Analysis
On the temporal split, baseline prevalence is $\pi = 0.025631$. Single-feature rule `rule_income` provides a **1.12x lift** over base rate. Complex ensemble models provide minimal marginal advantage: `random_forest` achieves **1.22x lift** (+0.0057 PR-AUC over base rate; +0.0027 over `rule_income`) and `xgboost` achieves **1.24x lift** (+0.0062 PR-AUC over base rate; +0.0031 over `rule_income`). Neural Net (`deep_mlp`) achieves **1.06x lift**, falling below heuristic `rule_income`. The linear model (`logistic_regression`) experiences complete sign inversion, achieving **0.95x lift** (performing worse than the constant base-rate predictor).

#### Operational Threshold-Transfer Finding
Operational decision thresholds $\tau^*$ (maximizing $F_1$) and $\tau_{80}$ (targeting recall $\ge 80\%$) were selected strictly on 2015 validation data and evaluated on 2016–2017 test data. The retrospective test oracle threshold ($\tau_{\text{oracle}}$) is reported as a diagnostic.

| Model | Val $\tau^*$ | Test Precision | Test Recall | False-Alarm Share | Test $F_1$ | Trivial Flag-All $F_1$ | Oracle $\tau^*$ | Oracle Max $F_1$ | Threshold Transfer Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `base_rate` | 0.01 | 0.0256 | 1.0000 | 97.44% | **0.0500** | 0.0500 | 0.01 | **0.0500** | Above Flag-All |
| `rule_looped` | 0.01 | 0.0256 | 1.0000 | 97.44% | **0.0500** | 0.0500 | 0.01 | **0.0500** | Above Flag-All |
| `rule_count` | 0.01 | 0.0256 | 1.0000 | 97.44% | **0.0500** | 0.0500 | 0.01 | **0.0500** | Above Flag-All |
| `rule_income` | 0.32 | 0.0287 | 0.9967 | 97.13% | **0.0557** | 0.0500 | 0.32 | **0.0557** | Above Flag-All |
| `logistic_regression` | 0.32 | 0.0283 | 0.9643 | 97.17% | **0.0550** | 0.0500 | 0.43 | **0.0560** | Above Flag-All |
| `decision_tree` | 0.3 | 0.0309 | 0.9858 | 96.91% | **0.0599** | 0.0500 | 0.4 | **0.0609** | Above Flag-All |
| `deep_mlp` | 0.03 | 0.0187 | 0.1155 | 98.13% | **0.0322** | 0.0500 | 0.01 | **0.0622** | Below Flag-All |
| `random_forest` | 0.37 | 0.0336 | 0.8222 | 96.64% | **0.0645** | 0.0500 | 0.49 | **0.0684** | Above Flag-All |
| `xgboost` | 0.74 | 0.0301 | 0.0796 | 96.99% | **0.0437** | 0.0500 | 0.56 | **0.0686** | Below Flag-All |

> [!IMPORTANT]
> **Threshold Transfer Breakdown**: For **`xgboost`**, the validation-selected threshold ($\tau^* = 0.74$) reduces test-set recall to **7.96%**, Precision to **3.01%**, and False-Alarm Share to **96.99%** (yielding test $F_1 = 0.0437$, strictly below the trivial flag-everything rule $F_1 = 0.04998$). For **`deep_mlp`**, the validated threshold ($\tau^* = 0.03$) reduces recall to **11.55%**, Precision to **1.87%**, and False-Alarm Share to **98.13%** ($F_1 = 0.0322$). When thresholds are selected with test oracle knowledge, XGBoost reaches $F_1 = 0.0686$ (recall 58.03%, precision 3.65%, false-alarm share 96.35%) and Deep MLP reaches $F_1 = 0.0622$ (recall 71.75%, precision 3.25%, false-alarm share 96.75%), confirming that while ranking signal exists, it cannot be operationalized using static historical thresholds.

#### Temporal Breakdown: 2016 vs. 2017 Cohorts (Lift Comparison)

Because PR-AUC is unnormalized and mathematically bounded below by the evaluation set's base rate, comparing raw PR-AUC across cohorts with differing prevalence is statistically invalid:
- **2016 Test Cohort**: 372,784 rows, 15,478 positive rows (14,062 positive addresses), base rate $\pi = 0.041520$ (4.152%)
- **2017 Test Cohort**: 366,665 rows, 3,475 positive rows (3,328 positive addresses), base rate $\pi = 0.009477$ (0.948%)
Prevalence in 2017 is 77.2% lower than in 2016. When evaluating model discriminative quality across time, the meaningful metric is **lift over that year's base rate** ($\text{Lift} = \text{PR-AUC} / \pi$):

| Model | 2016 PR-AUC | 2016 Base Rate | 2016 Lift | 2016 ROC-AUC | 2017 PR-AUC | 2017 Base Rate | 2017 Lift | 2017 ROC-AUC |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `base_rate` | 0.041520 | 0.041520 | **1.00x** | 0.500000 | 0.009477 | 0.009477 | **1.00x** | 0.500000 |
| `rule_looped` | 0.040299 | 0.041520 | **0.97x** | 0.465351 | 0.009328 | 0.009477 | **0.98x** | 0.488621 |
| `rule_count` | 0.039897 | 0.041520 | **0.96x** | 0.477326 | 0.008882 | 0.009477 | **0.94x** | 0.458760 |
| `rule_income` | 0.046321 | 0.041520 | **1.12x** | 0.554049 | 0.010604 | 0.009477 | **1.12x** | 0.553596 |
| `logistic_regression` | 0.039419 | 0.041520 | **0.95x** | 0.509154 | 0.009957 | 0.009477 | **1.05x** | 0.551925 |
| `decision_tree` | 0.043910 | 0.041520 | **1.06x** | 0.536520 | 0.011474 | 0.009477 | **1.21x** | 0.583691 |
| `deep_mlp` | 0.045163 | 0.041520 | **1.09x** | 0.572741 | 0.009883 | 0.009477 | **1.04x** | 0.563677 |
| `random_forest` | 0.050236 | 0.041520 | **1.21x** | 0.609618 | 0.011870 | 0.009477 | **1.25x** | 0.624010 |
| `xgboost` | 0.052345 | 0.041520 | **1.26x** | 0.616570 | 0.011072 | 0.009477 | **1.17x** | 0.604520 |

When evaluated as lift over each cohort's respective base rate, model discrimination is stable across both years: `rule_income` provides exactly 1.12x lift in both 2016 and 2017; `random_forest` achieves 1.21x lift in 2016 and 1.25x in 2017; `xgboost` achieves 1.26x in 2016 and 1.17x in 2017; and `deep_mlp` achieves 1.09x in 2016 and 1.04x in 2017. The apparent drop in raw PR-AUC between 2016 and 2017 is mathematically driven by the 77.2% reduction in positive class prevalence, rather than algorithmic degradation.

#### Multi-Seed Stability for Stochastic Models (Seeds 42, 43, 44)
In accordance with §A1.4, stochastic models were evaluated across three training random seeds on the temporal split to measure algorithmic variance:

| Model | Seed 42 PR-AUC | Seed 43 PR-AUC | Seed 44 PR-AUC | Mean PR-AUC | Min PR-AUC | Max PR-AUC | Spread ($\Delta$) |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `random_forest` | 0.031364 | 0.031074 | 0.031286 | 0.031241 | 0.031074 | 0.031364 | **0.000290** |
| `xgboost` | 0.031801 | 0.031269 | 0.031581 | 0.031550 | 0.031269 | 0.031801 | **0.000532** |
| `deep_mlp` | 0.027201 | 0.027744 | 0.027721 | 0.027556 | 0.027201 | 0.027744 | **0.000544** |

All three models display tight seed convergence (spread $\le 0.00055$), confirming that random initialization variance is negligible compared to domain shift.

---

### 3.2 5-Fold Stratified Group K-Fold Cross-Validation
Evaluated across 5 folds grouped strictly by address (seed 42). Metrics are computed on pooled out-of-fold (OOF) predictions (2,916,697 rows, 20,849 positive addresses [41,413 positive rows], 1.420% natural prevalence). Confidence intervals were derived from 1,000 address-cluster bootstrap draws on the pooled OOF predictions.

| Model | Pooled OOF PR-AUC | 95% Bootstrap CI | Lift over Base Rate | Pooled OOF ROC-AUC | 95% Bootstrap CI | Pooled OOF Brier | Optimistic $\tau^*$ | Optimistic $F_1$ |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **`base_rate`** | **0.013749** | `[0.013077, 0.014490]` | **0.97x** | 0.486399 | `[0.473895, 0.498852]` | 0.013997 | 0.01 | *0.0280* |
| **`rule_looped`** | **0.015085** | `[0.014165, 0.016063]` | **1.06x** | 0.524654 | `[0.512518, 0.537193]` | 0.248943 | 0.51 | *0.0293* |
| **`rule_count`** | **0.015205** | `[0.014313, 0.016174]` | **1.07x** | 0.527040 | `[0.519650, 0.535317]` | 0.249261 | 0.51 | *0.0300* |
| **`rule_income`** | **0.018053** | `[0.017237, 0.018951]` | **1.27x** | 0.597403 | `[0.585303, 0.609440]` | 0.239927 | 0.33 | *0.0366* |
| **`logistic_regression`** | **0.021740** | `[0.020335, 0.023356]` | **1.53x** | 0.657238 | `[0.648354, 0.664264]` | 0.234137 | 0.57 | *0.0430* |
| **`decision_tree`** | **0.033895** | `[0.032324, 0.035976]` | **2.39x** | 0.731158 | `[0.722452, 0.738378]` | 0.217367 | 0.74 | *0.0771* |
| **`deep_mlp`** | **0.070721** | `[0.066984, 0.075263]` | **4.98x** | 0.796729 | `[0.788640, 0.803819]` | 0.013716 | 0.08 | *0.1454* |
| **`random_forest`** | **0.122071** | `[0.116926, 0.127069]` | **8.60x** | 0.824678 | `[0.814881, 0.832779]` | 0.159344 | 0.80 | *0.1993* |
| **`xgboost`** | **0.121859** | `[0.116774, 0.126916]` | **8.58x** | 0.831906 | `[0.822776, 0.839553]` | 0.167273 | 0.84 | *0.1989* |

> [!NOTE]
> **Per-Fold Cross-Validation Metrics Note**: Individual per-fold PR-AUC and ROC-AUC metrics were not stored in the evaluation checkpoints. In accordance with EVAL_PROTOCOL §A1.1 and scikit-learn standard practice for imbalanced group cross-validation, predictions were pooled across all 5 folds to evaluate unified out-of-fold discrimination and compute 1,000 address-cluster bootstrap draws on the full 2,916,697-row partition.

#### Grouped CV Effect Size Analysis
In Grouped CV, `logistic_regression` achieves **1.53x lift** (PR-AUC 0.0217), `decision_tree` achieves **2.39x lift** (PR-AUC 0.0339), `deep_mlp` achieves **4.98x lift** (PR-AUC 0.0707), and tree ensembles (`random_forest`, `xgboost`) achieve **8.58x–8.60x lift** (PR-AUC ~0.122).

---

### 3.3 Leave-Family-Out Evaluation
Evaluated across the 6 eligible malware families ($\ge 100$ positive addresses) paired with the shared 20% held-out white address cohort (522,000+ addresses, 575,000+ rows). Confidence intervals were computed via 1,000 address-cluster bootstrap draws.

#### Leave-Family-Out Cross-Family Summary Table

| Malware Family | Base Rate | Pos Addrs | Pos Rows | Model | PR-AUC (Point) | 95% Bootstrap CI | Lift over Base Rate | ROC-AUC |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `princetonCerber` | 1.579% | 9,177 | 9,223 | `base_rate` | 0.015786 | `[0.015456, 0.016089]` | **1.00x** | 0.5000 |
| `princetonCerber` | 1.579% | 9,177 | 9,223 | `rule_looped` | 0.016283 | `[0.015949, 0.016600]` | **1.03x** | 0.5155 |
| `princetonCerber` | 1.579% | 9,177 | 9,223 | `rule_count` | 0.015833 | `[0.015498, 0.016148]` | **1.00x** | 0.5015 |
| `princetonCerber` | 1.579% | 9,177 | 9,223 | `rule_income` | 0.022243 | `[0.021778, 0.022667]` | **1.41x** | 0.6474 |
| `princetonCerber` | 1.579% | 9,177 | 9,223 | `logistic_regression` | 0.017318 | `[0.016916, 0.017710]` | **1.10x** | 0.5838 |
| `princetonCerber` | 1.579% | 9,177 | 9,223 | `xgboost` | 0.019574 | `[0.019074, 0.020067]` | **1.24x** | 0.6153 |
| `princetonLocky` | 1.139% | 6,584 | 6,625 | `base_rate` | 0.011390 | `[0.011117, 0.011667]` | **1.00x** | 0.5000 |
| `princetonLocky` | 1.139% | 6,584 | 6,625 | `rule_looped` | 0.011652 | `[0.011373, 0.011938]` | **1.02x** | 0.5113 |
| `princetonLocky` | 1.139% | 6,584 | 6,625 | `rule_count` | 0.011228 | `[0.010961, 0.011507]` | **0.99x** | 0.4927 |
| `princetonLocky` | 1.139% | 6,584 | 6,625 | `rule_income` | 0.016459 | `[0.016069, 0.016882]` | **1.45x** | 0.6525 |
| `princetonLocky` | 1.139% | 6,584 | 6,625 | `logistic_regression` | 0.011225 | `[0.010938, 0.011553]` | **0.99x** | 0.5390 |
| `princetonLocky` | 1.139% | 6,584 | 6,625 | `xgboost` | 0.029971 | `[0.028968, 0.031096]` | **2.63x** | 0.7706 |
| `paduaCryptoWall` | 2.109% | 1,894 | 12,390 | `base_rate` | 0.021093 | `[0.019250, 0.023020]` | **1.00x** | 0.5000 |
| `paduaCryptoWall` | 2.109% | 1,894 | 12,390 | `rule_looped` | 0.021243 | `[0.019430, 0.023186]` | **1.01x** | 0.5036 |
| `paduaCryptoWall` | 2.109% | 1,894 | 12,390 | `rule_count` | 0.021028 | `[0.019202, 0.022949]` | **1.00x** | 0.4984 |
| `paduaCryptoWall` | 2.109% | 1,894 | 12,390 | `rule_income` | 0.024248 | `[0.022165, 0.026368]` | **1.15x** | 0.5637 |
| `paduaCryptoWall` | 2.109% | 1,894 | 12,390 | `logistic_regression` | 0.024974 | `[0.021880, 0.030187]` | **1.18x** | 0.5740 |
| `paduaCryptoWall` | 2.109% | 1,894 | 12,390 | `xgboost` | 0.036617 | `[0.032599, 0.041574]` | **1.74x** | 0.6900 |
| `montrealCryptoLocker` | 1.594% | 1,509 | 9,315 | `base_rate` | 0.015941 | `[0.013418, 0.019040]` | **1.00x** | 0.5000 |
| `montrealCryptoLocker` | 1.594% | 1,509 | 9,315 | `rule_looped` | 0.016311 | `[0.013729, 0.019424]` | **1.02x** | 0.5115 |
| `montrealCryptoLocker` | 1.594% | 1,509 | 9,315 | `rule_count` | 0.017382 | `[0.014676, 0.020604]` | **1.09x** | 0.5411 |
| `montrealCryptoLocker` | 1.594% | 1,509 | 9,315 | `rule_income` | 0.016651 | `[0.014259, 0.019502]` | **1.04x** | 0.5212 |
| `montrealCryptoLocker` | 1.594% | 1,509 | 9,315 | `logistic_regression` | 0.021426 | `[0.018383, 0.025384]` | **1.34x** | 0.6039 |
| `montrealCryptoLocker` | 1.594% | 1,509 | 9,315 | `xgboost` | 0.036298 | `[0.031562, 0.042100]` | **2.28x** | 0.6943 |
| `montrealCryptXXX` | 0.419% | 1,354 | 2,419 | `base_rate` | 0.004189 | `[0.003923, 0.004451]` | **1.00x** | 0.5000 |
| `montrealCryptXXX` | 0.419% | 1,354 | 2,419 | `rule_looped` | 0.004323 | `[0.004042, 0.004595]` | **1.03x** | 0.5156 |
| `montrealCryptXXX` | 0.419% | 1,354 | 2,419 | `rule_count` | 0.004203 | `[0.003933, 0.004461]` | **1.00x** | 0.5017 |
| `montrealCryptXXX` | 0.419% | 1,354 | 2,419 | `rule_income` | 0.006595 | `[0.006183, 0.006994]` | **1.57x** | 0.6827 |
| `montrealCryptXXX` | 0.419% | 1,354 | 2,419 | `logistic_regression` | 0.005866 | `[0.005469, 0.006339]` | **1.40x** | 0.6494 |
| `montrealCryptXXX` | 0.419% | 1,354 | 2,419 | `xgboost` | 0.007923 | `[0.007387, 0.008469]` | **1.89x** | 0.7503 |
| `montrealDMALockerv3` | 0.062% | 143 | 354 | `base_rate` | 0.000615 | `[0.000386, 0.000925]` | **1.00x** | 0.5000 |
| `montrealDMALockerv3` | 0.062% | 143 | 354 | `rule_looped` | 0.000628 | `[0.000395, 0.000945]` | **1.02x** | 0.5104 |
| `montrealDMALockerv3` | 0.062% | 143 | 354 | `rule_count` | 0.000655 | `[0.000425, 0.000959]` | **1.06x** | 0.5296 |
| `montrealDMALockerv3` | 0.062% | 143 | 354 | `rule_income` | 0.000579 | `[0.000357, 0.000878]` | **0.94x** | 0.4671 |
| `montrealDMALockerv3` | 0.062% | 143 | 354 | `logistic_regression` | 0.000557 | `[0.000349, 0.000852]` | **0.91x** | 0.4915 |
| `montrealDMALockerv3` | 0.062% | 143 | 354 | `xgboost` | 0.003577 | `[0.000967, 0.009108]` | **5.81x** | 0.7246 |

#### Detailed Per-Family Breakdown

##### Family: `princetonCerber` (Test Positives: 9,177 Addrs [9,223 Rows], Base Rate: 1.5786%)

| Model | PR-AUC (Point) | PR-AUC 95% Bootstrap CI | Lift over Base Rate | ROC-AUC | Brier Score | Test Recall (at $\tau=0.5$) | Test Precision | Test $F_1$ |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `base_rate` | **0.015786** | `[0.015456, 0.016089]` | **1.00x** | 0.5000 | 0.0155 | 0.0000 | 0.0000 | 0.0000 |
| `rule_looped` | **0.016283** | `[0.015949, 0.016600]` | **1.03x** | 0.5155 | 0.2491 | 0.9904 | 0.0163 | 0.0320 |
| `rule_count` | **0.015833** | `[0.015498, 0.016148]` | **1.00x** | 0.5015 | 0.2494 | 0.9629 | 0.0158 | 0.0312 |
| `rule_income` | **0.022243** | `[0.021778, 0.022667]` | **1.41x** | 0.6474 | 0.2432 | 0.9989 | 0.0223 | 0.0435 |
| `logistic_regression` | **0.017318** | `[0.016916, 0.017710]` | **1.10x** | 0.5838 | 0.2314 | 0.5855 | 0.0213 | 0.0410 |
| `xgboost` | **0.019574** | `[0.019074, 0.020067]` | **1.24x** | 0.6153 | 0.1676 | 0.2805 | 0.0194 | 0.0362 |

##### Family: `princetonLocky` (Test Positives: 6,584 Addrs [6,625 Rows], Base Rate: 1.1390%)

| Model | PR-AUC (Point) | PR-AUC 95% Bootstrap CI | Lift over Base Rate | ROC-AUC | Brier Score | Test Recall (at $\tau=0.5$) | Test Precision | Test $F_1$ |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `base_rate` | **0.011390** | `[0.011117, 0.011667]` | **1.00x** | 0.5000 | 0.0113 | 0.0000 | 0.0000 | 0.0000 |
| `rule_looped` | **0.011652** | `[0.011373, 0.011938]` | **1.02x** | 0.5113 | 0.2491 | 0.9820 | 0.0117 | 0.0230 |
| `rule_count` | **0.011228** | `[0.010961, 0.011507]` | **0.99x** | 0.4927 | 0.2493 | 0.9428 | 0.0112 | 0.0222 |
| `rule_income` | **0.016459** | `[0.016069, 0.016882]` | **1.45x** | 0.6525 | 0.2412 | 0.9342 | 0.0168 | 0.0330 |
| `logistic_regression` | **0.011225** | `[0.010938, 0.011553]` | **0.99x** | 0.5390 | 0.2310 | 0.4248 | 0.0111 | 0.0217 |
| `xgboost` | **0.029971** | `[0.028968, 0.031096]` | **2.63x** | 0.7706 | 0.1724 | 0.6392 | 0.0278 | 0.0533 |

##### Family: `paduaCryptoWall` (Test Positives: 1,894 Addrs [12,390 Rows], Base Rate: 2.1093%)

| Model | PR-AUC (Point) | PR-AUC 95% Bootstrap CI | Lift over Base Rate | ROC-AUC | Brier Score | Test Recall (at $\tau=0.5$) | Test Precision | Test $F_1$ |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `base_rate` | **0.021093** | `[0.019250, 0.023020]` | **1.00x** | 0.5000 | 0.0207 | 0.0000 | 0.0000 | 0.0000 |
| `rule_looped` | **0.021243** | `[0.019430, 0.023186]` | **1.01x** | 0.5036 | 0.2480 | 0.9081 | 0.0213 | 0.0415 |
| `rule_count` | **0.021028** | `[0.019202, 0.022949]` | **1.00x** | 0.4984 | 0.2485 | 0.6931 | 0.0210 | 0.0408 |
| `rule_income` | **0.024248** | `[0.022165, 0.026368]` | **1.15x** | 0.5637 | 0.2378 | 0.7535 | 0.0253 | 0.0489 |
| `logistic_regression` | **0.024974** | `[0.021880, 0.030187]` | **1.18x** | 0.5740 | 0.2329 | 0.5349 | 0.0251 | 0.0480 |
| `xgboost` | **0.036617** | `[0.032599, 0.041574]` | **1.74x** | 0.6900 | 0.1491 | 0.3329 | 0.0374 | 0.0672 |

##### Family: `montrealCryptoLocker` (Test Positives: 1,509 Addrs [9,315 Rows], Base Rate: 1.5941%)

| Model | PR-AUC (Point) | PR-AUC 95% Bootstrap CI | Lift over Base Rate | ROC-AUC | Brier Score | Test Recall (at $\tau=0.5$) | Test Precision | Test $F_1$ |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `base_rate` | **0.015941** | `[0.013418, 0.019040]` | **1.00x** | 0.5000 | 0.0157 | 0.0000 | 0.0000 | 0.0000 |
| `rule_looped` | **0.016311** | `[0.013729, 0.019424]` | **1.02x** | 0.5115 | 0.2491 | 0.9824 | 0.0163 | 0.0321 |
| `rule_count` | **0.017382** | `[0.014676, 0.020604]` | **1.09x** | 0.5411 | 0.2495 | 0.7637 | 0.0178 | 0.0348 |
| `rule_income` | **0.016651** | `[0.014259, 0.019502]` | **1.04x** | 0.5212 | 0.2371 | 0.6703 | 0.0170 | 0.0332 |
| `logistic_regression` | **0.021426** | `[0.018383, 0.025384]` | **1.34x** | 0.6039 | 0.2334 | 0.6432 | 0.0209 | 0.0405 |
| `xgboost` | **0.036298** | `[0.031562, 0.042100]` | **2.28x** | 0.6943 | 0.1559 | 0.4413 | 0.0354 | 0.0656 |

##### Family: `montrealCryptXXX` (Test Positives: 1,354 Addrs [2,419 Rows], Base Rate: 0.4189%)

| Model | PR-AUC (Point) | PR-AUC 95% Bootstrap CI | Lift over Base Rate | ROC-AUC | Brier Score | Test Recall (at $\tau=0.5$) | Test Precision | Test $F_1$ |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `base_rate` | **0.004189** | `[0.003923, 0.004451]` | **1.00x** | 0.5000 | 0.0043 | 0.0000 | 0.0000 | 0.0000 |
| `rule_looped` | **0.004323** | `[0.004042, 0.004595]` | **1.03x** | 0.5156 | 0.2491 | 0.9905 | 0.0043 | 0.0086 |
| `rule_count` | **0.004203** | `[0.003933, 0.004461]` | **1.00x** | 0.5017 | 0.2495 | 0.9624 | 0.0042 | 0.0084 |
| `rule_income` | **0.006595** | `[0.006183, 0.006994]` | **1.57x** | 0.6827 | 0.2406 | 0.9934 | 0.0066 | 0.0131 |
| `logistic_regression` | **0.005866** | `[0.005469, 0.006339]` | **1.40x** | 0.6494 | 0.2344 | 0.6875 | 0.0062 | 0.0123 |
| `xgboost` | **0.007923** | `[0.007387, 0.008469]` | **1.89x** | 0.7503 | 0.1714 | 0.5486 | 0.0097 | 0.0191 |

##### Family: `montrealDMALockerv3` (Test Positives: 143 Addrs [354 Rows], Base Rate: 0.0615%)

| Model | PR-AUC (Point) | PR-AUC 95% Bootstrap CI | Lift over Base Rate | ROC-AUC | Brier Score | Test Recall (at $\tau=0.5$) | Test Precision | Test $F_1$ |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `base_rate` | **0.000615** | `[0.000386, 0.000925]` | **1.00x** | 0.5000 | 0.0009 | 0.0000 | 0.0000 | 0.0000 |
| `rule_looped` | **0.000628** | `[0.000395, 0.000945]` | **1.02x** | 0.5104 | 0.2491 | 0.9802 | 0.0006 | 0.0013 |
| `rule_count` | **0.000655** | `[0.000425, 0.000959]` | **1.06x** | 0.5296 | 0.2492 | 0.7599 | 0.0007 | 0.0013 |
| `rule_income` | **0.000579** | `[0.000357, 0.000878]` | **0.94x** | 0.4671 | 0.2398 | 0.5621 | 0.0006 | 0.0011 |
| `logistic_regression` | **0.000557** | `[0.000349, 0.000852]` | **0.91x** | 0.4915 | 0.2344 | 0.4068 | 0.0005 | 0.0011 |
| `xgboost` | **0.003577** | `[0.000967, 0.009108]` | **5.81x** | 0.7246 | 0.1679 | 0.5254 | 0.0014 | 0.0029 |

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
| **`deep_mlp`** | 0.026655 | 0.029129 | -0.002474 | **FAIL** (Lower CI bound overlaps baseline) |
| **`random_forest`** | 0.030737 | 0.029129 | **+0.001608** | **PASS** (Strictly exceeds best baseline) |
| **`xgboost`** | 0.031136 | 0.029129 | **+0.002007** | **PASS** (Strictly exceeds best baseline) |

### 4.2 5-Fold Grouped Cross-Validation Decision Gate
- **Baselines Evaluated**: `base_rate`, `rule_looped`, `rule_count`, `rule_income`, `logistic_regression`
- **Best Baseline**: **`logistic_regression`** with PR-AUC 95% CI upper bound $\text{CI}_{\text{high}} = \mathbf{0.023356}$ (mean 0.021757)

| Candidate Model | $\text{CI}_{\text{low}}(\text{Candidate})$ | $\text{CI}_{\text{high}}(\text{Best Baseline})$ | Margin ($\Delta$) | Grouped CV Outperformance Verdict |
| :--- | :--- | :--- | :--- | :--- |
| **`decision_tree`** | 0.032324 | 0.023356 | **+0.008967** | **PASS** (Strictly exceeds best baseline) |
| **`deep_mlp`** | 0.066984 | 0.023356 | **+0.043628** | **PASS** (Strictly exceeds best baseline) |
| **`random_forest`** | 0.116926 | 0.023356 | **+0.093569** | **PASS** (Strictly exceeds best baseline) |
| **`xgboost`** | 0.116774 | 0.023356 | **+0.093417** | **PASS** (Strictly exceeds best baseline) |

### 4.3 Overall Pre-Registered Designations & Honest Scientific Interpretation

| Candidate Model | Temporal Verdict | Grouped CV Verdict | Final Protocol Designation |
| :--- | :--- | :--- | :--- |
| **`decision_tree`** | FAIL | PASS | **Split-specific improvement; fails cross-regime superiority criterion. Generalization not established.** |
| **`deep_mlp`** | FAIL | PASS | **Split-specific improvement; fails cross-regime superiority criterion. Generalization not established.** |
| **`random_forest`** | PASS | PASS | **Better overall (passes both Temporal and Grouped CV)** |
| **`xgboost`** | PASS | PASS | **Better overall (passes both Temporal and Grouped CV)** |

> [!CAUTION]
> **Honest Scientific Interpretation & Operational Metrics**:
> 1. **Confidence Interval Statement Only**: The designation 'Better overall' for Random Forest and XGBoost is strictly a formal mathematical property of non-overlapping 95% bootstrap confidence intervals on test PR-AUC. It does NOT mean the models are 'effective', 'accurate', or capable of reliable autonomous ransomware detection.
> 2. **Small Temporal Margin**: The absolute performance gain on temporal holdout is very small: XGBoost achieves PR-AUC **0.0318 vs. 0.0256 base rate** (+0.0062 absolute margin above base rate, +0.0031 above single-feature income heuristic).
> 3. **Operational Threshold Numbers (Validated vs Oracle)**:
>    - **Random Forest**: At validated $\tau^* = 0.37$: Precision = **3.36%**, Recall = **82.22%**, False-Alarm Share = **96.64%** ($F_1 = 0.0645$). At oracle $\tau_{\text{oracle}} = 0.49$: Precision = **3.61%**, Recall = **64.38%**, False-Alarm Share = **96.39%** ($F_1 = 0.0684$).
>    - **XGBoost**: At validated $\tau^* = 0.74$: Precision = **3.01%**, Recall = **7.96%**, False-Alarm Share = **96.99%** ($F_1 = 0.0437$, below flag-everything). At oracle $\tau_{\text{oracle}} = 0.56$: Precision = **3.65%**, Recall = **58.03%**, False-Alarm Share = **96.35%** ($F_1 = 0.0686$).
>    - **Deep MLP**: At validated $\tau^* = 0.03$: Precision = **1.87%**, Recall = **11.55%**, False-Alarm Share = **98.13%** ($F_1 = 0.0322$, below flag-everything). At oracle $\tau_{\text{oracle}} = 0.01$: Precision = **3.25%**, Recall = **71.75%**, False-Alarm Share = **96.75%** ($F_1 = 0.0622$).
> 4. **Sampling Uncertainty Only**: All reported bootstrap confidence intervals reflect evaluation sampling variability only across address clusters within the test set. They do not capture training sample variance, seed variance, or temporal distribution shift.

---

## 5. Technical Explanations of Baseline Artifacts

### 5.1 Base Rate Grouped CV Pooling Artifact (ROC-AUC 0.4864 / PR-AUC 0.01375)
In Grouped CV, `base_rate` predicts a constant $\pi_{\text{train}, k}$ for each fold $k$. Within each fold, ROC-AUC is exactly $0.5$ and PR-AUC equals that fold's prevalence. However, when pooling all 2.9M out-of-fold predictions into a single array, the pooled ROC-AUC dips to **0.4864** and PR-AUC to **0.01375** (below global prevalence 0.01420).

**Root Cause Verification**: Because total positive addresses (20,849) are partitioned across folds, a fold with an above-average validation positive rate necessarily has a below-average training positive rate. Consequently:
- Fold 4 had the highest validation prevalence ($1.520\%$) but the lowest training prevalence ($1.395\%$), assigning its validation samples the lowest predicted constant.
- Fold 2 had the lowest validation prevalence ($1.334\%$) but the highest training prevalence ($1.441\%$), assigning its validation samples the highest predicted constant.
When pooled, the 5 constant score levels create a slight inverse ranking across folds, mathematically causing the pooled ROC-AUC to dip below 0.5.

### 5.2 Rule Looped Temporal Sign Inversion (ROC-AUC 0.4772)
On the temporal split, `rule_looped` achieves ROC-AUC **0.4772** (< 0.50), performing worse than chance.

**Observed Data Relationship (Descriptive Only)**:
- On 2011–2014 training data: 16.92% of ransomware address-day records had `looped > 0` vs. 13.65% of benign records. The decision stump learned threshold `looped > 0.5` with positive direction (`>`), assigning higher risk to records with loops.
- On 2016–2017 test data: Only **5.30%** of ransomware address-day records had `looped > 0`, whereas **10.09%** of benign records had `looped > 0`.
Benign white address-day records in 2016–2017 looped nearly twice as often as ransomware records. Because the model learned higher risk for `looped > 0.5`, it systematically assigned higher risk scores to benign records in 2016–2017, inverting the discriminator.

### 5.3 Brier Score Comparability Note (§A3.4)
For models trained with `class_weight='balanced'` or subsampling without post-hoc probability calibration, predicted scores are uncalibrated ranking scores centered near $0.5$ rather than calibrated posterior probabilities matching natural prevalence ($~0.025$). Consequently, uncalibrated models have higher Brier scores (~0.16–0.33) than a constant prevalence predictor ($BS \approx 0.025$). **Brier scores across uncalibrated models cannot be compared with base-rate Brier or across weighting schemes.**

---

## 6. Operational Interruption, Recovery & Thermal History

### 6.1 Phase 1 Execution Timeline
- **Run 1 (`artifacts/eval_full_clean`)**: Started 2026-10-13 02:10:17 EDT. Machine experienced an unclean power event / reboot between 05:34:51 and 11:14:10 EDT (0 OOM events in journal). Completed 8 temporal checkpoints strictly preserved.
- **Phase 1 Segment 1 (`artifacts/eval_full_phase1`)**: Launched 2026-10-13 14:37:42 EDT under PID 104654 with `systemd-inhibit`. Stopped at 15:43:24 EDT after 14 checkpoints due to parent tool session disconnect (SIGHUP on foreground `pts/1`). Active compute time: **65m 42s (3,942 s)**.
- **Phase 1 Segment 2**: Resumed 2026-10-14 14:41:46 EDT under PID 87972 via `systemd-inhibit`. Skipped all 14 checkpoints, finished all 53 units at 14:54:46 EDT. Active compute time: **13m 00s (780 s)**.
- **Total Phase 1 Active Compute Time**: **78m 42s (4,722 s / 1.312 hours)** (well below the 2.30h stop rule). Thermal max: 89°C.

### 6.2 Phase 2 Execution Timeline
- **Launch**: 2026-10-14 16:11:28 EDT under PID 132805 with `systemd-inhibit` and operational parameter `threads=1`.
- **Thermal Event & Pause**: Initial startup spiked package temperature to +97°C. Paused immediately via `kill -STOP 132805` at 16:11:56 EDT, allowed to cool to +64°C, resumed via `kill -CONT 132805` at 16:12:24 EDT (28-second pause).
- **Temporal Completion**: 16:43:41 EDT (32m 13s).
- **Grouped CV Completion**: 18:23:45 EDT (95m 08s).
- **Total Phase 2 Active Compute Time**: **7,937 seconds (2.20 hours)** (well below the 2.34h / 8,421.6s stop rule).
- **Model Immutability Check**: All 14 files in `exported_models/` confirmed byte-for-byte identical.

### 6.3 Partition Hash Verification
- **5-Fold Stratified Group K-Fold Partition Hash**: SHA-256 of int32 array:
  `7e3e38598a6b06e32436ef248578db5a186538126c347f1cb6ce343ec3bdbaa8`
- Determinism verified by test `tests/test_training.py::test_same_seed_reproducibility`.

---

## 7. Critical Scientific Analysis: What These Numbers Do Not Show

1. **Minimal Absolute Real-World Utility (The 97% False Alarm Reality)**: Although Random Forest and XGBoost statistically outperform `rule_income`, their absolute test PR-AUC is **0.0318 vs. 0.0256 base rate**. Over 96% of address-day records flagged at operational decision thresholds are false alarms.
2. **The Illusion of Cross-Validation Performance**: In Grouped CV, models achieve PR-AUCs exceeding **0.122** and ROC-AUCs exceeding **0.82**. However, cross-validation pools address-day records across all years, allowing models to recognize contemporary cashout patterns from the same active malware campaigns across distinct addresses. When forced to generalize to unobserved future campaigns, this apparent advantage drops to PR-AUC ~0.0318.
3. **Institutional Labeling Shifts vs. True Behavioral Signatures**: As documented in §2.3, 2011–2014 training positives derive almost entirely from Padua (`CryptoWall`) and Montreal (`CryptoLocker`), whereas 2016–2017 test positives derive from Princeton (`Cerber`, `Locky`). The models may simply be detecting the idiosyncratic clustering artifacts of the Padua/Montreal scraping pipelines rather than invariant ransomware behavior.
4. **Severe Temporal Non-Stationarity & Threshold Invalidation**: Setting decision thresholds on 2015 validation data proved catastrophic: XGBoost's $\tau^*$ threshold reduced test recall to **7.96%** with false-alarm share of **96.99%** (F1 0.0437, below the trivial flag-everything rule of 0.04998). Static decision thresholds in cryptocurrency environments degrade rapidly.
5. **Absence of True Graph Topology and Peel-Chain Tracking**: The tabular features in BitcoinHeist represent simple 24-hour summary heuristics extracted from an address's immediate transaction tree. They contain **zero temporal graph topology, zero multi-hop peel chain dynamics, and zero address clustering graph representations**.

---
*Report generated automatically from Phase 1 and Phase 2 manifests under docs/EVAL_PROTOCOL_engine_w.md.*
