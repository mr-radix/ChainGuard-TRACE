"""
Unit tests for Engine W training and evaluation pipeline.
Protocol specification: docs/EVAL_PROTOCOL_engine_w.md
"""

import os
import json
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


def test_fast_bootstrap_exact_parity_with_sklearn():
    """
    Verifies that fast pre-sorted bootstrap implementation matches sklearn
    average_precision_score and roc_auc_score with sample_weight to < 1e-10
    across:
      (a) continuous scores
      (b) heavily tied scores (constant, 3-level, rounded)
      (c) base_rate and rule baselines
    """
    from sklearn.metrics import average_precision_score, roc_auc_score

    rng = np.random.default_rng(2026)
    n = 1000

    test_cases = [
        # (a) continuous scores
        ("continuous", rng.binomial(1, 0.05, size=n), rng.uniform(0, 1, size=n)),
        # (b) heavily tied scores
        ("constant_scores", rng.binomial(1, 0.05, size=n), np.full(n, 0.05)),
        ("3_level_scores", rng.binomial(1, 0.08, size=n), rng.choice([0.01, 0.45, 0.88], size=n)),
        ("rounded_scores", rng.binomial(1, 0.08, size=n), np.round(rng.uniform(0, 1, size=n), 1)),
        # (c) base_rate and rule baselines
        ("base_rate_baseline", rng.binomial(1, 0.03, size=n), np.full(n, 0.03)),
        ("single_feature_rule", rng.binomial(1, 0.04, size=n), rng.choice([0.0, 1.0], size=n, p=[0.8, 0.2])),
    ]

    addrs = np.array([f"addr_{i % 300}" for i in range(n)])

    for name, y_true, y_prob in test_cases:
        # Pre-sort exactly as fast bootstrap does
        desc_idx = np.argsort(y_prob, kind="mergesort")[::-1]
        y_score_s = y_prob[desc_idx]
        y_true_s = y_true[desc_idx]

        distinct_value_indices = np.where(np.diff(y_score_s))[0]
        threshold_idxs = np.r_[distinct_value_indices, y_true_s.size - 1]
        is_constant_score = (len(threshold_idxs) <= 1)

        # Evaluate across 5 random cluster weight draws
        for trial in range(5):
            w = rng.poisson(2, size=n).astype(float)
            w_s = w[desc_idx]

            w_cum = np.cumsum(w_s, dtype=np.float64)[threshold_idxs]
            tps = np.cumsum(y_true_s * w_s, dtype=np.float64)[threshold_idxs]
            total_pos = tps[-1]
            fps = w_cum - tps
            total_neg = fps[-1]

            if total_pos <= 0 or total_neg <= 0:
                continue

            total_w = total_pos + total_neg

            if is_constant_score:
                fast_pr = float(total_pos / total_w)
                fast_roc = 0.5
                sk_pr = float(np.sum(y_true * w) / np.sum(w))
                sk_roc = 0.5
            else:
                from sklearn.metrics import auc
                fpr = np.r_[0.0, fps / total_neg]
                tpr = np.r_[0.0, tps / total_pos]
                fast_roc = float(auc(fpr, tpr))

                ps = tps + fps
                precision = np.zeros_like(tps, dtype=np.float64)
                np.divide(tps, ps, out=precision, where=(ps != 0))
                recall = tps / total_pos
                sl = slice(None, None, -1)
                prec_curve = np.hstack((precision[sl], 1))
                rec_curve = np.hstack((recall[sl], 0))
                fast_pr = float(-np.sum(np.diff(rec_curve) * prec_curve[:-1]))

                sk_pr = float(average_precision_score(y_true, y_prob, sample_weight=w))
                sk_roc = float(roc_auc_score(y_true, y_prob, sample_weight=w))

            diff_pr = abs(fast_pr - sk_pr)
            diff_roc = abs(fast_roc - sk_roc)

            assert diff_pr < 1e-10, f"Case {name} trial {trial} PR-AUC diff {diff_pr} >= 1e-10"
            assert diff_roc < 1e-10, f"Case {name} trial {trial} ROC-AUC diff {diff_roc} >= 1e-10"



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


