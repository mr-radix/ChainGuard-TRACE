# Evaluation Protocol: Engine W (BitcoinHeist Ransomware Address Scoring)

- **Document Version**: 1.0.0
- **Status**: FROZEN PRE-EVALUATION PROTOCOL (Binding Specification)
- **Engine**: Engine W (Wallet / BitcoinHeist Tabular Feature Classifier)
- **Task**: Binary classification of Bitcoin addresses as `white` (0, non-ransomware) vs `ransomware` (1)
- **Primary Metric**: PR-AUC (Precision-Recall Area Under Curve / Average Precision) on pooled out-of-fold predictions
- **Protocol Provenance**: The manifest records the SHA-256 of this document and the Git commit hash of the protocol commits. Subsequent modifications must be documented as dated amendments with explicit rationale.

---

## 1. Problem Framing and Dataset Baseline (B0 Evidence)

Based on the frozen Exploratory Data Analysis (B0) run on the full `BitcoinHeistData.csv` (2,916,697 rows, 2,631,095 unique addresses):
- **Total Positive Rows**: 41,413 (1.420% prevalence / base rate)
- **Total Negative Rows**: 2,875,284 (98.580% prevalence)
- **Address Repetition**: Positives repeat ~1.986 times per address (41,413 rows / 20,849 unique addresses). Negatives repeat ~1.101 times per address (2,875,284 rows / 2,610,246 unique addresses). Max rows for a single address is 420.
- **Cross-Label Overlap**: 0 addresses appear under both `white` and ransomware labels.
- **Cross-Family Overlap**: 0 addresses appear across multiple ransomware families.
- **Base Rate Implication**: Because positive prevalence is 1.420%, standard accuracy is a vacuous metric (an all-negative dummy classifier achieves 98.58% accuracy). The random/dummy baseline for PR-AUC is equal to the positive prevalence ($0.0142$). Accuracy is explicitly barred from model comparison.

---

## 2. Metrics Specification

### 2.1 Primary Metric: PR-AUC (Average Precision)
- **Definition**: $\text{PR-AUC} = \sum_n (R_n - R_{n-1}) P_n$ computed on pooled out-of-fold or held-out test predictions.
- **Prevalence Baseline**: Every reported PR-AUC must be presented alongside the true positive base rate $\pi = \frac{N_{\text{pos}}}{N_{\text{total}}}$ of that specific split. Raw PR-AUC values cannot be compared across splits without citing the respective base rates.

### 2.2 Secondary Metrics
1. **ROC-AUC**: Area under Receiver Operating Characteristic curve (measures ranking ability across all thresholds).
2. **Brier Score**: Mean squared error between predicted probabilities and binary ground truth: $\text{Brier} = \frac{1}{N}\sum_{i=1}^N (p_i - y_i)^2$. Baseline Brier score for predicting the constant base rate is $\pi(1-\pi) \approx 0.0140$.
3. **Operational Threshold Metrics**: Precision, Recall, Specificity, and $F_1$ score evaluated at the pre-registered operational threshold $\tau^*$.
4. **Confusion Matrix**: Exact counts for True Positives (TP), False Positives (FP), True Negatives (TN), False Negatives (FN).

---

## 3. Train / Test Split Strategies

### 3.1 Split 1: 5-Fold Stratified Group K-Fold (`StratifiedGroupKFold`)
- **Grouping Key**: `address`.
- **Rationale**: Because addresses repeat (up to 420 times for high-volume entities), an un-grouped split leaks entity-level behavioral features across folds. Grouping by address guarantees that no address appearing in training folds ever appears in validation folds.
- **Stratification**: Folds are stratified by address-level label to preserve the 1.42% class prevalence across all 5 folds.
- **Aggregation**: Out-of-fold (OOF) predictions are pooled across all 5 folds for global metric and confidence interval computation.

### 3.2 Split 2: Forward Temporal Holdout (2011–2015 Train vs 2016–2017 Test)
- **Cutoff Justification from B0**:
  - Years 2011–2015 provide 1,837,577 rows and 22,293 positives (base rate: 1.213%).
  - Years 2016–2017 provide 749,117 rows and 19,117 positives (base rate: 2.552%).
  - Year 2018 is excluded from evaluation because it contains only 3 positive rows out of 330,003 (prevalence 0.0009%), which is statistically degenerate for test evaluation.
- **Address Purging (Zero Leakage)**:
  - B0 identified that consecutive years share 2,000–6,500 addresses.
  - To eliminate cross-temporal leakage, any address observed in the 2011–2015 training set is purged from the 2016–2017 test set.
  - The pipeline must report total rows, unique addresses, and positive counts before and after the purge.
- **Prevalence Reporting**: Train base rate (~1.2%) and test base rate (~2.5%) must be reported separately. Per-year metrics (2016 vs 2017) must also be reported.

### 3.3 Split 3: Leave-Family-Out (Harshest Generalization Test)
- **Feasibility Assessment from B0**:
  - The top 4 ransomware families account for 90.68% of all positives:
    1. `paduaCryptoWall`: 12,390 rows (1,894 addresses)
    2. `montrealCryptoLocker`: 9,315 rows (1,509 addresses)
    3. `princetonCerber`: 9,223 rows (9,177 addresses)
    4. `princetonLocky`: 6,625 rows (6,584 addresses)
  - 13 smaller families have $\le 10$ addresses (e.g., `montrealComradeCircle`: 1 address). Holding out small families yields unstable, high-variance estimates.
