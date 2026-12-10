"""Automated temporal & preprocessing leakage tests (Task 0.12 / E1)."""

import numpy as np
import pandas as pd
import pytest

from src.chainguard_trace.ingestion.elliptic import (
    EllipticSplitConfig,
    prepare_elliptic_tabular_splits,
)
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
