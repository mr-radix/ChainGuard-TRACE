"""
Evaluation metrics, address cluster bootstrap, threshold selection, and calibration.
Protocol specification: docs/EVAL_PROTOCOL_engine_w.md §2, §4, §7, §8, §A1.3, §A1.4
"""

from typing import Dict, Any, List, Tuple, Optional
import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score, roc_auc_score, brier_score_loss
from sklearn.linear_model import LogisticRegression


def compute_metrics(
    y_true: np.ndarray,
    y_prob: np.ndarray,
    threshold: float = 0.5,
    sample_weight: Optional[np.ndarray] = None
) -> Dict[str, Any]:
    """
    Computes primary PR-AUC, secondary ROC-AUC, Brier score, and threshold metrics.
    """
    y_true = np.asarray(y_true).astype(int)
    y_prob = np.asarray(y_prob).astype(float)
    y_prob_clipped = np.clip(y_prob, 0.0, 1.0)

    # Base rate
    base_rate = float(np.average(y_true, weights=sample_weight))

    # Ranking metrics
    # If all labels are 0 or 1 in weighted sample, handle gracefully
    unique_labels = np.unique(y_true if sample_weight is None else y_true[sample_weight > 0])
    if len(unique_labels) < 2:
        pr_auc = base_rate
        roc_auc = 0.5
    else:
        pr_auc = float(average_precision_score(y_true, y_prob_clipped, sample_weight=sample_weight))
        roc_auc = float(roc_auc_score(y_true, y_prob_clipped, sample_weight=sample_weight))

    brier = float(brier_score_loss(y_true, y_prob_clipped, sample_weight=sample_weight))

    # Threshold metrics
    y_pred = (y_prob_clipped >= threshold).astype(int)

    if sample_weight is None:
        tp = int(((y_true == 1) & (y_pred == 1)).sum())
        fp = int(((y_true == 0) & (y_pred == 1)).sum())
        tn = int(((y_true == 0) & (y_pred == 0)).sum())
        fn = int(((y_true == 1) & (y_pred == 0)).sum())
    else:
        tp = float(((y_true == 1) & (y_pred == 1) * sample_weight).sum())
        fp = float(((y_true == 0) & (y_pred == 1) * sample_weight).sum())
        tn = float(((y_true == 0) & (y_pred == 0) * sample_weight).sum())
        fn = float(((y_true == 1) & (y_pred == 0) * sample_weight).sum())

    precision = float(tp / (tp + fp)) if (tp + fp) > 0 else 0.0
    recall = float(tp / (tp + fn)) if (tp + fn) > 0 else 0.0
    specificity = float(tn / (tn + fp)) if (tn + fp) > 0 else 0.0
    f1 = float(2 * precision * recall / (precision + recall)) if (precision + recall) > 0 else 0.0

    return {
        "pr_auc": pr_auc,
        "roc_auc": roc_auc,
        "brier_score": brier,
        "base_rate": base_rate,
        "threshold": float(threshold),
        "tp": tp,
        "fp": fp,
        "tn": tn,
        "fn": fn,
        "precision": precision,
        "recall": recall,
        "specificity": specificity,
        "f1": f1,
    }


def find_optimal_thresholds(
    y_true: np.ndarray,
    y_prob: np.ndarray
) -> Dict[str, Any]:
    """
    Selects operational thresholds strictly on training or validation predictions:
      1. tau_star: threshold maximizing F1 score
      2. tau_80: threshold targeting >= 80% recall
    """
    y_true = np.asarray(y_true).astype(int)
    y_prob = np.clip(np.asarray(y_prob).astype(float), 0.0, 1.0)

    candidate_thresholds = np.linspace(0.01, 0.99, 99)

    best_tau_star = 0.5
    best_f1 = -1.0

    tau_80_candidates = []

    for tau in candidate_thresholds:
        y_pred = (y_prob >= tau).astype(int)
        tp = ((y_true == 1) & (y_pred == 1)).sum()
        fp = ((y_true == 0) & (y_pred == 1)).sum()
        fn = ((y_true == 1) & (y_pred == 0)).sum()

        prec = tp / (tp + fp) if (tp + fp) > 0 else 0.0
        rec = tp / (tp + fn) if (tp + fn) > 0 else 0.0
        f1 = (2 * prec * rec / (prec + rec)) if (prec + rec) > 0 else 0.0

        if f1 > best_f1:
            best_f1 = f1
            best_tau_star = float(tau)

        if rec >= 0.80:
            tau_80_candidates.append(float(tau))

    # Highest threshold that still achieves >= 80% recall
    if tau_80_candidates:
        best_tau_80 = float(max(tau_80_candidates))
    else:
        # If model never achieves 80% recall, select lowest threshold tested
        best_tau_80 = float(candidate_thresholds[0])

    metrics_tau_star = compute_metrics(y_true, y_prob, threshold=best_tau_star)
    metrics_tau_80 = compute_metrics(y_true, y_prob, threshold=best_tau_80)

    return {
        "tau_star": best_tau_star,
        "tau_80": best_tau_80,
        "val_metrics_at_tau_star": metrics_tau_star,
        "val_metrics_at_tau_80": metrics_tau_80,
    }


