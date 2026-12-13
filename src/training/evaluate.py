"""
Evaluation metrics, address cluster bootstrap, threshold selection, and calibration.
Protocol specification: docs/EVAL_PROTOCOL_engine_w.md §2, §4, §7, §8, §A1.3, §A1.4
"""

from typing import Dict, Any, List, Tuple, Optional
import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score, roc_auc_score, brier_score_loss, auc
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

    tp: float
    fp: float
    tn: float
    fn: float
    if sample_weight is None:
        tp = float(((y_true == 1) & (y_pred == 1)).sum())
        fp = float(((y_true == 0) & (y_pred == 1)).sum())
        tn = float(((y_true == 0) & (y_pred == 0)).sum())
        fn = float(((y_true == 1) & (y_pred == 0)).sum())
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
    Optimized via pre-sorted cumulative sums matching scikit-learn binary classification curve exactly (< 1e-10).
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

    # Pre-sort arrays once by predicted score descending (stable mergesort)
    desc_idx = np.argsort(y_prob, kind="mergesort")[::-1]
    y_score_s = y_prob[desc_idx]
    y_true_s = y_true[desc_idx]
    addr_inv_s = addr_inverse[desc_idx]

    # Pre-compute distinct score threshold boundaries (identically matching sklearn _binary_clf_curve)
    distinct_value_indices = np.where(np.diff(y_score_s))[0]
    threshold_idxs = np.r_[distinct_value_indices, y_true_s.size - 1]
    is_constant_score = (len(threshold_idxs) <= 1)

    # Pre-compute masks for threshold metrics at tau_star and squared errors for Brier score
    y_pred_s = (y_score_s >= tau_star).astype(int)
    tp_mask_s = (y_true_s == 1) & (y_pred_s == 1)
    fp_mask_s = (y_true_s == 0) & (y_pred_s == 1)
    fn_mask_s = (y_true_s == 1) & (y_pred_s == 0)
    sq_err_s = (y_score_s - y_true_s) ** 2

    boot_pr_auc = []
    boot_roc_auc = []
    boot_brier = []
    boot_f1 = []
    boot_recall = []
    boot_precision = []

    prob_vec = np.ones(c_clusters) / c_clusters

    for _ in range(n_bootstraps):
        cluster_weights = rng.multinomial(c_clusters, prob_vec)
        w_s = cluster_weights[addr_inv_s]

        # Vectorized cumsum at distinct threshold indices
        w_cum = np.cumsum(w_s, dtype=np.float64)[threshold_idxs]
        tps = np.cumsum(y_true_s * w_s, dtype=np.float64)[threshold_idxs]
        total_pos = tps[-1]
        fps = w_cum - tps
        total_neg = fps[-1]

        if total_pos <= 0 or total_neg <= 0:
            continue

        total_w = total_pos + total_neg

        # 1. Ranking metrics
        if is_constant_score:
            pr_auc = float(total_pos / total_w)
            roc_auc = 0.5
        else:
            fpr = np.r_[0.0, fps / total_neg]
            tpr = np.r_[0.0, tps / total_pos]
            roc_auc = float(auc(fpr, tpr))

            ps = tps + fps
            precision = np.zeros_like(tps, dtype=np.float64)
            np.divide(tps, ps, out=precision, where=(ps != 0))
            recall = tps / total_pos
            sl = slice(None, None, -1)
            prec_curve = np.hstack((precision[sl], 1))
            rec_curve = np.hstack((recall[sl], 0))
            pr_auc = float(-np.sum(np.diff(rec_curve) * prec_curve[:-1]))

        # 2. Brier score
        brier = float(np.sum(sq_err_s * w_s) / total_w)

        # 3. Threshold metrics at tau_star
        tp_w = float(np.sum(w_s[tp_mask_s]))
        fp_w = float(np.sum(w_s[fp_mask_s]))
        fn_w = float(np.sum(w_s[fn_mask_s]))

        prec_th = tp_w / (tp_w + fp_w) if (tp_w + fp_w) > 0 else 0.0
        rec_th = tp_w / (tp_w + fn_w) if (tp_w + fn_w) > 0 else 0.0
        f1_th = (2 * prec_th * rec_th) / (prec_th + rec_th) if (prec_th + rec_th) > 0 else 0.0

        boot_pr_auc.append(pr_auc)
        boot_roc_auc.append(roc_auc)
        boot_brier.append(brier)
        boot_f1.append(f1_th)
        boot_recall.append(rec_th)
        boot_precision.append(prec_th)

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