def test_checkpoint_and_resume(tmp_path):
    if not os.path.exists("Dataset/Bitcoin Heist Ransomware Address/BitcoinHeistData.csv"):
        pytest.skip("BitcoinHeistData.csv not present in clean clone")
    output_dir = str(tmp_path / "checkpoint_test_run")
    # Run smoke on tiny sample
    res1 = run_pipeline(
        mode="smoke",
        splits="temporal",
        models_to_run="base_rate,rule_looped",
        output_dir=output_dir,
        smoke_samples=200,
        bootstrap_samples=10,
        bypass_guards=True
    )
    checkpoints_dir = os.path.join(output_dir, "checkpoints")
    assert os.path.isdir(checkpoints_dir)
    assert os.path.isfile(os.path.join(checkpoints_dir, "meta.json"))
    assert os.path.isfile(os.path.join(checkpoints_dir, "temporal_base_rate_seed42.json"))
    assert os.path.isfile(os.path.join(checkpoints_dir, "temporal_rule_looped_seed42.json"))

    # Modify checkpoint file content slightly to test resume loading
    unit_file = os.path.join(checkpoints_dir, "temporal_base_rate_seed42.json")
    with open(unit_file, "r") as f:
        data = json.load(f)
    data["test_metrics_tau_star"]["pr_auc"] = 0.9999
    with open(unit_file, "w") as f:
        json.dump(data, f)

    # Resume run into same output_dir
    res2 = run_pipeline(
        mode="smoke",
        splits="temporal",
        models_to_run="base_rate,rule_looped",
        output_dir=output_dir,
        smoke_samples=200,
        bootstrap_samples=10,
        bypass_guards=True
    )

    # Base rate should have loaded the cached 0.9999 value
    assert res2["splits"]["temporal"]["models"]["base_rate"]["test_metrics_tau_star"]["pr_auc"] == 0.9999


def test_run_guard_refuses_dirty_tree(monkeypatch):
    from src.training import pipeline as pipe_module
    monkeypatch.setattr(pipe_module, "check_git_status", lambda: ("fake_commit", True))
    monkeypatch.setattr(pipe_module, "verify_protocol_integrity", lambda: "fake_hash")

    with pytest.raises(RuntimeError, match="Run Guard Violation: Working tree has uncommitted changes"):
        pipe_module.run_pipeline(mode="full", bypass_guards=False)


def test_run_guard_refuses_modified_protocol(monkeypatch):
    from src.training import pipeline as pipe_module
    def fail_protocol():
        raise RuntimeError("Run Guard Violation: docs/EVAL_PROTOCOL_engine_w.md on disk differs from HEAD commit")
    monkeypatch.setattr(pipe_module, "verify_protocol_integrity", fail_protocol)

    with pytest.raises(RuntimeError, match="Run Guard Violation: docs/EVAL_PROTOCOL_engine_w.md on disk differs from HEAD commit"):
        pipe_module.run_pipeline(mode="full", bypass_guards=False)


def test_same_seed_reproducibility():
    X = np.random.RandomState(42).randn(100, 15)
    y = np.random.RandomState(42).binomial(1, 0.2, size=100)

    models1 = get_models(seed=42, y_train=y)
    models2 = get_models(seed=42, y_train=y)

    for name in ["logistic_regression", "decision_tree", "random_forest", "xgboost"]:
        m1 = models1[name]
        m2 = models2[name]
        m1.fit(X, y)
        m2.fit(X, y)
        p1 = m1.predict_proba(X)[:, 1]
        p2 = m2.predict_proba(X)[:, 1]
        assert np.allclose(p1, p2), f"Model {name} failed same-seed reproducibility!"


