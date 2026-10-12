"""
Unit tests for Engine W training and evaluation pipeline.
Protocol specification: docs/EVAL_PROTOCOL_engine_w.md
"""

import os
import shutil
import tempfile
import pytest
import numpy as np
import pandas as pd

from src.training.data import (
    verify_environment,
    DEFAULT_FEATURE_COLS,
    get_group_kfold_splits,
    get_temporal_splits,
    get_leave_family_out_splits,
    ELIGIBLE_FAMILIES,
)
from src.training.models import (
    BaseRateClassifier,
    SingleFeatureRuleClassifier,
    get_models,
)
from src.training.evaluate import (
    compute_metrics,
    find_optimal_thresholds,
    address_cluster_bootstrap,
    compute_calibration_curve,
    fit_platt_calibrator,
)
from src.training.pipeline import (
    run_pipeline,
    snapshot_exported_models,
    verify_exported_models_unchanged,
)


def test_environment_verification():
    env = verify_environment()
    assert env["scikit-learn"] == "1.5.2"
    assert env["numpy"] == "2.1.3"
    assert env["xgboost"] == "2.1.3"
    assert env["pandas"] == "2.2.3"
    assert env["python"].startswith("3.12")


def test_feature_cols_contract():
    assert len(DEFAULT_FEATURE_COLS) == 15
    for expected in ['length', 'weight', 'count', 'looped', 'neighbors', 'income']:
        assert expected in DEFAULT_FEATURE_COLS


def test_base_rate_classifier():
    clf = BaseRateClassifier()
    y = np.array([0, 0, 0, 1, 0])
    X = np.ones((5, 2))
    clf.fit(X, y)
    probs = clf.predict_proba(X)
    assert np.isclose(clf.pi_, 0.2)
    assert np.allclose(probs[:, 1], 0.2)
    assert np.allclose(probs[:, 0], 0.8)


def test_single_feature_rule_classifier():
    df = pd.DataFrame({
        "income": [10.0, 20.0, 30.0, 100.0, 200.0, 300.0],
        "target": [0, 0, 0, 1, 1, 1]
    })
    clf = SingleFeatureRuleClassifier("income", random_state=42)
    clf.fit(df, df["target"].values)
    assert hasattr(clf, "threshold_")
    assert 30.0 <= clf.threshold_ <= 100.0
    preds = clf.predict(df)
    assert (preds == df["target"].values).all()


def test_compute_metrics():
    y_true = np.array([0, 1, 0, 1])
    y_prob = np.array([0.1, 0.9, 0.2, 0.8])
    m = compute_metrics(y_true, y_prob, threshold=0.5)
    assert m["pr_auc"] == 1.0
    assert m["roc_auc"] == 1.0
    assert m["tp"] == 2
    assert m["fp"] == 0
    assert m["tn"] == 2
    assert m["fn"] == 0
    assert m["precision"] == 1.0
    assert m["recall"] == 1.0
    assert m["f1"] == 1.0


def test_find_optimal_thresholds():
    y_true = np.array([0, 0, 0, 0, 1, 1, 1, 1])
    y_prob = np.array([0.1, 0.2, 0.3, 0.4, 0.6, 0.7, 0.8, 0.9])
    res = find_optimal_thresholds(y_true, y_prob)
    assert 0.4 < res["tau_star"] <= 0.6
    assert res["val_metrics_at_tau_star"]["f1"] == 1.0
    assert res["val_metrics_at_tau_80"]["recall"] >= 0.80


def test_address_cluster_bootstrap():
    np.random.seed(42)
    N = 200
    addresses = np.array([f"addr_{i % 50}" for i in range(N)])
    y_true = np.zeros(N, dtype=int)
    # Give 5 addresses positive labels (each has 4 rows -> 20 rows, 5 positive addresses)
    for i in range(5):
        y_true[addresses == f"addr_{i}"] = 1

    y_prob = np.clip(y_true * 0.7 + np.random.normal(0, 0.1, N), 0, 1)

    boot = address_cluster_bootstrap(
        y_true=y_true,
        y_prob=y_prob,
        addresses=addresses,
        tau_star=0.5,
        n_bootstraps=100,
        seed=42
    )

    assert boot["unique_addresses"] == 50
    assert boot["unique_positive_addresses"] == 5
    assert boot["unstable_bootstrap"] is True  # < 30 positive addresses
    assert "pr_auc" in boot
    assert "ci_low" in boot["pr_auc"]
    assert "ci_high" in boot["pr_auc"]
    assert boot["pr_auc"]["ci_low"] <= boot["pr_auc"]["ci_high"]


def test_group_kfold_zero_leakage():
    # 30 unique addresses, 10 transactions each = 300 rows
    np.random.seed(42)
    addrs = [f"1A1zP1eP5QGefi2DMPTfTL5SLmv7Divf{i:02d}" for i in range(30)]
    rows = []
    for a in addrs:
        is_pos = 1 if int(a[-2:]) < 6 else 0
        for _ in range(10):
            rows.append({
                "address": a,
                "income": np.random.exponential(100),
                "is_ransomware": is_pos,
                "label": "cerber" if is_pos else "white"
            })
    df = pd.DataFrame(rows)

    folds = list(get_group_kfold_splits(df, n_splits=5, seed=42))
    assert len(folds) == 5

    for train_idx, val_idx, stats in folds:
        train_addrs = set(df.iloc[train_idx]["address"])
        val_addrs = set(df.iloc[val_idx]["address"])
        assert len(train_addrs & val_addrs) == 0


def test_temporal_splits_zero_leakage_and_purge():
    # Simulate years 2011 to 2017
    # Introduce an address that appears in both 2012 and 2016 to test purging
    rows = [
        # Train (2012)
        {"address": "addr_train_only", "year": 2012, "is_ransomware": 1, "label": "CryptoLocker"},
        {"address": "addr_shared_leak", "year": 2012, "is_ransomware": 1, "label": "CryptoLocker"},
        # Val (2015)
        {"address": "addr_val_only", "year": 2015, "is_ransomware": 1, "label": "CryptoTorLocker2015"},
        {"address": "addr_train_only", "year": 2015, "is_ransomware": 1, "label": "CryptoTorLocker2015"},  # should be purged from val!
        # Test (2016)
        {"address": "addr_test_only", "year": 2016, "is_ransomware": 1, "label": "Cerber"},
        {"address": "addr_shared_leak", "year": 2016, "is_ransomware": 1, "label": "Cerber"},  # should be purged from test!
        {"address": "addr_white", "year": 2016, "is_ransomware": 0, "label": "white"},
        # Year 2018 (should be excluded)
        {"address": "addr_2018", "year": 2018, "is_ransomware": 1, "label": "Cerber"},
    ]
    df = pd.DataFrame(rows)

    res = get_temporal_splits(df)

    val_df_post = df.loc[res["val_indices"]]
    test_df_post = df.loc[res["test_indices"]]

    # Assert purged address is NOT in val
    assert "addr_train_only" not in set(val_df_post["address"])
    assert res["val_purged_addrs_count"] == 1

    # Assert purged address is NOT in test
    assert "addr_shared_leak" not in set(test_df_post["address"])
    assert res["test_purged_addrs_count"] == 1

    # Assert 2018 is excluded
    assert "addr_2018" not in set(test_df_post["address"])


def test_exported_models_immutability():
    # Record hashes before
    initial_hashes = snapshot_exported_models()
    assert len(initial_hashes) > 0

    # Verification function passes
    verify_exported_models_unchanged(initial_hashes)