- **Protocol**: Leave-Family-Out is evaluated by holding out each of the top 4 major families individually (training on all remaining families + white addresses; evaluating on the held-out family + held-out white addresses). Holding out families with $<100$ addresses is designated as infeasible.

---

## 4. Operational Threshold Selection Rule

- **Strict Isolation**: The operating decision threshold $\tau^*$ is selected **strictly on training data** (using pooled out-of-fold training predictions in GroupKFold, or the final training year 2015 in temporal holdout). The test set is NEVER touched to choose or adjust the threshold.
- **Primary Threshold Rule**: The threshold $\tau^*$ that maximizes the $F_1$ score on training predictions:
  $$\tau^* = \arg\max_{\tau \in [0.01, 0.99]} F_1(\tau; \mathcal{D}_{\text{train}})$$
- **Secondary Threshold Rule**: The threshold $\tau_{80}$ achieving $\ge 80\%$ recall on training data, reporting the corresponding precision and false positive rate.

---

## 5. Candidate Models & Baselines

All models take as input the 15 contract features produced by `src.features.bitcoinheist_features` matching `DEFAULT_FEATURE_COLS`.

1. **Baseline 1: Base Rate (Majority Class)**:
   - Always outputs $\hat{p} = \pi_{\text{train}}$. (At threshold 0.5: Recall = 0, Precision = 0, F1 = 0, PR-AUC = $\pi$).
2. **Baseline 2: Single-Feature Heuristic Rules**:
   - Thresholds are learned strictly from training folds (e.g. decision stump on training set), never hand-picked constants.
   - Evaluated for: `looped`, `count`, `income`.
3. **Logistic Regression**:
   - Linear baseline with `StandardScaler` (fitted on training folds only via an `sklearn.pipeline.Pipeline`). Regularization $C=1.0$, L2 penalty.
4. **Decision Tree Classifier**:
   - `max_depth=6`, `min_samples_leaf=50`, `random_state=42`.
5. **Random Forest Classifier**:
   - `n_estimators=100`, `max_depth=12`, `min_samples_leaf=20`, `n_jobs=4`, `random_state=42`.
6. **XGBoost Classifier**:
   - `n_estimators=150`, `max_depth=6`, `learning_rate=0.05`, `subsample=0.8`, `colsample_bytree=0.8`, `n_jobs=4`, `random_state=42`.
7. **Deep MLP Classifier**:
   - Architecture matching `exported_models/deep_mlp_neuralnet.joblib` (`hidden_layer_sizes=(64, 32)`, `StandardScaler`). If training fails to converge or exhibits degenerate scaling under scikit-learn 1.5.2, state explicitly that it is dropped with the documented reason.

---

## 6. Class Imbalance and Runtime / Memory Plan

- **Preservation of Positives**: All 41,413 positive rows are always retained 100%.
- **Negative Subsampling for Training Folds**:
  - To enable fast, deterministic cross-validation without memory exhaustion on 2.9M rows, training folds may use a 10:1 negative-to-positive ratio (subsampling negative addresses inside the training fold).
- **Zero Subsampling on Test / Evaluation Sets**:
  - **The held-out evaluation set is NEVER downsampled.** All reported metrics, PR-AUC, confusion matrices, and confidence intervals are computed on the full, un-downsampled test set with natural prevalence (1.42% for CV, ~2.5% for temporal).

---

## 7. Calibration Protocol

- **Reliability Assessment**: 10-bin calibration curves and Brier score computed on out-of-fold and held-out predictions.
- **Post-Hoc Calibration Rule**: Isotonic regression or Platt scaling is fitted ONLY if calibration data contains at least $N = 500$ positive instances. If $< 500$, no calibrator is fitted and outputs are labeled `"Model score (uncalibrated)"`.
- **Test Set Isolation**: Test data is NEVER used to fit calibration models.

---

## 8. Bootstrap Confidence Intervals

- **Cluster Resampling**: 1,000 bootstrap iterations resampled over **ADDRESS clusters** (not independent rows) on pooled predictions to account for within-address transaction correlation.
- **Reported Interval**: 95% Confidence Interval ($[q_{0.025}, q_{0.975}]$).
- **Stability Gate**: If a sub-split contains $< 30$ positive instances, flag that bootstrap estimates are statistically unstable.

---

## 9. Feature Importance Policy

- Feature importance (permutation importance on test set and Gini gain) will be reported for diagnostic interpretability.
- **Strict Policy**: Feature importance is diagnostic only. It will NEVER be used to re-select features, alter models, or perform post-hoc filtering after observing test results.

---

## 10. Negative Result Transparency Principle

- If no trained model convincingly outperforms the simple baselines (base rate, heuristic rules, linear model) on address-grouped and time-forward evaluations, the negative result will be stated plainly in the evaluation report and model card.
- No hyperparameter hacking or post-hoc threshold adjustment will be conducted to fabricate an artificial win.

---

## Amendment 1 (2026-10-12)

> **Pre-Evaluation Declaration**: No machine learning model has been evaluated yet under this protocol. These amendments are formally adopted prior to any training or evaluation run. Earlier protocol text and history remain intact; the amendments below refine and bind the experimental execution.

