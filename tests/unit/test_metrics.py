"""Hand-computed unit tests for ChainGuard-TRACE evaluation metrics (Task 0.11)."""

import numpy as np
import pytest

from src.chainguard_trace.evaluation.metrics import (
    average_precision,
    balanced_accuracy,
    brier_score,
    compute_full_metrics,
    expected_calibration_error,
    false_positive_rate,
    matthews_corrcoef_binary,
    precision_at_top_k,
    selective_risk_coverage,
)


def test_average_precision_hand_computed():
    # Sorted descending by score: y=[1, 0, 1, 0] at scores [0.9, 0.8, 0.7, 0.1]
    # AP = (1/1 + 2/3) / 2 = 5/6 = 0.833333...
    y_true = np.array([0, 1, 0, 1])
    y_prob = np.array([0.1, 0.9, 0.8, 0.7])
    assert np.isclose(average_precision(y_true, y_prob), 5.0 / 6.0, atol=1e-6)


def test_fpr_and_mcc_hand_computed():
    # TP=2, FP=1, TN=1, FN=0
    # FPR = FP / (FP + TN) = 1 / 2 = 0.5
    # MCC = (2*1 - 1*0) / sqrt(3 * 2 * 2 * 1) = 2 / sqrt(12) = 1 / sqrt(3)
    y_true = np.array([1, 1, 0, 0])
    y_prob = np.array([0.9, 0.6, 0.7, 0.2])
    assert np.isclose(false_positive_rate(y_true, y_prob, threshold=0.5), 0.5, atol=1e-6)
    assert np.isclose(matthews_corrcoef_binary(y_true, y_prob, threshold=0.5), 1.0 / np.sqrt(3.0), atol=1e-6)
    assert np.isclose(balanced_accuracy(y_true, y_prob, threshold=0.5), 0.75, atol=1e-6)


def test_precision_at_top_k_hand_computed():
    y_true = np.array([0, 1, 0, 1, 1])
    y_prob = np.array([0.1, 0.95, 0.85, 0.75, 0.2])
    # Top 2 scores: idx 1 (y=1), idx 2 (y=0) -> 0.5
    assert np.isclose(precision_at_top_k(y_true, y_prob, k=2), 0.5, atol=1e-6)
    # Top 3 scores: idx 1 (1), idx 2 (0), idx 3 (1) -> 2/3
    assert np.isclose(precision_at_top_k(y_true, y_prob, k=3), 2.0 / 3.0, atol=1e-6)
    with pytest.raises(ValueError):
        precision_at_top_k(y_true, y_prob, k=0)


def test_brier_and_ece_hand_computed():
    y_true = np.array([1, 0])
    y_prob = np.array([0.8, 0.2])
    # Brier = ((1 - 0.8)^2 + (0 - 0.2)^2) / 2 = 0.04
    assert np.isclose(brier_score(y_true, y_prob), 0.04, atol=1e-6)
    # Bin [0.2, 0.3): conf=0.2, acc=0.0 -> |0.0 - 0.2| = 0.2
    # Bin [0.8, 0.9): conf=0.8, acc=1.0 -> |1.0 - 0.8| = 0.2
    # ECE = 0.5*0.2 + 0.5*0.2 = 0.2
    assert np.isclose(expected_calibration_error(y_true, y_prob, n_bins=10), 0.2, atol=1e-6)


def test_unknown_labels_excluded_from_metrics():
    y_true = np.array([1, 0, -1, -1])
    y_prob = np.array([0.9, 0.1, 0.99, 0.99])
    m = compute_full_metrics(y_true, y_prob, threshold=0.5, top_k=2)
    assert m["sample_count"] == 2
    assert m["excluded_unknown_count"] == 2
    assert m["average_precision"] == 1.0
    assert m["f1"] == 1.0


def test_selective_risk_coverage():
    y_true = np.array([1, 0, 1, 0])
    y_prob = np.array([0.9, 0.1, 0.4, 0.6])
    # At threshold 0.5: always_predict errors at idx 2 and idx 3 -> 0.5
    # Abstain on mid-range (idx 2, 3) -> coverage 0.5, selective_risk 0.0
    abstain = np.array([False, False, True, True])
    res = selective_risk_coverage(y_true, y_prob, abstain, threshold=0.5)
    assert res["coverage"] == 0.5
    assert res["selective_risk"] == 0.0
    assert res["always_predict_risk"] == 0.5
