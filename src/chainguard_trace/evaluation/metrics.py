"""Typed evaluation metrics, calibration metrics, selective prediction, and time-block bootstrap."""

from typing import Any

import numpy as np
from sklearn.metrics import (
    average_precision_score,
    balanced_accuracy_score,
    brier_score_loss,
    matthews_corrcoef,
    roc_auc_score,
)


def filter_known_labels(
    y_true: np.ndarray,
    y_prob: np.ndarray,
    unknown_label: int = -1,
) -> tuple[np.ndarray, np.ndarray, int]:
    """Exclude unknown labels from metric computation and report excluded count."""
    y_true_arr = np.asarray(y_true)
    y_prob_arr = np.asarray(y_prob, dtype=float)
    known_mask = y_true_arr != unknown_label
    excluded_count = int((~known_mask).sum())
    return y_true_arr[known_mask].astype(int), np.clip(y_prob_arr[known_mask], 0.0, 1.0), excluded_count


def average_precision(y_true: np.ndarray, y_prob: np.ndarray) -> float:
    """Compute Average Precision (PR-AUC) for the positive (illicit) class."""
    y_t, y_p, _ = filter_known_labels(y_true, y_prob)
    if len(y_t) == 0:
        return 0.0
    if len(np.unique(y_t)) < 2:
        return float(np.mean(y_t))
    return float(average_precision_score(y_t, y_p))


def false_positive_rate(y_true: np.ndarray, y_prob: np.ndarray, threshold: float = 0.5) -> float:
    """Compute False Positive Rate: FP / (FP + TN)."""
    y_t, y_p, _ = filter_known_labels(y_true, y_prob)
    if len(y_t) == 0:
        return 0.0
    y_pred = (y_p >= threshold).astype(int)
    fp = int(((y_t == 0) & (y_pred == 1)).sum())
    tn = int(((y_t == 0) & (y_pred == 0)).sum())
    return float(fp / (fp + tn)) if (fp + tn) > 0 else 0.0


def matthews_corrcoef_binary(y_true: np.ndarray, y_prob: np.ndarray, threshold: float = 0.5) -> float:
    """Compute Matthews Correlation Coefficient (MCC) at a fixed threshold."""
    y_t, y_p, _ = filter_known_labels(y_true, y_prob)
    if len(y_t) == 0:
        return 0.0
    y_pred = (y_p >= threshold).astype(int)
    if len(np.unique(y_t)) < 2 or len(np.unique(y_pred)) < 2:
        return 0.0
    return float(matthews_corrcoef(y_t, y_pred))


def balanced_accuracy(y_true: np.ndarray, y_prob: np.ndarray, threshold: float = 0.5) -> float:
    """Compute balanced accuracy at a fixed threshold."""
    y_t, y_p, _ = filter_known_labels(y_true, y_prob)
    if len(y_t) == 0:
        return 0.0
    y_pred = (y_p >= threshold).astype(int)
    if len(np.unique(y_t)) < 2:
        return float(np.mean(y_t == y_pred))
    return float(balanced_accuracy_score(y_t, y_pred))


def precision_at_top_k(y_true: np.ndarray, y_prob: np.ndarray, k: int) -> float:
    """Compute precision among the top-k highest-scored instances."""
    if k <= 0:
        raise ValueError("k must be a positive integer")
    y_t, y_p, _ = filter_known_labels(y_true, y_prob)
    if len(y_t) == 0:
        return 0.0
    k_eff = min(k, len(y_t))
    top_idx = np.argsort(y_p, kind="mergesort")[::-1][:k_eff]
    return float(np.mean(y_t[top_idx]))


def brier_score(y_true: np.ndarray, y_prob: np.ndarray) -> float:
    """Compute Brier score for probabilistic predictions."""
    y_t, y_p, _ = filter_known_labels(y_true, y_prob)
    if len(y_t) == 0:
        return 0.0
    return float(brier_score_loss(y_t, y_p))


def expected_calibration_error(
    y_true: np.ndarray,
    y_prob: np.ndarray,
    n_bins: int = 10,
) -> float:
    """Compute Expected Calibration Error (ECE) over equal-width probability bins."""
    if n_bins <= 0:
        raise ValueError("n_bins must be positive")
    y_t, y_p, _ = filter_known_labels(y_true, y_prob)
    n = len(y_t)
    if n == 0:
        return 0.0

    bin_edges = np.linspace(0.0, 1.0, n_bins + 1)
    ece = 0.0
    for i in range(n_bins):
        low, high = bin_edges[i], bin_edges[i + 1]
        if i == n_bins - 1:
            mask = (y_p >= low) & (y_p <= high)
        else:
            mask = (y_p >= low) & (y_p < high)
        count = int(mask.sum())
        if count > 0:
            avg_conf = float(np.mean(y_p[mask]))
            avg_acc = float(np.mean(y_t[mask]))
            ece += (count / n) * abs(avg_acc - avg_conf)
    return float(ece)


def selective_risk_coverage(
    y_true: np.ndarray,
    y_prob: np.ndarray,
    abstain_mask: np.ndarray,
    threshold: float = 0.5,
) -> dict[str, float]:
    """
    Compute coverage and selective risk (error rate on predicted cases)
    given an abstention mask (True = abstain, False = predict).
    """
    y_t_raw = np.asarray(y_true)
    y_p_raw = np.asarray(y_prob, dtype=float)
    abs_raw = np.asarray(abstain_mask, dtype=bool)
    known = y_t_raw != -1
    y_t = y_t_raw[known].astype(int)
    y_p = np.clip(y_p_raw[known], 0.0, 1.0)
    abs_m = abs_raw[known]

    n = len(y_t)
    if n == 0:
        return {"coverage": 0.0, "selective_risk": 0.0, "always_predict_risk": 0.0, "predicted_count": 0}

    y_pred = (y_p >= threshold).astype(int)
    always_risk = float(np.mean(y_pred != y_t))

    pred_mask = ~abs_m
    pred_count = int(pred_mask.sum())
    coverage = float(pred_count / n)
    if pred_count == 0:
        selective_risk = 0.0
    else:
        selective_risk = float(np.mean(y_pred[pred_mask] != y_t[pred_mask]))

    return {
        "coverage": coverage,
        "selective_risk": selective_risk,
        "always_predict_risk": always_risk,
        "predicted_count": pred_count,
    }