### A1.1 Threshold Selection and Temporal Validation Isolation (No In-Sample)
- **Temporal Split Execution**:
  - The training period is divided into:
    - **Training Estimation Set**: Years 2011–2014 (1,468,876 rows, 18,592 positive rows, 2,976 positive addresses, base rate 1.266%).
    - **Validation Tuning Set**: Year 2015 (360,648 post-purge rows, 3,471 positive rows, 489 positive addresses, base rate 0.962%).
  - Models are trained on the 2011–2014 estimation set.
  - All operational decision thresholds ($\tau^*$ maximizing $F_1$, and $\tau_{80}$ targeting $\ge 80\%$ recall) and post-hoc probability calibrators (Platt scaling / Isotonic) are fitted exclusively on the 2015 validation predictions at natural prevalence.
  - The model fitted on 2011–2014 is retained with the frozen 2015-derived thresholds and calibrators, and evaluated exactly once on the held-out 2016–2017 test set (739,449 post-purge rows, 18,953 positive rows, 17,383 positive addresses, base rate 2.563%).
- **Grouped 5-Fold Cross-Validation**:
  - Primary metrics are threshold-free: **PR-AUC**, **ROC-AUC**, and **Brier score** on pooled out-of-fold predictions.
  - Threshold-dependent metrics ($F_1$, precision, recall at $\tau^*$) for the CV split are reported strictly as secondary and explicitly labeled: `"Threshold chosen on the same out-of-fold predictions; optimistic estimate"`.
  - Official operational threshold results must come from the temporal split.

### A1.2 Class Imbalance and Negative Subsampling Rules
- **Training Method**: Full training data with class weighting is the primary specification:
  - `LogisticRegression`: `class_weight="balanced"`.
  - `DecisionTreeClassifier` / `RandomForestClassifier`: `class_weight="balanced"`.
- **Negative Subsampling Specification for MLP**:
  - Because `MLPClassifier` in scikit-learn 1.5.2 lacks sample/class weighting, it trains on a deterministic 10:1 negative-to-positive subsample, and its raw uncalibrated model log-odds $\ell(x) = \log \frac{p(x)}{1 - p(x)}$ are corrected for prior shift:
    $$p_{\text{corrected}}(x) = \frac{1}{1 + \exp\left(-\left(\ell(x) - \log \frac{\bar{\pi}}{1 - \bar{\pi}} + \log \frac{\pi}{1 - \pi}\right)\right)}$$
    where $\bar{\pi} = \frac{1}{1 + 10} = \frac{1}{11} \approx 0.0909$ is the training sample prevalence, and $\pi$ is the natural training population prevalence.
- **Evaluation Rule**: Thresholds and calibration are ALWAYS fitted and evaluated on held-out data at natural prevalence (never on subsampled predictions).
- **Semantics**: Brier score and reliability tables describe model scores as produced; outputs are uncalibrated scores and cannot be interpreted as probabilities unless post-hoc calibration was explicitly fitted.

### A1.3 Counting Rules: Positive Addresses (Not Rows)
- All statistical sample size gates are defined in terms of **unique positive ADDRESSES**, not rows:
  - Stability gate: If a test split or sub-family evaluation contains $< 30$ unique positive addresses, the bootstrap estimate must be flagged as statistically unstable.
  - Calibration minimum: Post-hoc calibration (Platt/Isotonic) requires at least $N = 500$ unique positive addresses in the validation split. If $< 500$, scores remain uncalibrated.
- All evaluation tables must report positive unique addresses alongside positive rows.

### A1.4 Uncertainty and Efficient Cluster Bootstrap
- **Address Cluster Bootstrap**:
  - Resampling is conducted over **unique address clusters** (not independent rows).
  - Implementation: Address cluster weights are drawn from $\text{Multinomial}(C, [1/C, \dots, 1/C])$ across $B = 1,000$ iterations and applied as sample weights to pre-computed address predictions, avoiding sorting or copying 2.9M rows.
  - Reported 95% confidence intervals reflect evaluation-sampling variability only.
- **Stochastic Model Seeds**:
  - For stochastic models (Random Forest, XGBoost, Tabular MLP), training on the temporal split is repeated across 3 seeds (seeds 42, 43, 44). The report presents both the single-seed baseline (seed 42) and the multi-seed metric mean and spread ($\min - \max$).

### A1.5 Leave-Family-Out Protocol & Labeling Hypotheses
- **Held-Out White Addresses**: A fixed 20% random sample of all unique white addresses (selected with fixed seed 42, grouped so all transactions of each selected address are held out) forms the common benign evaluation set for every held-out family.
- **Eligible Families ($\ge 100$ positive addresses)**:
  1. `princetonCerber` (9,177 addresses, 9,223 rows)
  2. `princetonLocky` (6,584 addresses, 6,625 rows)
  3. `paduaCryptoWall` (1,894 addresses, 12,390 rows)
  4. `montrealCryptoLocker` (1,509 addresses, 9,315 rows)
  5. `montrealCryptXXX` (1,354 addresses, 2,419 rows)
  6. `montrealDMALockerv3` (143 addresses, 354 rows)
- Families with $< 100$ addresses (18 families with $\le 10$ addresses, and 4 families with 11–99 addresses) are excluded from primary Leave-Family-Out testing because sample sizes are insufficient for stable metrics.
- **Artifact Base Rates**: The test base rate of each Leave-Family-Out split is an artifact of the experimental design (pairing a single family against 20% of white addresses) and must be cited explicitly alongside PR-AUC.
- **Labeling Source Shift Caveat**: The family name prefixes (`montreal`, `padua`, `princeton`) correspond to distinct academic research teams (University of Montreal, University of Padua, Princeton University). Leave-Family-Out tests across prefixes evaluate not only cross-malware generalization but also cross-institutional labeling heuristic shifts (unverified hypothesis; documented as such).

