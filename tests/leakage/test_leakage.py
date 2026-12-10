"""Automated temporal & preprocessing leakage tests (Task 0.12 / E1)."""

import numpy as np
import pandas as pd
import pytest

from src.chainguard_trace.features.engineering import build_elliptic_engineered_features
from src.chainguard_trace.ingestion.elliptic import (
    EllipticSplitConfig,
    prepare_elliptic_tabular_splits,
)
from src.chainguard_trace.ingestion.elliptic_pp import prepare_elliptic_pp_actor_splits
from src.data_loading import generate_synthetic_elliptic
from src.models.elliptic_gnn import EllipticGNNPipeline


def _make_ordered_synthetic_elliptic():
    rng = np.random.default_rng(42)
    rows = []
    classes = []
    tx_id = 1
    for step in range(1, 50):
        for i in range(10):
            feats = rng.normal(loc=0.0 if step <= 34 else 5.0, scale=1.0, size=10)
            rows.append([tx_id, step, *feats])
            lbl = "1" if i < 3 else ("2" if i < 8 else "unknown")
            mapped = 1 if lbl == "1" else (0 if lbl == "2" else -1)
            classes.append({"txId": tx_id, "class": lbl, "class_mapped": mapped})
            tx_id += 1
    cols = ["txId", "time_step"] + [f"feature_{i}" for i in range(1, 11)]
    features_df = pd.DataFrame(rows, columns=cols)
    features_df.attrs["data_source"] = "synthetic_demo"
    classes_df = pd.DataFrame(classes)
    classes_df.attrs["data_source"] = "synthetic_demo"
    edgelist_df = pd.DataFrame({"txId1": [1, 2], "txId2": [2, 3]})
    edgelist_df.attrs["data_source"] = "synthetic_demo"
    return features_df, classes_df, edgelist_df


def test_gnn_scaler_fit_on_training_steps_only():
    features_df, classes_df, edgelist_df = _make_ordered_synthetic_elliptic()

    pipe1 = EllipticGNNPipeline(hidden_dim=8)
    pipe1.prepare_data(features_df.copy(), classes_df, edgelist_df)

    # Corrupt test-period features massively; training-only scaler stats must be identical
    features_mut = features_df.copy()
    test_mask = features_mut["time_step"] >= 40
    features_mut.loc[test_mask, "feature_1"] = 1e6

    pipe2 = EllipticGNNPipeline(hidden_dim=8)
    pipe2.prepare_data(features_mut, classes_df, edgelist_df)

    assert np.allclose(pipe1.scaler_mean, pipe2.scaler_mean)
    assert np.allclose(pipe1.scaler_std, pipe2.scaler_std)


def test_gnn_save_load_round_trip(tmp_path):
    features_df, classes_df, edgelist_df = _make_ordered_synthetic_elliptic()
    pipe = EllipticGNNPipeline(hidden_dim=8, seed=42)
    data = pipe.prepare_data(features_df, classes_df, edgelist_df)
    metrics = pipe.train(data, epochs=5, verbose=False)
    assert "val_threshold" in metrics

    ckpt = str(tmp_path / "elliptic_gnn.pt")
    pipe.save(ckpt)
    loaded = EllipticGNNPipeline.load(ckpt)

    m_orig = pipe.evaluate(data, mask_name="test_mask")
    m_loaded = loaded.evaluate(data, mask_name="test_mask")
    assert np.isclose(m_orig["pr_auc"], m_loaded["pr_auc"], atol=1e-6)
    assert np.isclose(pipe.threshold, loaded.threshold, atol=1e-6)


def test_synthetic_data_rejected_unless_allow_demo():
    features_df, classes_df, _ = generate_synthetic_elliptic(n_samples=100)
    cfg = EllipticSplitConfig("test", (1, 34), (35, 39), (40, 49))
    with pytest.raises(ValueError, match="Synthetic demo data is prohibited"):
        prepare_elliptic_tabular_splits(features_df, classes_df, cfg, allow_demo_data=False)


def test_overlapping_splits_rejected():
    features_df, classes_df, _ = _make_ordered_synthetic_elliptic()
    bad_cfg = EllipticSplitConfig("bad", (1, 36), (35, 39), (40, 49))
    with pytest.raises(ValueError, match="overlap"):
        prepare_elliptic_tabular_splits(features_df, classes_df, bad_cfg, allow_demo_data=True)


def test_no_step_overlap_and_unknowns_excluded():
    features_df, classes_df, _ = _make_ordered_synthetic_elliptic()
    cfg = EllipticSplitConfig("fixed", (1, 34), (35, 39), (40, 49))
    splits = prepare_elliptic_tabular_splits(features_df, classes_df, cfg, allow_demo_data=True)

    assert set(splits["steps_train"]).isdisjoint(set(splits["steps_val"]))
    assert set(splits["steps_val"]).isdisjoint(set(splits["steps_test"]))
    assert set(splits["steps_train"]).isdisjoint(set(splits["steps_test"]))
    assert -1 not in splits["y_train"]
    assert -1 not in splits["y_val"]
    assert -1 not in splits["y_test"]
    assert splits["preprocessor"].fit_max_step_ == 34


def test_elliptic_pp_actor_splits_are_address_disjoint():
    rows = [
        {"address": "addr_shared", "time_step": 10, "f1": 1.0},
        {"address": "addr_train_only", "time_step": 12, "f1": 2.0},
        {"address": "addr_shared", "time_step": 36, "f1": 3.0},
        {"address": "addr_val_only", "time_step": 37, "f1": 4.0},
        {"address": "addr_shared", "time_step": 42, "f1": 5.0},
        {"address": "addr_val_only", "time_step": 43, "f1": 6.0},
        {"address": "addr_test_only", "time_step": 44, "f1": 7.0},
    ]
    classes = [
        {"address": "addr_shared", "class_mapped": 1},
        {"address": "addr_train_only", "class_mapped": 0},
        {"address": "addr_val_only", "class_mapped": 0},
        {"address": "addr_test_only", "class_mapped": 1},
    ]
    features_df = pd.DataFrame(rows)
    features_df.attrs["data_source"] = "real_fixture"
    classes_df = pd.DataFrame(classes)
    classes_df.attrs["data_source"] = "real_fixture"

    cfg = EllipticSplitConfig("actors", (1, 34), (35, 39), (40, 49))
    splits = prepare_elliptic_pp_actor_splits(features_df, classes_df, cfg)

    tr_addrs = set(splits["addrs_train"])
    va_addrs = set(splits["addrs_val"])
    te_addrs = set(splits["addrs_test"])

    assert tr_addrs.isdisjoint(va_addrs)
    assert tr_addrs.isdisjoint(te_addrs)
    assert va_addrs.isdisjoint(te_addrs)
    assert te_addrs == {"addr_test_only"}
    assert splits["excluded_overlap_counts"] == {"val": 1, "test": 2}


def test_engineered_features_ignore_cross_step_edges():
    features_df = pd.DataFrame({
        "txId": [10, 20],
        "time_step": [5, 45],
        "feature_1": [1.0, 999.0],
    })
    # Cross-step edge from future step 45 -> past step 5 must be ignored
    edgelist_df = pd.DataFrame({"txId1": [20], "txId2": [10]})
    eng = build_elliptic_engineered_features(features_df, edgelist_df)
    assert eng.loc[eng["txId"] == 10, "in_degree"].iloc[0] == 0.0
    assert eng.loc[eng["txId"] == 10, "pred_mean_f1"].iloc[0] == 0.0