def compute_full_metrics(
    y_true: np.ndarray,
    y_prob: np.ndarray,
    threshold: float = 0.5,
    top_k: int = 50,
) -> dict[str, Any]:
    """Compute the full ChainGuard-TRACE evaluation metric suite, excluding unknown (-1) labels."""
    y_t, y_p, excluded = filter_known_labels(y_true, y_prob)
    n = len(y_t)
    if n == 0:
        return {
            "sample_count": 0,
            "excluded_unknown_count": excluded,
            "illicit_count": 0,
            "base_rate": 0.0,
            "average_precision": 0.0,
            "roc_auc": 0.5,
            "precision": 0.0,
            "recall": 0.0,
            "f1": 0.0,
            "mcc": 0.0,
            "balanced_accuracy": 0.0,
            "fpr": 0.0,
            "precision_at_top_k": 0.0,
            "alerts_per_1000": 0.0,
            "brier_score": 0.0,
            "ece": 0.0,
            "threshold": float(threshold),
        }

    y_pred = (y_p >= threshold).astype(int)
    tp = int(((y_t == 1) & (y_pred == 1)).sum())
    fp = int(((y_t == 0) & (y_pred == 1)).sum())
    fn = int(((y_t == 1) & (y_pred == 0)).sum())

    precision = float(tp / (tp + fp)) if (tp + fp) > 0 else 0.0
    recall = float(tp / (tp + fn)) if (tp + fn) > 0 else 0.0
    f1 = float(2 * precision * recall / (precision + recall)) if (precision + recall) > 0 else 0.0
    roc = float(roc_auc_score(y_t, y_p)) if len(np.unique(y_t)) > 1 else 0.5

    return {
        "sample_count": n,
        "excluded_unknown_count": excluded,
        "illicit_count": int(y_t.sum()),
        "base_rate": float(np.mean(y_t)),
        "average_precision": average_precision(y_t, y_p),
        "roc_auc": roc,
        "precision": precision,
        "recall": recall,
        "f1": f1,
        "mcc": matthews_corrcoef_binary(y_t, y_p, threshold=threshold),
        "balanced_accuracy": balanced_accuracy(y_t, y_p, threshold=threshold),
        "fpr": false_positive_rate(y_t, y_p, threshold=threshold),
        "precision_at_top_k": precision_at_top_k(y_t, y_p, k=top_k),
        "alerts_per_1000": float((y_pred.sum() / n) * 1000.0),
        "brier_score": brier_score(y_t, y_p),
        "ece": expected_calibration_error(y_t, y_p),
        "threshold": float(threshold),
    }


def time_block_bootstrap(
    y_true: np.ndarray,
    y_prob: np.ndarray,
    time_steps: np.ndarray,
    threshold: float = 0.5,
    n_bootstraps: int = 500,
    seed: int = 42,
) -> dict[str, dict[str, float]]:
    """
    Time-block bootstrap resampling whole time steps to compute 95% CIs
    for average_precision, f1, and brier_score.
    """
    y_t_raw = np.asarray(y_true)
    y_p_raw = np.asarray(y_prob, dtype=float)
    steps_raw = np.asarray(time_steps)
    known = y_t_raw != -1
    y_t = y_t_raw[known].astype(int)
    y_p = np.clip(y_p_raw[known], 0.0, 1.0)
    steps = steps_raw[known]

    unique_steps = np.unique(steps)
    if len(unique_steps) == 0:
        return {}

    step_indices: list[np.ndarray] = [np.where(steps == s)[0] for s in unique_steps]
    rng = np.random.default_rng(seed)

    ap_vals: list[float] = []
    f1_vals: list[float] = []
    brier_vals: list[float] = []

    for _ in range(n_bootstraps):
        sampled_blocks = rng.integers(0, len(step_indices), size=len(step_indices))
        idx = np.concatenate([step_indices[b] for b in sampled_blocks])
        yt_b = y_t[idx]
        yp_b = y_p[idx]
        ap_vals.append(average_precision(yt_b, yp_b))
        brier_vals.append(brier_score(yt_b, yp_b))
        y_pred_b = (yp_b >= threshold).astype(int)
        tp = int(((yt_b == 1) & (y_pred_b == 1)).sum())
        fp = int(((yt_b == 0) & (y_pred_b == 1)).sum())
        fn = int(((yt_b == 1) & (y_pred_b == 0)).sum())
        prec = tp / (tp + fp) if (tp + fp) > 0 else 0.0
        rec = tp / (tp + fn) if (tp + fn) > 0 else 0.0
        f1_vals.append((2 * prec * rec / (prec + rec)) if (prec + rec) > 0 else 0.0)

    def _ci(vals: list[float]) -> dict[str, float]:
        arr = np.asarray(vals, dtype=float)
        return {
            "mean": float(np.mean(arr)),
            "std": float(np.std(arr)),
            "ci_low": float(np.quantile(arr, 0.025)),
            "ci_high": float(np.quantile(arr, 0.975)),
        }

    return {
        "average_precision": _ci(ap_vals),
        "f1": _ci(f1_vals),
        "brier_score": _ci(brier_vals),
    }