### A1.6 Temporal Split Family Composition
- **Train (2011–2015)**: Total 3,465 positive addresses. Dominant families: `paduaCryptoWall` (1,894 addrs), `montrealCryptoLocker` (1,509 addrs), `montrealCryptoTorLocker2015` (31 addrs), `montrealNoobCrypt` (27 addrs), `montrealDMALocker` (2 addrs), `montrealGlobeImposter` (1 addr), `montrealRazy` (1 addr).
- **Test Pre-Purge (2016–2017)**: Total 17,410 positive addresses across 26 families.
- **Test Post-Purge (2016–2017)**: Total 17,383 positive addresses across 23 families (27 addresses and 164 rows purged due to presence in 2011–2015).
- **Domain Finding**: `princetonCerber` (9,177 addrs), `princetonLocky` (6,584 addrs), and `montrealCryptXXX` (1,354 addrs) appear exclusively in 2016–2017, while `paduaCryptoWall` and `montrealCryptoLocker` appear exclusively in 2011–2015. The temporal split inherently measures cross-campaign, cross-source generalization.

### A1.7 Feature Definitions and Legacy Model Alignments
- **Target Definition**: `is_ransomware = (df['label'].astype(str).str.lower() != 'white').astype(int)`.
- **Handling NaN and Inf**: Missing values or division-by-zero outputs from transaction ratios (`weight_per_count`, etc.) are filled with `0.0` (`fillna(0)`). This is preserved because missing values occur when transaction count is 0, where 0 correctly reflects the absence of transaction activity.
- **Single-Feature Rules**: Both the threshold value AND the decision direction ($\ge$ vs $\le$) are learned strictly from the training data (e.g. by fitting a single-split decision stump).
- **Legacy MLP Artifact Alignment**:
  - The legacy artifact in `exported_models/deep_mlp_neuralnet.joblib` was fitted with:
    - `hidden_layer_sizes`: `(128, 64, 32)`
    - `activation`: `'relu'`
    - `solver`: `'adam'`
    - `alpha`: `0.0001`
    - `learning_rate`: `'constant'`
    - `max_iter`: `250`
    - `random_state`: `42`
    - Input: 15 features with `StandardScaler`
  - The protocol MLP candidate uses this exact parameter specification.

### A1.8 Environment Enforcement
- All training, validation, and evaluation runs must execute within the pinned `.venv` under Python 3.12:
  - `python == 3.12.*`
  - `scikit-learn == 1.5.2`
  - `numpy == 2.1.3`
  - `xgboost == 2.1.3`
  - `pandas == 2.2.3`
- The training pipeline must verify these exact versions at startup and abort immediately with an error if run under an unpinned environment.

---

## Amendment 2 (2026-10-12)

> **Pre-Evaluation Declaration**: No machine learning model has been evaluated yet under this protocol. These amendments are formally adopted prior to any full training or evaluation run.

### A2.1 Imbalance Handling: Exact Method Per Model
Each candidate model uses exactly one pre-registered imbalance handling method:
1. **Base Rate**: Natural training prevalence $\pi_{\text{train}} = \frac{N_{\text{pos}}}{N_{\text{total}}}$.
2. **Single-Feature Heuristic Rules** (`looped`, `count`, `income`): Decision stump with `class_weight="balanced"`.
3. **Logistic Regression**: Linear model with `StandardScaler` and `class_weight="balanced"`.
4. **Decision Tree**: `max_depth=6`, `min_samples_leaf=50`, `class_weight="balanced"`.
5. **Random Forest**: `n_estimators=100`, `max_depth=12`, `min_samples_leaf=20`, `class_weight="balanced"`.
6. **XGBoost**: `n_estimators=150`, `max_depth=6`, `scale_pos_weight = N_neg / N_pos`.
7. **Deep MLP**:
   - Verification in scikit-learn 1.5.2: `MLPClassifier.fit(self, X, y)` does not accept `sample_weight` (signature: `(self, X, y)`) and `MLPClassifier` does not have a `class_weight` parameter.
   - Therefore, `MLPClassifier` handles imbalance by training on a deterministic fixed-seed 10:1 negative-to-positive subsample of the training partition, with prior-shift correction applied to convert uncalibrated log-odds back to natural prevalence:
     $$p_{\text{corrected}}(x) = \frac{1}{1 + \exp\left(-\left(\ell(x) - \log \frac{\bar{\pi}}{1 - \bar{\pi}} + \log \frac{\pi}{1 - \pi}\right)\right)}$$
     where $\bar{\pi} = \frac{1}{11} \approx 0.0909$ is the training sample prevalence, and $\pi$ is the natural training population prevalence.
- **Natural Prevalence Invalidation**: All validation sets, test sets, operational decision thresholds, and calibration checks are ALWAYS evaluated at 100% natural prevalence.

### A2.2 Success Criterion Defined Before Results
- **Convincing Outperformance on a Split**:
  A candidate model "convincingly outperforms" the baselines on a given evaluation split if and only if its PR-AUC lower 95% confidence interval bound is strictly greater than the upper 95% confidence interval bound of the best baseline (including Logistic Regression) on that split:
  $$\text{CI}_{\text{low}}(\text{model}) > \text{CI}_{\text{high}}(\text{best\_baseline})$$
- **Overall Superiority Criterion**:
  A model is designated "better overall" only if the convincing outperformance condition holds on **BOTH** the grouped 5-fold cross-validation split AND the forward temporal holdout split.
- **Reporting for Partial Superiority**:
  If a model convincingly outperforms baselines on one split but not the other, the outcome must be explicitly reported as:
  `"Split-specific improvement; fails cross-regime superiority criterion. Generalization not established."`
