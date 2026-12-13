"""Regression tests locking fixed-seed metric invariants on synthetic fixtures."""

import numpy as np

from src.chainguard_trace.evaluation.metrics import compute_full_metrics


def test_regression_metrics_exclude_unknown_and_match_reference() -> None:
    y_true = np.array([1, 0, 1, 0, 0, -1, -1])
    y_prob = np.array([0.9, 0.8, 0.4, 0.2, 0.1, 0.99, 0.01])
    m = compute_full_metrics(y_true, y_prob, threshold=0.5, top_k=2)
    assert m["sample_count"] == 5
    assert m["excluded_unknown_count"] == 2
    assert abs(m["average_precision"] - (5.0 / 6.0)) < 1e-6
    assert abs(m["brier_score"] - 0.212) < 1e-6