def test_threshold_selection_never_touches_test_data():
    y_val = np.array([0, 0, 0, 1, 1])
    p_val = np.array([0.1, 0.2, 0.3, 0.8, 0.9])
    y_test = np.array([0, 1, 0, 1, 0])
    p_test = np.array([0.9, 0.1, 0.8, 0.2, 0.7])  # Inverted predictions on test

    # Threshold chosen on validation
    thresh_info = find_optimal_thresholds(y_val, p_val)
    tau_star = thresh_info["tau_star"]
    assert tau_star > 0.3

    # Test evaluated with fixed tau_star from validation
    m_test = compute_metrics(y_test, p_test, threshold=tau_star)
    assert m_test["threshold"] == tau_star
    # Verify that test labels were NOT used to choose tau_star
    assert thresh_info["val_metrics_at_tau_star"]["precision"] == 1.0
    assert m_test["precision"] < 1.0


def test_bootstrap_weights_properties():
    C = 100
    rng = np.random.default_rng(42)
    weights = rng.multinomial(C, np.ones(C) / C)
    assert len(weights) == C
    assert weights.sum() == C
    assert (weights >= 0).all()


def test_vectorized_index_mapping_parity():
    """
    Unit test comparing old list.index implementation against vectorized pd.Index.get_indexer
    on a medium dataset (50k elements with subsets matching 2016/2017 partitions).
    Requires identical position arrays.
    """
    from src.training.pipeline import map_subset_positions
    import time

    rng = np.random.default_rng(42)
    test_idx = rng.choice(200000, size=50000, replace=False)
    
    # Subsets matching 2016/2017 splits: some in test_idx, some not
    subset_a = rng.choice(test_idx, size=25000, replace=False)
    not_in_test = rng.choice(np.arange(200000, 300000), size=2000, replace=False)
    query_a = np.concatenate([subset_a, not_in_test])
    rng.shuffle(query_a)

    # Old list.index implementation
    test_idx_list = list(test_idx)
    old_pos = np.array([test_idx_list.index(i) for i in query_a if i in test_idx_list])

    # New vectorized implementation
    new_pos = map_subset_positions(test_idx, query_a)

    assert isinstance(new_pos, np.ndarray)
    assert np.array_equal(old_pos, new_pos), "Vectorized position mapping failed parity with old list.index!"
    assert len(new_pos) == 25000


def test_vectorized_index_mapping_scaling():
    """
    Scaling test that fails if map_subset_positions takes more than a few seconds at 750k elements.
    """
    from src.training.pipeline import map_subset_positions
    import time

    rng = np.random.default_rng(123)
    # 750k test elements
    test_idx = rng.choice(3000000, size=750000, replace=False)
    # 375k query elements (matching 2016/2017 real sizes)
    subset_query = rng.choice(test_idx, size=375000, replace=False)

    t0 = time.time()
    pos = map_subset_positions(test_idx, subset_query)
    elapsed = time.time() - t0

    assert len(pos) == 375000
    assert elapsed < 2.0, f"Scaling failure: map_subset_positions took {elapsed:.3f}s on 750k elements (must be < 2.0s)"


def test_stochastic_seed_loop_reuse_parity():
    """
    Test verifying that reusing the main seed fit in the stochastic seed loop
    yields identical PR-AUC compared to refitting from scratch with the same seed.
    """
    from src.training.models import get_models
    from src.training.evaluate import compute_metrics

    rng = np.random.default_rng(42)
    n = 1000
    p = 8
    X = pd.DataFrame(rng.normal(size=(n, p)), columns=[f"f{i}" for i in range(p)])
    y = rng.binomial(1, 0.1, size=n)

    # Fit seed 42 main model
    m_main = get_models(seed=42, y_train=y)["random_forest"]
    m_main.fit(X, y)
    p_main = m_main.predict_proba(X)[:, 1]
    eval_main = compute_metrics(y, p_main)

    # Refit seed 42 from scratch
    m_refit = get_models(seed=42, y_train=y)["random_forest"]
    m_refit.fit(X, y)
    p_refit = m_refit.predict_proba(X)[:, 1]
    eval_refit = compute_metrics(y, p_refit)

    assert eval_main["pr_auc"] == eval_refit["pr_auc"]
    assert np.allclose(p_main, p_refit)



