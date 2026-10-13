"""
Candidate model definitions and factory functions for Engine W.
Protocol specification: docs/EVAL_PROTOCOL_engine_w.md §5 & §A1.7
"""

from typing import Dict, Any, List, Optional
import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator, ClassifierMixin
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.tree import DecisionTreeClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.neural_network import MLPClassifier
from xgboost import XGBClassifier


class BaseRateClassifier(BaseEstimator, ClassifierMixin):
    """
    Baseline 1: Outputs constant training prevalence pi_train.
    PR-AUC equals prevalence, ROC-AUC equals 0.5.
    """
    def __init__(self):
        self.classes_ = np.array([0, 1])
        self.pi_: float = 0.0

    def fit(self, X, y):
        y_arr = np.asarray(y)
        self.pi_ = float(np.mean(y_arr))
        return self

    def predict_proba(self, X):
        n = len(X)
        p1 = np.full(n, self.pi_)
        p0 = 1.0 - p1
        return np.column_stack([p0, p1])

    def predict(self, X):
        return (self.predict_proba(X)[:, 1] >= 0.5).astype(int)


class SingleFeatureRuleClassifier(BaseEstimator, ClassifierMixin):
    """
    Baseline 2: Single-feature heuristic rule learner.
    Learns threshold and direction via a single-split decision stump on training data.
    """
    def __init__(self, feature_name: str, random_state: int = 42):
        self.feature_name = feature_name
        self.random_state = random_state
        self.classes_ = np.array([0, 1])
        self.stump_: Optional[DecisionTreeClassifier] = None
        self.feature_idx_: Optional[int] = None
        self.threshold_: float = 0.0
        self.direction_: str = ""

    def fit(self, X, y):
        if isinstance(X, pd.DataFrame):
            x_col = X[[self.feature_name]].values
        else:
            # Assume 1D or single column array
            x_col = np.asarray(X)
            if x_col.ndim == 1:
                x_col = x_col.reshape(-1, 1)

        self.stump_ = DecisionTreeClassifier(
            max_depth=1,
            class_weight="balanced",
            random_state=self.random_state
        )
        self.stump_.fit(x_col, y)
        self.threshold_ = float(self.stump_.tree_.threshold[0])
        # Determine direction based on class probabilities in left leaf (<= threshold) vs right leaf (> threshold)
        left_val = self.stump_.tree_.value[1][0]
        right_val = self.stump_.tree_.value[2][0]
        left_pos_ratio = left_val[1] / max(1e-9, left_val.sum()) if len(left_val) > 1 else 0
        right_pos_ratio = right_val[1] / max(1e-9, right_val.sum()) if len(right_val) > 1 else 0

        self.direction_ = ">" if right_pos_ratio > left_pos_ratio else "<="
        return self

    def predict_proba(self, X):
        if isinstance(X, pd.DataFrame):
            x_col = X[[self.feature_name]].values
        else:
            x_col = np.asarray(X)
            if x_col.ndim == 1:
                x_col = x_col.reshape(-1, 1)
        return self.stump_.predict_proba(x_col)

    def predict(self, X):
        return (self.predict_proba(X)[:, 1] >= 0.5).astype(int)


def create_logistic_regression(seed: int = 42) -> Pipeline:
    """
    Linear baseline with StandardScaler and balanced class weights.
    """
    return Pipeline([
        ('scaler', StandardScaler()),
        ('clf', LogisticRegression(
            C=1.0,
            penalty='l2',
            class_weight='balanced',
            max_iter=1000,
            random_state=seed
        ))
    ])


def create_decision_tree(seed: int = 42) -> DecisionTreeClassifier:
    """
    Decision tree: max_depth=6, min_samples_leaf=50, class_weight='balanced'.
    """
    return DecisionTreeClassifier(
        max_depth=6,
        min_samples_leaf=50,
        class_weight='balanced',
        random_state=seed
    )


def create_random_forest(seed: int = 42) -> RandomForestClassifier:
    """
    Random Forest: n_estimators=100, max_depth=12, min_samples_leaf=20, class_weight='balanced'.
    """
    return RandomForestClassifier(
        n_estimators=100,
        max_depth=12,
        min_samples_leaf=20,
        class_weight='balanced',
        n_jobs=-1,
        random_state=seed
    )


def create_xgboost(
    seed: int = 42,
    scale_pos_weight: Optional[float] = None
) -> XGBClassifier:
    """
    XGBoost: n_estimators=150, max_depth=6, learning_rate=0.05,
    subsample=0.8, colsample_bytree=0.8, scale_pos_weight=N_neg/N_pos.
    """
    spw = scale_pos_weight if scale_pos_weight is not None else 1.0
    return XGBClassifier(
        n_estimators=150,
        max_depth=6,
        learning_rate=0.05,
        subsample=0.8,
        colsample_bytree=0.8,
        scale_pos_weight=spw,
        n_jobs=-1,
        random_state=seed,
        eval_metric='logloss'
    )


