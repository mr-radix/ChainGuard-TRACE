# Model Card: ChainGuard Engine W (Bitcoin Ransomware Address Risk Scoring)

> **Document Status**: Production Model Card · Research Baseline  
> **Protocol Reference**: `docs/EVAL_PROTOCOL_engine_w.md` (Amendments 1–6)  
> **Evaluation Report**: `docs/EVAL_REPORT_engine_w.md`  
> **Artifact Manifests**: `artifacts/eval_full_phase1/manifest.json`, `artifacts/eval_full_phase2/manifest.json`  
> **Authoring Date**: 2026-10-16

---

## 1. Model Details

### 1.1 Overview
- **Model Name**: ChainGuard Engine W (Tabular Model Spectrum: `base_rate`, `rule_looped`, `rule_count`, `rule_income`, `logistic_regression`, `decision_tree`, `deep_mlp`, `random_forest`, `xgboost`)
- **Primary Operational Candidates**: `random_forest` (100 trees, `max_depth=12`), `xgboost` (100 estimators, `max_depth=6`), `deep_mlp` (MLPClassifier 100x50, ReLU, Adam)
- **Model Type**: Supervised binary risk scoring over tabular cryptocurrency address summary statistics.
- **Repository Version**: Git commit `c985aa3a79c9b3ac5c902f5f1c3ba9269cee651c`
- **Pinned Runtime Environment**: Python 3.12.14, scikit-learn 1.5.2, xgboost 2.1.3, numpy 2.1.3, pandas 2.2.3

### 1.2 Intended Use
- **Intended Domain**: **Research and benchmarking use only.** Provides an empirically grounded baseline for comparing cryptocurrency address heuristics and machine learning algorithms on academic benchmark datasets.
- **Not Intended for Operational Deployment**: These models are **not suitable for autonomous ransomware detection, transaction blocking, real-time alert generation, or automated Suspicious Activity Report (SAR) filing**. At validated decision thresholds, false-alarm share exceeds 96% (e.g., Random Forest: 96.64% false alarms, precision 3.36%, recall 82.22%; XGBoost: 96.99% false alarms, precision 3.01%, recall 7.96%).
- **Human-in-the-Loop Requirement**: If used as a secondary signal by risk analysts, scores must only serve as weak exploratory prioritization cues and must be independently corroborated by on-chain peel-chain tracing, clustering heuristics, and threat intelligence.

### 1.3 Out-of-Scope Uses
- Automated blocking, freezing, or refusal of user transactions.
- Automated compliance, KYC/AML regulatory filing, or court-ready forensic assertions without manual verification.
- Cross-chain inference: Features and labels are strictly Bitcoin-specific; applying these models to Ethereum, Solana, Tron, or other blockchains is completely invalid.
- General cybercrime or theft detection: The models were trained only on specific 2011–2014 ransomware strains and have zero attested efficacy for exchange hacks, darknet markets, scams, or modern ransomware-as-a-service (RaaS) operations.

---

## 2. Dataset & Features

### 2.1 Training & Evaluation Dataset
- **Source**: BitcoinHeist Ransomware Address Dataset (Akcora et al., 2020), spanning Bitcoin blockchain address-day records from 2011 through 2017.
- **File Path**: `Dataset/Bitcoin Heist Ransomware Address/BitcoinHeistData.csv`
- **File SHA-256**: `8ecc3744e444f35534a1bcabedc7a3b405fb5bbf41a752e51ee9a57987b8c438`
- **Total Records**: 2,916,697 address-day rows across 2,631,095 unique addresses.
- **Positive Instances**: 41,413 positive address-day rows across **20,849 unique positive addresses** (averaging ~1.99 records per positive address).
- **Natural Prevalence**: **1.4199%** across the full dataset.
- **Dataset Licensing**: **Unresolved (Decision D-10)**. Dataset licensing terms and commercial use rights for trained models have not been legally established. The model must remain non-commercial/research-only until licensing is formally determined.