- **Role of Operating-Point Metrics**:
  Operating-point metrics ($F_1$, precision, recall at $\tau^*$) are purely descriptive and secondary. They do not constitute part of the success criterion.

### A2.3 Pre-Declared Expectations (Not Decision Rules)
1. **Domain Composition**: In the historical dataset, 2011–2015 positives derive almost entirely from two malware families (`paduaCryptoWall` and `montrealCryptoLocker`: 3,403 of 3,465 positive addresses), whereas 2016–2017 test positives derive almost entirely from `princetonCerber`, `princetonLocky`, and `montrealCryptXXX`.
2. **Expectations**:
   - (i) The forward temporal split measures cross-campaign, cross-institutional generalization rather than static entity classification.
   - (ii) Thresholds chosen on the 2015 validation set (derived from the training family distribution) may not transfer to the 2016–2017 test set; test-set operational recall may be poor even if ranking PR-AUC is sound.
   - (iii) Grouped cross-validation measures recognition within known campaigns across distinct entities and is expected to exhibit substantially higher performance than the temporal split; the two splits must not be conflated as the same quantity.
3. **Oracle Threshold Diagnostic**:
   Alongside the pre-registered 2015-derived operational threshold $\tau^*$, the evaluation pipeline will compute and report operating-point metrics at the threshold chosen directly on the test set, labeled explicitly as:
   `"oracle threshold, optimistic upper bound, diagnostic only"`,
   to decouple ranking quality from threshold transferability.

### A2.4 Post-Hoc Calibration Rule
- The 2015 validation set contains exactly 489 positive addresses post-purge (below the pre-registered stability requirement $N = 500$).
- Consequently, **no post-hoc calibrator is fitted on the temporal split**, and all model scores on the temporal split remain explicitly designated `"Model score (uncalibrated)"`.
- The stability threshold $N = 500$ is binding and will not be lowered.

### A2.5 Re-Run and Audit Policy
- **Infrastructure Failures**: Unplanned hardware, memory (OOM), or operating system termination may be re-executed unchanged.
- **Methodological Deviations**: Any adjustment to models, features, thresholds, or code motivated by observing evaluation results must be recorded as a dated protocol deviation; results from both the original and modified runs must be reported.
- **Run Tracking**: Every run, whether successful or failed, is logged with its complete manifest and configuration metadata.

## AMENDMENT 3 (Adopted 2026-10-13)

> **Pre-Evaluation Declaration**: No machine learning model has been evaluated yet under this protocol. These amendments are formally adopted prior to any full training or evaluation run. Amendment 3 changes no hyperparameter, split, feature, metric, or success criterion; it records strictly run-configuration clarifications and computational bounds.

### A3.1 Seeds Allocation Per Split
- **Forward Temporal Holdout**: Multi-seed evaluation (`seeds = [42, 43, 44]`) applies strictly to stochastic models (`random_forest`, `xgboost`, `deep_mlp`) on the temporal holdout split per §A1.4. Seed 42 provides the primary point metrics and full bootstrap interval; seeds 43 and 44 provide point metrics to measure random initialization/subsample spread. Deterministic models use seed 42.
- **5-Fold Stratified Group K-Fold**: Evaluated with seed 42 only across all models. Folds capture sample variance across addresses; multiple seeds are not run on Group CV.
- **Leave-Family-Out**: Evaluated with seed 42 only across all models and eligible families.

### A3.2 Address-Cluster Bootstrap Coverage
- 1,000 address-cluster bootstrap draws are computed for the primary seed-42 result of every model on every split:
  1. Forward Temporal Holdout: 1,000 resamples on the post-purge test set (739,449 rows).
  2. 5-Fold Stratified Group K-Fold: 1,000 resamples on the pooled out-of-fold predictions (2,916,697 rows).
  3. Leave-Family-Out: 1,000 resamples on the held-out test partition for each evaluated family.
- Seeds 43 and 44 on the temporal split evaluate point ranking metrics (PR-AUC, ROC-AUC) to report initialization spread without redundant bootstrap re-sampling.

### A3.3 Leave-Family-Out Models & Families
- **Eligible Families**: The 6 families with at least 100 positive addresses (§A1.5):
  1. `princetonCerber`
  2. `princetonLocky`
  3. `paduaCryptoWall`
  4. `montrealCryptoLocker`
  5. `montrealCryptXXX`
  6. `montrealDMALockerv3`
- **Model Evaluation Set**: To ensure every held-out family evaluation includes baseline benchmarks, the following 6 models are evaluated on all eligible families:
  1. `base_rate`
  2. `rule_looped`
  3. `rule_count`
  4. `rule_income`
  5. `logistic_regression`
  6. `xgboost`

### A3.4 Brier Score & Reliability Interpretation Under Class Weighting
- For models trained with `class_weight="balanced"`, `scale_pos_weight`, or negative subsampling (`deep_mlp`), raw model output probabilities are uncalibrated and reflect shifted prior distributions.
- Consequently, Brier scores and reliability curves for these models describe uncalibrated scores and **must not be directly compared** against the base-rate Brier score or across differing weighting schemes.
- Primary comparison and success criteria across models rely strictly on threshold-free ranking metrics: PR-AUC (primary) and ROC-AUC (secondary).

### A3.5 Runtime Bounds and Automated 2x Stop Rule
- **Estimated Wall-Clock Runtime**: 10,064.5 seconds (~167.7 min / 2.80 hours) base, or 12,077.4 seconds (3.35 hours) with +20% safety margin.
- **Automated Stop Threshold**: In accordance with the pre-run protocol gate, if the running wall-clock time exceeds 2x the base estimate (20,128.9 seconds / 5.59 hours), execution must be safely halted, checkpoints preserved, and the run audited rather than left running indefinitely.