def address_cluster_bootstrap(
    y_true: np.ndarray,
    y_prob: np.ndarray,
    addresses: np.ndarray,
    tau_star: float = 0.5,
    n_bootstraps: int = 1000,
    seed: int = 42
) -> Dict[str, Any]:
    """
    Cluster resampling over unique ADDRESSES using Multinomial address cluster weights.
    Generates 95% confidence intervals ([q_0.025, q_0.975]) for PR-AUC, ROC-AUC, Brier, F1, Recall, Precision.
    """
    y_true = np.asarray(y_true).astype(int)
    y_prob = np.clip(np.asarray(y_prob).astype(float), 0.0, 1.0)
    addresses = np.asarray(addresses)

    unique_addrs, addr_inverse = np.unique(addresses, return_inverse=True)
    c_clusters = len(unique_addrs)

    # Check stability gate (< 30 positive addresses)
    pos_mask = (y_true == 1)
    pos_addrs_count = len(np.unique(addresses[pos_mask]))
    unstable_bootstrap = (pos_addrs_count < 30)

    rng = np.random.default_rng(seed)

    boot_pr_auc = []
    boot_roc_auc = []
    boot_brier = []
    boot_f1 = []
    boot_recall = []
    boot_precision = []

    # Multinomial cluster sampling
    prob_vec = np.ones(c_clusters) / c_clusters

    for _ in range(n_bootstraps):
        cluster_weights = rng.multinomial(c_clusters, prob_vec)
        row_weights = cluster_weights[addr_inverse]

        pos_wt_sum = row_weights[pos_mask].sum()
        neg_wt_sum = row_weights[~pos_mask].sum()

        if pos_wt_sum == 0 or neg_wt_sum == 0:
            continue

        m = compute_metrics(y_true, y_prob, threshold=tau_star, sample_weight=row_weights)
        boot_pr_auc.append(m["pr_auc"])
        boot_roc_auc.append(m["roc_auc"])
        boot_brier.append(m["brier_score"])
        boot_f1.append(m["f1"])
        boot_recall.append(m["recall"])
        boot_precision.append(m["precision"])

    def calc_ci(vals: List[float]) -> Dict[str, float]:
        if not vals:
            return {"mean": 0.0, "std": 0.0, "ci_low": 0.0, "ci_high": 0.0}
        arr = np.array(vals)
        return {
            "mean": float(np.mean(arr)),
            "std": float(np.std(arr)),
            "ci_low": float(np.percentile(arr, 2.5)),
            "ci_high": float(np.percentile(arr, 97.5)),
        }

    return {
        "n_bootstraps": len(boot_pr_auc),
        "unique_addresses": c_clusters,
        "unique_positive_addresses": pos_addrs_count,
        "unstable_bootstrap": unstable_bootstrap,
        "stability_warning": "Bootstrap estimates statistically unstable (< 30 positive addresses)" if unstable_bootstrap else None,
        "pr_auc": calc_ci(boot_pr_auc),
        "roc_auc": calc_ci(boot_roc_auc),
        "brier_score": calc_ci(boot_brier),
        "f1": calc_ci(boot_f1),
        "recall": calc_ci(boot_recall),
        "precision": calc_ci(boot_precision),
    }


def compute_calibration_curve(
    y_true: np.ndarray,
    y_prob: np.ndarray,
    n_bins: int = 10
) -> List[Dict[str, Any]]:
    """
    Computes 10-bin reliability table (mean predicted probability vs true positive fraction).
    """
    y_true = np.asarray(y_true).astype(int)
    y_prob = np.clip(np.asarray(y_prob).astype(float), 0.0, 1.0)

    bins = np.linspace(0.0, 1.0, n_bins + 1)
    bin_assignments = np.digitize(y_prob, bins) - 1

    table = []
    for i in range(n_bins):
        mask = (bin_assignments == i)
        count = int(mask.sum())
        if count > 0:
            mean_pred = float(y_prob[mask].mean())
            fraction_pos = float(y_true[mask].mean())
        else:
            mean_pred = float((bins[i] + bins[i+1]) / 2)
            fraction_pos = 0.0

        table.append({
            "bin": i + 1,
            "bin_range": f"[{bins[i]:.2f}, {bins[i+1]:.2f})",
            "count": count,
            "mean_pred": mean_pred,
            "fraction_pos": fraction_pos,
        })
    return table


def fit_platt_calibrator(
    y_val: np.ndarray,
    p_val: np.ndarray,
    pos_addrs_count: int
) -> Optional[LogisticRegression]:
    """
    Fits post-hoc Platt scaling if and only if positive addresses >= 500.
    Returns None if < 500 per EVAL_PROTOCOL_engine_w.md §7 & A1.3.
    """
    if pos_addrs_count < 500:
        return None

    p_val = np.clip(p_val, 1e-6, 1.0 - 1e-6)
    log_odds = np.log(p_val / (1.0 - p_val)).reshape(-1, 1)

    calibrator = LogisticRegression(C=1.0, solver='lbfgs')
    calibrator.fit(log_odds, y_val)
    return calibrator