class BalancedMLPClassifier(BaseEstimator, ClassifierMixin):
    """
    MLP Classifier with deterministic 10:1 negative subsampling and prior-shift correction.
    Required because scikit-learn 1.5.2 MLPClassifier lacks sample_weight/class_weight.
    Protocol specification: EVAL_PROTOCOL_engine_w.md §A1.2 & §A2.1.
    """
    def __init__(self, random_state: int = 42, neg_pos_ratio: int = 10):
        self.random_state = random_state
        self.neg_pos_ratio = neg_pos_ratio
        self.classes_ = np.array([0, 1])
        self.pipeline_ = None
        self.pi_train_ = 0.0
        self.pi_subsample_ = 0.0

    def fit(self, X, y):
        X_arr = X.values if isinstance(X, pd.DataFrame) else np.asarray(X)
        y_arr = np.asarray(y).astype(int)

        n_total = len(y_arr)
        pos_indices = np.where(y_arr == 1)[0]
        neg_indices = np.where(y_arr == 0)[0]
        n_pos = len(pos_indices)
        n_neg = len(neg_indices)

        self.pi_train_ = float(n_pos / max(1, n_total))

        if n_pos == 0 or n_neg == 0:
            self.pi_subsample_ = self.pi_train_
            self.pipeline_ = Pipeline([
                ('scaler', StandardScaler()),
                ('clf', MLPClassifier(
                    hidden_layer_sizes=(128, 64, 32),
                    activation='relu',
                    solver='adam',
                    alpha=0.0001,
                    max_iter=250,
                    random_state=self.random_state
                ))
            ])
            self.pipeline_.fit(X_arr, y_arr)
            return self

        n_neg_sample = min(n_neg, n_pos * self.neg_pos_ratio)
        rng = np.random.default_rng(self.random_state)
        sampled_neg = rng.choice(neg_indices, size=n_neg_sample, replace=False)

        sub_indices = np.sort(np.concatenate([pos_indices, sampled_neg]))
        X_sub = X_arr[sub_indices]
        y_sub = y_arr[sub_indices]

        self.pi_subsample_ = float(n_pos / len(sub_indices))

        self.pipeline_ = Pipeline([
            ('scaler', StandardScaler()),
            ('clf', MLPClassifier(
                hidden_layer_sizes=(128, 64, 32),
                activation='relu',
                solver='adam',
                alpha=0.0001,
                max_iter=250,
                random_state=self.random_state
            ))
        ])
        self.pipeline_.fit(X_sub, y_sub)
        return self

    def predict_proba(self, X):
        X_arr = X.values if isinstance(X, pd.DataFrame) else np.asarray(X)
        raw_probs = self.pipeline_.predict_proba(X_arr)[:, 1]
        raw_probs = np.clip(raw_probs, 1e-7, 1.0 - 1e-7)

        # Prior-shift correction:
        log_odds_raw = np.log(raw_probs / (1.0 - raw_probs))
        logit_sub = np.log(self.pi_subsample_ / (1.0 - self.pi_subsample_))
        logit_train = np.log(self.pi_train_ / (1.0 - self.pi_train_))

        adjusted_log_odds = log_odds_raw - logit_sub + logit_train
        p_corrected = 1.0 / (1.0 + np.exp(-adjusted_log_odds))

        return np.column_stack([1.0 - p_corrected, p_corrected])

    def predict(self, X):
        return (self.predict_proba(X)[:, 1] >= 0.5).astype(int)


def create_deep_mlp(seed: int = 42) -> BalancedMLPClassifier:
    """
    Deep MLP candidate with 10:1 negative subsampling and prior-shift correction.
    """
    return BalancedMLPClassifier(random_state=seed, neg_pos_ratio=10)


def get_models(
    seed: int = 42,
    y_train: Optional[np.ndarray] = None
) -> Dict[str, Any]:
    """
    Returns candidate models and baselines keyed by model name.
    """
    spw = 1.0
    if y_train is not None:
        num_pos = int((y_train == 1).sum())
        num_neg = int((y_train == 0).sum())
        if num_pos > 0:
            spw = float(num_neg / num_pos)

    return {
        "base_rate": BaseRateClassifier(),
        "rule_looped": SingleFeatureRuleClassifier("looped", random_state=seed),
        "rule_count": SingleFeatureRuleClassifier("count", random_state=seed),
        "rule_income": SingleFeatureRuleClassifier("income", random_state=seed),
        "logistic_regression": create_logistic_regression(seed=seed),
        "decision_tree": create_decision_tree(seed=seed),
        "random_forest": create_random_forest(seed=seed),
        "xgboost": create_xgboost(seed=seed, scale_pos_weight=spw),
        "deep_mlp": create_deep_mlp(seed=seed),
    }