---

## AMENDMENT 4 (Adopted 2026-10-13)

> **Pre-Evaluation Declaration**: No machine learning model has been evaluated yet under this protocol. These amendments are formally adopted prior to any full training or evaluation run. Amendment 4 changes no hyperparameter, split, feature, metric, or success criterion; it records strictly operational facts: the termination of an aborted run due to a single-threaded performance defect, the implementation of a vectorized index mapping and fold cache, the revised empirical runtime estimate, and the recomputed automated stop threshold.

### A4.1 Aborted Run Documentation (`artifacts/eval_full_aborted_perf`)
- The evaluation run initiated in `artifacts/eval_full_final` (PID 84231) on 2026-10-13 at 01:19:27 EDT was stopped after 0 of 81 units completed in more than 12 minutes due to a performance defect: `list.index` in a loop over a 739,449-row list in `src/training/pipeline.py` lines 431–433.
- Zero model results or checkpoints were computed or observed.
- The directory was preserved as `artifacts/eval_full_aborted_perf` and will not be used for results.
- Previously stated speculative figures ("about 1.25 hours per year" and "22.5 hours") are formally retracted as they were extrapolated from comparison counts and not measured.
- The true cost of the unoptimized code was measured empirically on real index prefixes ($N=10\text{k}, M=5\text{k}: 0.315\text{s}$; $N=20\text{k}, M=10\text{k}: 1.242\text{s}$; $N=40\text{k}, M=20\text{k}: 4.983\text{s}$; scaling constant $k = 6.23 \times 10^{-9}\text{ s/op}$), yielding an empirical quadratic estimate of 28.61 minutes for 2016, 28.14 minutes for 2017, 56.76 minutes per model, and 8.51 hours across the 9 temporal models.

### A4.2 Vectorized Index Mapping & Proof of Equivalence
- The $O(M \times N)$ linear search was replaced with a vectorized index mapper using `pd.Index(test_indices).get_indexer(subset_indices)` via `map_subset_positions()` in `src/training/pipeline.py`.
- Measured wall-clock duration on the full 739,449-element test partition: 0.027 seconds (speedup: $>100,000\times$).
- Unit tests (`test_vectorized_index_mapping_parity` and `test_vectorized_index_mapping_scaling`) added to `tests/test_training.py` confirm exact position parity on 50k elements and execution in $< 0.1\text{s}$ at 750k elements.
- Bit-for-bit equivalence was verified across all 56 checkpoint and manifest JSON files between `artifacts/proof_old` and `artifacts/proof_new` on a fixed 30k smoke configuration (0 differences found, ignoring run IDs and timing fields).

### A4.3 Grouped CV Fold Precomputation Optimization
- Scikit-learn's generic `StratifiedGroupKFold._find_best_fold` was profiled at full scale (2,916,697 rows, 2,636,413 groups) and measured at 660.6 seconds (11.01 minutes) due to $1.31 \times 10^7$ iterations of pure-Python greedy fold allocation.
- In `src/training/pipeline.py`, the 5-fold split indices are now precomputed once lazily outside the candidate model loop and reused across all 9 models. This avoids 8 redundant executions of the greedy split search, saving ~1.46 hours of wall-clock time without altering outputs.

### A4.4 Leave-Family-Out Partition Sizing
- Full-scale profiling confirmed that holding out 20% of unique white addresses yields ~584,000 held-out test rows per family (rather than 6,000).
- Empirical 1,000 address cluster bootstrap draws on ~584k rows measured at 28.37 seconds per unit. Across 36 evaluations (6 families $\times$ 6 models), total LFO time is 20.23 minutes.

### A4.5 Revised Runtime Bounds and 2x Stop Threshold
- **Base Estimated Runtime**: 4,585.0 seconds (76.42 min / **1.27 hours**).
- **With +20% Safety Margin**: 5,502.0 seconds (91.70 min / **1.53 hours**).
- **Automated 2x Stop Rule Threshold**: 9,170.1 seconds (152.83 min / **2.55 hours**).
- If total execution time exceeds 2.55 hours, execution must be halted, checkpoints inspected, and findings reported.

---

## AMENDMENT 5 (Adopted 2026-10-13)

> **Pre-Evaluation Declaration**: No machine learning model metrics or evaluation results have been read, inspected, or evaluated under this protocol. The 8 checkpoint files created in `artifacts/eval_full_clean` prior to host termination remain strictly unread. These amendments are formally adopted prior to any completed evaluation. Amendment 5 alters no model architecture, hyperparameter, training feature, data split definition, or threshold-selection rule; it establishes the Phase 1 / Phase 2 operational decomposition necessitated by measured deep MLP compute costs, records the host reboot diagnosis, documents the stochastic seed loop optimization and equivalence proof, and sets formal runtime bounds and stop thresholds.

### A5.1 Host Reboot Diagnosis & Unread Run State
- On 2026-10-13 between 05:34:51 and 11:14:10 EDT, the host system rebooted (`last -x` shows `crash` on tty2 local session; `journalctl -b -1` shows abrupt logging cessation at 05:34:51 EDT without systemd shutdown sequence; zero OOM killer events and zero sleep/suspend/hibernate entries found in journal logs; cause is **undetermined**).
- The evaluation process running in `artifacts/eval_full_clean` last wrote to `run.log` at 04:20:08 EDT.
- The 8 temporal checkpoint files generated in `artifacts/eval_full_clean` are preserved intact and remain strictly unread to maintain protocol blindness. A fresh execution will be launched in a new directory (`artifacts/eval_full_phase1`).