### 2.2 Semantic Definitions of Classes & Address Labels
- **Positive Class (`is_ransomware = 1`)**: Addresses compiled by academic research teams (Padua, Montreal, Princeton) via public ransomware payment trackers, forums, and law enforcement disclosures.
- **Negative Class (`is_ransomware = 0`, "white")**: **Unverified.** The provenance and precise definition of "white" are not documented in this repo beyond being the negative label in `BitcoinHeistData.csv` (see `src/data_loading.py:42`, `docs/EVAL_PROTOCOL_engine_w.md:202`). They are not proven benign; they are simply non-ransomware rows in the source CSV.

### 2.3 Input Feature Space
The model consumes 6 scalar features extracted from daily aggregated 24-hour address activity:
1. `income`: Total satoshis received by the address within the 24-hour observation window.
2. `count`: Number of transactions associated with the address in that window.
3. `looped`: Number of loop cycles detected in the address's immediate 24-hour transaction graph.
4. `weight`: Fraction of incoming transaction value originating from predecessor transactions.
5. `length`: Maximum length of directed transaction paths leading into the address.
6. `neighbors`: Number of direct 1-hop transaction neighbors.

> [!CAUTION]
> **No Graph Topology or Peel-Chain Dynamics**: These 6 features represent simple scalar summary heuristics. They contain **zero temporal graph topology, zero multi-hop peel-chain tracking, zero clustering heuristics (e.g. multi-input clustering), and zero live blockchain lookups**.

---

## 3. Quantitative Evaluation Summary

> [!NOTE]
> **Evaluation Sampling Uncertainty Only**: All reported bootstrap confidence intervals reflect evaluation sampling uncertainty only (sampling variability across address clusters within the test or cross-validation splits). They do not capture training sample variance, seed variance, or temporal distribution shift.

All figures are exact point estimates and 95% bootstrap confidence intervals computed across 1,000 cluster-bootstrap iterations (grouped by address) under `docs/EVAL_PROTOCOL_engine_w.md`.

### 3.1 Forward Temporal Holdout (2016–2017 Test Set)
- **Split Construction**: Trained on 2011–2014 (1,468,876 address-day rows), tuned on 2015 validation (360,648 post-purge rows), tested on 2016–2017 (739,449 post-purge rows, 17,383 positive addresses). Addresses observed during training were strictly purged from test.
- **Test Base Rate ($\pi$)**: **0.025631** (2.56%)

| Model | Test PR-AUC (95% CI) | Lift over Base Rate | Test ROC-AUC (95% CI) | Test Brier Score |
| :--- | :--- | :--- | :--- | :--- |
| `base_rate` | 0.025631 `[0.025171, 0.026068]` | 1.00x | 0.500000 `[0.500000, 0.500000]` | 0.025143 |
| `rule_looped` | 0.025013 `[0.024567, 0.025447]` | 0.98x | 0.477193 `[0.475486, 0.478953]` | 0.247171 |
| `rule_count` | 0.025004 `[0.024525, 0.025513]` | 0.98x | 0.486532 `[0.482752, 0.489986]` | 0.246943 |
| `rule_income` | 0.028659 `[0.028156, 0.029129]` | 1.12x | 0.554195 `[0.553433, 0.554924]` | 0.270287 |
| `logistic_regression` | 0.024270 `[0.023832, 0.024793]` | 0.95x | 0.511259 `[0.507425, 0.515152]` | 0.334465 |
| `decision_tree` | 0.027834 `[0.027347, 0.028346]` | 1.09x | 0.548695 `[0.545483, 0.552028]` | 0.278414 |
| `deep_mlp` | 0.027201 `[0.026655, 0.027722]` | 1.06x | 0.566979 `[0.563387, 0.570391]` | 0.038596 |
| `random_forest` | 0.031364 `[0.030737, 0.032066]` | 1.22x | 0.612314 `[0.609135, 0.615809]` | 0.229264 |
| `xgboost` | 0.031801 `[0.031136, 0.032530]` | 1.24x | 0.614020 `[0.610685, 0.617330]` | 0.260511 |

### 3.2 5-Fold Stratified Group K-Fold Cross-Validation
- **Split Construction**: 5 folds grouped strictly by `address` (seed 42). Zero address overlap between folds. Evaluated on pooled out-of-fold (OOF) predictions (2,916,697 address-day rows, 20,849 positive addresses).
- **Global Base Rate ($\pi$)**: **0.014199** (1.42%)

