"""Rung 0 and Rung 2 tabular baselines with multi-seed execution."""

from collections.abc import Sequence
from typing import Any

import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from xgboost import XGBClassifier

from src.chainguard_trace.calibration.calibrators import PlattCalibrator
from src.chainguard_trace.evaluation.metrics import compute_full_metrics
from src.training.evaluate import find_optimal_thresholds


def run_tabular_baselines(
    X_train: np.ndarray,
    y_train: np.ndarray,
    X_val: np.ndarray,
    y_val: np.ndarray,
    X_test: np.ndarray,
    y_test: np.ndarray,
    seeds: Sequence[int] = (42, 43, 44, 45, 46),
) -> dict[str, Any]:
    """
    Run Rung 0 (base_rate) and Rung 2 (logistic_regression, random_forest, xgboost)
    across multiple seeds using validation-only threshold selection.
    """
    results: dict[str, list[dict[str, Any]]] = {
        "base_rate": [],
        "logistic_regression": [],
        "random_forest": [],
        "xgboost": [],
    }

    # Rung 0: Base-rate predictor (deterministic)
    base_rate = float(np.mean(y_train)) if len(y_train) > 0 else 0.0
    val_probs_br = np.full(len(y_val), base_rate, dtype=float)
    test_probs_br = np.full(len(y_test), base_rate, dtype=float)
    tau_br = find_optimal_thresholds(y_val, val_probs_br)["tau_star"] if len(np.unique(y_val)) > 1 else 0.5
    results["base_rate"].append(compute_full_metrics(y_test, test_probs_br, threshold=tau_br))

    neg = int((y_train == 0).sum())
    pos = int((y_train == 1).sum())
    scale_pos_weight = float(neg / max(pos, 1))

    has_both_val = len(np.unique(y_val)) > 1
    for seed in seeds:
        builders = {
            "logistic_regression": LogisticRegression(
                max_iter=500, class_weight="balanced", solver="lbfgs", random_state=seed
            ),
            "random_forest": RandomForestClassifier(
                n_estimators=100, class_weight="balanced", random_state=seed, n_jobs=-1
            ),
            "xgboost": XGBClassifier(
                n_estimators=150,
                max_depth=6,
                learning_rate=0.08,
                scale_pos_weight=scale_pos_weight,
                early_stopping_rounds=20 if has_both_val else None,
                random_state=seed,
                n_jobs=-1,
                eval_metric="aucpr",
            ),
        }
        for name, clf in builders.items():
            if name == "xgboost":
                if has_both_val:
                    clf.fit(X_train, y_train, eval_set=[(X_val, y_val)], verbose=False)
                else:
                    clf.fit(X_train, y_train)
                val_probs = clf.predict_proba(X_val)[:, 1]
                test_probs = clf.predict_proba(X_test)[:, 1]
            else:
                X_tr_fin = np.nan_to_num(X_train)
                X_va_fin = np.nan_to_num(X_val)
                X_te_fin = np.nan_to_num(X_test)
                clf.fit(X_tr_fin, y_train)
                val_probs = clf.predict_proba(X_va_fin)[:, 1]
                test_probs = clf.predict_proba(X_te_fin)[:, 1]
            if has_both_val and len(y_val) >= 10:
                cal = PlattCalibrator().fit(val_probs, y_val)
                val_cal = cal.predict(val_probs)
                test_cal = cal.predict(test_probs)
            else:
                val_cal, test_cal = val_probs, test_probs
            tau = find_optimal_thresholds(y_val, val_cal)["tau_star"] if has_both_val else 0.5
            m = compute_full_metrics(y_test, test_cal, threshold=tau)
            m["seed"] = int(seed)
            results[name].append(m)

    summary: dict[str, Any] = {}
    for name, runs in results.items():
        aps = [r["average_precision"] for r in runs]
        f1s = [r["f1"] for r in runs]
        summary[name] = {
            "runs": runs,
            "ap_mean": float(np.mean(aps)),
            "ap_std": float(np.std(aps)),
            "f1_mean": float(np.mean(f1s)),
            "f1_std": float(np.std(f1s)),
        }
    return summary