### A5.2 Redundant Work Elimination in Stochastic Evaluation Loop
- Investigation revealed that lines 457–465 of `src/training/pipeline.py` previously re-fitted stochastic models (`random_forest`, `xgboost`, `deep_mlp`) for all three seeds `[42, 43, 44]`, needlessly repeating the seed 42 fit that had just been completed for the main temporal result.
- Because `random_state` is fixed and deterministic, re-fitting with seed 42 yields bit-for-bit identical predictions and PR-AUC. The pipeline was updated to reuse the primary seed 42 metric (`test_metrics_tau_star["pr_auc"]`) when `s == seed`, eliminating one redundant fit per stochastic model.
- **Equivalence Proof**: A fixed 30k smoke evaluation was run to generate `artifacts/proof_old` (pre-fix) and `artifacts/proof_new` (post-fix). `scripts/diff_proofs.py` compared all 56 checkpoint and manifest JSON files: exactly 0 differences were found (100% bit-for-bit identical outputs, excluding run timestamps/durations). A unit test (`test_stochastic_seed_loop_reuse_parity`) was added to `tests/test_training.py`.

### A5.3 Isolated Empirical Measurement of Deep MLP Training Cost
- The 45.0 s MLP fit value cited in Amendment 4's preliminary estimate was an unmeasured placeholder (an error in estimation, not a protocol change).
- The speculative deduction that "2 fits took 116.5 minutes" was an erroneous interval interpretation: the 116.5-minute gap between 02:23:36 and 04:20:08 in `run.log` represented a single fitting interval, not two.
- The true training cost of `BalancedMLPClassifier` with protocol hyperparameters (hidden layers 128-64-32, batch size 200, `max_iter=250`, 10:1 negative subsample of 204,512 rows) was measured in isolation on a quiet machine via `scripts/measure_mlp_cost.py`:
  - **Wall-clock fit time**: 2,864.47 seconds (**47.74 minutes**).
  - **Epochs run**: 250 iterations (reached `ConvergenceWarning: Maximum iterations (250) reached`).
  - **Cost per epoch**: 11.458 seconds/epoch (1,023 mini-batch gradient updates per epoch = 255,750 backprop passes per fit).
  - **Thread behavior**: Active compute utilized 6 threads at ~588% CPU under default OpenMP/BLAS (12 threads configured). Limiting to 4 threads via `threadpoolctl` yielded ~11.5–12.0 s/epoch (~48 minutes total).
  - **Grouped CV projection**: A single CV training fold (365,000 rows, 1.8x temporal train) requires ~86 minutes per fold, or > 7.2 hours across 5 folds.

### A5.4 Operational Decomposition: Phase 1 and Phase 2 Execution
Because the measured temporal fit (47.74 min) exceeds 15 minutes and the projected CV fold fit (86 min) exceeds 25 minutes, the evaluation is decomposed into two phases:
1. **Phase 1 (Primary Benchmark Suite)**:
   - Evaluates all 8 models (`base_rate`, `rule_looped`, `rule_count`, `rule_income`, `logistic_regression`, `decision_tree`, `random_forest`, `xgboost`) across all three splits:
     - **Forward Temporal Holdout**: 8 models; multi-seed (42, 43, 44) on RF and XGBoost with seed 42 reused; 1,000 address cluster bootstrap draws on seed 42.
     - **5-Fold Stratified Group K-Fold**: 8 models; seed 42 only; 1,000 bootstrap draws on pooled OOF per model; 5-fold partitions precomputed once.
     - **Leave-Family-Out**: 6 models across 6 eligible families (36 evaluations); seed 42 only; 1,000 bootstrap draws per unit.
   - Generates the primary evaluation report and resolves all Amendment 2 comparative hypotheses across the 8 models.
2. **Phase 2 (Deep MLP Supplemental Benchmark)**:
   - Evaluates `deep_mlp` with exact legacy hyperparameters on the **Forward Temporal Holdout** using **seed 42 only**.
   - `deep_mlp` is explicitly excluded from Grouped CV and Leave-Family-Out due to computational infeasibility (>7 hours for CV).
   - Under Amendment 2 §A2.2, because `deep_mlp` is evaluated on temporal split only and not on Grouped CV, it **cannot be declared "better overall"** than baselines, regardless of its temporal PR-AUC. It will be reported strictly as "temporal holdout only; not evaluated on CV due to compute cost".
   *(Erratum note: The cross-reference to §A2.6 in the original text was a typographical error; the pre-registered success criterion is §A2.2. Corrected post-Phase 1 completion).*

### A5.5 Phase Runtime Bounds and Automated Stop Thresholds
- **Phase 1 Runtime Bounds**:
  - Base Estimated Runtime: **4,138.1 seconds** (68.97 min / **1.15 hours**).
  - With +20% Safety Margin: **4,965.8 seconds** (82.76 min / **1.38 hours**).
  - Automated 2x Stop Rule Threshold: **8,276.3 seconds** (137.94 min / **2.30 hours**).
  - If Phase 1 runtime exceeds 2.30 hours, execution must be halted immediately and reported.
- **Phase 2 Runtime Bounds**:
  - Base Estimated Runtime: **2,934.8 seconds** (48.91 min / **0.82 hours**).
  - With +20% Safety Margin: **3,521.8 seconds** (58.70 min / **0.98 hours**).
  - Automated 2x Stop Rule Threshold: **5,869.6 seconds** (97.83 min / **1.63 hours**).