| Model | Pooled OOF PR-AUC (95% CI) | Lift over Base Rate | Pooled OOF ROC-AUC (95% CI) | Pooled OOF Brier |
| :--- | :--- | :--- | :--- | :--- |
| `base_rate` | 0.013749 `[0.013077, 0.014490]` | 0.97x | 0.486399 `[0.473895, 0.498852]` | 0.013997 |
| `rule_looped` | 0.015085 `[0.014165, 0.016063]` | 1.06x | 0.524654 `[0.512518, 0.537193]` | 0.248943 |
| `rule_count` | 0.015205 `[0.014313, 0.016174]` | 1.07x | 0.527040 `[0.519650, 0.535317]` | 0.249261 |
| `rule_income` | 0.018053 `[0.017237, 0.018951]` | 1.27x | 0.597403 `[0.585303, 0.609440]` | 0.239927 |
| `logistic_regression` | 0.021740 `[0.020335, 0.023356]` | 1.53x | 0.657238 `[0.648354, 0.664264]` | 0.234137 |
| `decision_tree` | 0.033895 `[0.032324, 0.035976]` | 2.39x | 0.731158 `[0.722452, 0.738378]` | 0.217367 |
| `deep_mlp` | 0.070721 `[0.066984, 0.075263]` | 4.98x | 0.796729 `[0.788640, 0.803819]` | 0.013716 |
| `random_forest` | 0.122071 `[0.116926, 0.127069]` | 8.60x | 0.824678 `[0.814881, 0.832779]` | 0.159344 |
| `xgboost` | 0.121859 `[0.116774, 0.126916]` | 8.58x | 0.831906 `[0.822776, 0.839553]` | 0.167273 |

### 3.3 Protocol Decision Gate Verdict (§A2.2)
- **Pre-Registered Criterion**: $\text{CI}_{\text{low}}(\text{candidate}) > \text{CI}_{\text{high}}(\text{best\_baseline})$ on BOTH Temporal Holdout and Grouped CV splits.
- **Best Baselines**: Temporal best is `rule_income` ($\text{CI}_{\text{high}} = 0.029129$); CV best is `logistic_regression` ($\text{CI}_{\text{high}} = 0.023356$).
- **Formal Verdicts**:
  - **`random_forest` & `xgboost`**: Designated **"Better overall"** (mathematically non-overlapping CIs on both regimes).
  - **`decision_tree` & `deep_mlp`**: Designated **"Split-specific improvement; fails cross-regime superiority criterion. Generalization not established."**

---

## 4. Operational Thresholds & Behavioral Findings

### 4.1 Operational Threshold Metrics (Validated vs Oracle)
Operational decision thresholds $\tau^*$ were selected on 2015 validation data and applied to 2016–2017 test data:
- **Trivial "Flag Everything" Benchmark**: Precision = 2.56%, Recall = 100.00%, False-Alarm Share = 97.44%, $F_1 = 0.04998$.
- **`random_forest`**:
  - Validated $\tau^* = 0.37$: Precision = **3.36%**, Recall = **82.22%**, False-Alarm Share = **96.64%**, $F_1 = 0.0645$.
  - Oracle $\tau_{\text{oracle}} = 0.49$: Precision = **3.61%**, Recall = **64.38%**, False-Alarm Share = **96.39%**, $F_1 = 0.0684$.
- **`xgboost`**:
  - Validated $\tau^* = 0.74$: Precision = **3.01%**, Recall = **7.96%**, False-Alarm Share = **96.99%**, $F_1 = 0.0437$ (below trivial flag-everything rule $F_1 = 0.04998$).
  - Oracle $\tau_{\text{oracle}} = 0.56$: Precision = **3.65%**, Recall = **58.03%**, False-Alarm Share = **96.35%**, $F_1 = 0.0686$.
- **`deep_mlp`**:
  - Validated $\tau^* = 0.03$: Precision = **1.87%**, Recall = **11.55%**, False-Alarm Share = **98.13%**, $F_1 = 0.0322$ (below trivial flag-everything rule $F_1 = 0.04998$).
  - Oracle $\tau_{\text{oracle}} = 0.01$: Precision = **3.25%**, Recall = **71.75%**, False-Alarm Share = **96.75%**, $F_1 = 0.0622$.

