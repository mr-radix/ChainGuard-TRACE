# Evaluation Protocol: Engine W (BitcoinHeist Ransomware Address Scoring)

- **Document Version**: 1.0.0
- **Status**: FROZEN PRE-EVALUATION PROTOCOL (Binding Specification)
- **Engine**: Engine W (Wallet / BitcoinHeist Tabular Feature Classifier)
- **Task**: Binary classification of Bitcoin addresses as `white` (0, non-ransomware) vs `ransomware` (1)
- **Primary Metric**: PR-AUC (Precision-Recall Area Under Curve / Average Precision) on pooled out-of-fold predictions
- **Protocol Git Commit**: Recorded upon initial commit; any subsequent modifications must be documented as dated amendments with explicit rationale.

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