- Both base estimates are well within the 3.5-hour operational ceiling.

---

## AMENDMENT 6 (Adopted 2026-10-14)

> **Pre-Evaluation Blindness Declaration**: Phase 1 evaluation completed successfully with all 53 checkpoint units saved, `manifest.json` generated, and the `exported_models` immutability check strictly passed. No Phase 1 or MLP metric has been unblinded, inspected, or read prior to the adoption of Amendment 6. Amendment 6 restores the original MLP evaluation scope for Phase 2 based strictly on measured, quiet-machine multi-threading timing probes.

### A6.1 Measured MLP Timing Probe & Operational Parameter Selection
Following the completion of Phase 1, an empirical 5-epoch timing probe was conducted on a quiet machine across 6 configurations covering the 10:1 negative subsample for Forward Temporal Holdout (204,512 rows) and 5-Fold Stratified Group K-Fold (361,867 rows) across thread settings:

| Configuration | Rows | Start/End Temp | Fit (5 epochs) | Empirical Rate | Projected 250-Epoch Fit |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Temporal (default threads)** | 204,512 | +92°C -> +95°C | 6.22 s | 1.243 s/epoch | **5.18 min (proj)** |
| **Temporal (threads=1)** | 204,512 | +70°C -> +92°C | 5.25 s | 1.050 s/epoch | **4.38 min (proj)** |
| **Temporal (threads=4)** | 204,512 | +70°C -> +93°C | 5.80 s | 1.159 s/epoch | **4.83 min (proj)** |
| **CV Fold 1 (default threads)** | 361,867 | +69°C -> +97°C | 11.63 s | 2.326 s/epoch | **9.69 min (proj)** |
| **CV Fold 1 (threads=1)** | 361,867 | +73°C -> +89°C | 10.55 s | 2.109 s/epoch | **8.79 min (proj)** |
| **CV Fold 1 (threads=4)** | 361,867 | +97°C -> +100°C | 10.81 s | 2.161 s/epoch | **9.01 min (proj)** |

**Decision Rule Assessment**:
The decision gate pre-registered in the evaluation plan states:
> If under ONE thread setting the projected temporal fit is at most 15 minutes AND the projected CV-fold fit is at most 25 minutes, restore the original MLP scope from Amendments 1 and 3 as Phase 2 with that thread setting as an operational parameter and a recomputed estimate and 2x active-time stop rule.

Under `threads=1`:
- Projected temporal fit is **4.38 minutes** ($\le 15$ min: PASS).
- Projected CV-fold fit is **8.79 minutes** ($\le 25$ min: PASS).
- Single-threaded execution (`OMP_NUM_THREADS=1`, `OPENBLAS_NUM_THREADS=1`, `MKL_NUM_THREADS=1`) eliminates OpenMP lock contention, executing faster while producing substantially lower thermal peaks (+89°C vs +100°C under 4 threads).
- **Operational Parameter Adopted**: Phase 2 shall execute with `threads=1`.

### A6.2 Restored Deep MLP Scope in Phase 2
Phase 2 restores the original MLP evaluation scope from Amendments 1 and 3:
1. **Forward Temporal Holdout**:
   - Evaluated across 3 seeds: `seeds = [42, 43, 44]`.
   - Seed 42 provides the primary point metrics, validation threshold selection, and 1,000 address cluster bootstrap draws.
   - Seeds 43 and 44 provide point metrics to measure random initialization and subsampling spread (reusing seed 42 per §A5.2).
2. **5-Fold Stratified Group K-Fold**:
   - Evaluated on all 5 folds using seed 42.
   - Generates pooled out-of-fold metrics and 1,000 address cluster bootstrap draws.
3. **Leave-Family-Out**:
   - Excluded from Phase 2 (as pre-registered in Amendment 3 §A3.3, which restricted LFO to 6 models: base_rate, 3 single-feature rules, LR, and XGBoost).

Because Grouped CV is fully evaluated, `deep_mlp` is eligible to be compared against all baseline and ensemble models under the full pre-registered comparative criteria in Amendment 2 §A2.2.

### A6.3 Recomputed Phase 2 Runtime Bounds & Automated Active-Time Stop Rule
- **Temporal Holdout Runtime**:
  - Seed 42 fit: ~263s (4.38 min) + eval/pred ~2s + 1,000 bootstrap draws ~35s + calibration/per-year ~2s = ~302s.
  - Seeds 43 and 44 fits: 2 fits $\times$ 263s + test predictions/eval ~4s = ~530s.
  - Subtotal Temporal: **832 seconds** (~13.87 min / 0.23 hours).
- **5-Fold Stratified Group K-Fold Runtime**:
  - 5 fold fits: 5 $\times$ 527s (8.79 min) = 2,635s (~43.9 min).
  - Pooled OOF predictions & metrics: ~2s.
  - 1,000 address cluster bootstrap draws on pooled OOF: ~40s.
  - Subtotal Group CV: **2,677 seconds** (~44.62 min / 0.74 hours).
- **Total Phase 2 Base Estimated Runtime**: **3,509 seconds** (58.48 min / **0.97 hours**).
- **With +20% Safety Margin**: **4,210.8 seconds** (70.18 min / **1.17 hours**).
- **Automated 2x Active-Time Stop Rule Threshold**: **8,421.6 seconds** (140.36 min / **2.34 hours** of active compute time).
  - Active compute time counts CPU execution duration across run segments, excluding power-off/sleep duration. If Phase 2 active compute time exceeds 2.34 hours, execution must be halted immediately (SIGTERM) and reported.