### 4.2 Grouped CV Overstatement vs. Forward Temporal Reality
Cross-validation yields PR-AUCs of ~0.122 and ROC-AUCs of ~0.83 because it pools address-day records across 2011–2017, allowing models to recognize contemporary patterns of active malware campaigns. When tested strictly forward against new campaigns in 2016–2017, test PR-AUC drops to **0.0318** (an absolute margin of only +0.0062 above base rate).

### 4.3 Year-over-Year Prevalence and Lift Comparison (2016 vs. 2017)
Comparing unnormalized PR-AUC across cohorts with different base rates is statistically invalid because baseline PR-AUC equals cohort prevalence:
- **2016 Post-Purge Test Cohort**: 372,784 address-day rows, 15,478 positive rows (14,062 positive addresses), base rate $\pi = 0.041520$ (4.152%)
- **2017 Post-Purge Test Cohort**: 366,665 address-day rows, 3,475 positive rows (3,328 positive addresses), base rate $\pi = 0.009477$ (0.948%)

Prevalence drops by 77.2% from 2016 to 2017. When evaluated as lift over each cohort's respective base rate ($\text{Lift} = \text{PR-AUC} / \pi$), model discrimination is consistent:

| Model | 2016 PR-AUC | 2016 Base Rate | 2016 Lift | 2016 ROC-AUC | 2017 PR-AUC | 2017 Base Rate | 2017 Lift | 2017 ROC-AUC |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `base_rate` | 0.041520 | 0.041520 | **1.00x** | 0.500000 | 0.009477 | 0.009477 | **1.00x** | 0.500000 |
| `rule_looped` | 0.039649 | 0.041520 | **0.95x** | 0.468817 | 0.010103 | 0.009477 | **1.07x** | 0.504285 |
| `rule_count` | 0.039868 | 0.041520 | **0.96x** | 0.478954 | 0.009903 | 0.009477 | **1.04x** | 0.504380 |
| `rule_income` | 0.046522 | 0.041520 | **1.12x** | 0.551733 | 0.010629 | 0.009477 | **1.12x** | 0.560706 |
| `logistic_regression` | 0.039401 | 0.041520 | **0.95x** | 0.510343 | 0.008915 | 0.009477 | **0.94x** | 0.513364 |
| `decision_tree` | 0.044943 | 0.041520 | **1.08x** | 0.547161 | 0.010385 | 0.009477 | **1.10x** | 0.552243 |
| `deep_mlp` | 0.045199 | 0.041520 | **1.09x** | 0.566378 | 0.009849 | 0.009477 | **1.04x** | 0.568478 |
| `random_forest` | 0.050306 | 0.041520 | **1.21x** | 0.612199 | 0.011883 | 0.009477 | **1.25x** | 0.612735 |
| `xgboost` | 0.052329 | 0.041520 | **1.26x** | 0.613955 | 0.011116 | 0.009477 | **1.17x** | 0.614300 |

This comparison demonstrates that the lower raw PR-AUC in 2017 is mathematically driven by the 77.2% reduction in prevalence, while relative ranking lift remains stable across both years (e.g., `rule_income` achieves 1.12x in both years; `random_forest` 1.21x vs 1.25x; `xgboost` 1.26x vs 1.17x).

### 4.4 Heuristic Label Inversion
Because ransomware behavior shifts over time, simple features can invert their predictive direction. In 2011–2014, ransomware looped more than benign addresses (16.9% vs. 13.7%); by 2016–2017, benign addresses looped nearly twice as often as ransomware (10.1% vs. 5.3%). Consequently, `rule_looped` achieves a temporal ROC-AUC of **0.4772**, performing worse than random guessing.

---

## 5. Summary & Operational Guidance

Under rigorous evaluation under Protocol v1.0.0, **Engine W does not possess sufficient discriminative power or temporal stability to operate as an automated security or compliance system**. 

The models provide an honest, reproducible research baseline proving that scalar 24h address heuristics cannot reliably detect ransomware addresses across time. Any future commercial or operational risk engine must be rebuilt from scratch (Engine W v2 / P2-09) utilizing real-time blockchain node ingestion, dynamic multi-hop peel-chain tracking, graph neural networks over live subgraphs, and verified commercial data licensing.
