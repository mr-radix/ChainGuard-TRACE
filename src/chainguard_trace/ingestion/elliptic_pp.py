"""Elliptic++ transaction and actor (wallet) ingestion adapters with address-disjoint splits."""

from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from src.chainguard_trace.ingestion.elliptic import (
    EllipticSplitConfig,
    LeakageSafePreprocessor,
)
from src.data_loading import is_synthetic_data

ELLIPTIC_PP_DEFAULT_DIRS = [
    "Dataset/Elliptic++ Dataset",
    "Dataset/EllipticPlusPlus",
    "../Dataset/Elliptic++ Dataset",
]

_CLASS_MAP = {"1": 1, "2": 0, "3": -1, "unknown": -1}


def _map_class_series(series: pd.Series) -> pd.Series:
    return series.astype(str).str.strip().map(lambda x: _CLASS_MAP.get(x, -1)).astype(int)


def resolve_elliptic_pp_dir(data_dir: str | None = None) -> str:
    """Resolve the Elliptic++ dataset directory or raise FileNotFoundError."""
    if data_dir and Path(data_dir, "txs_classes.csv").is_file():
        return data_dir
    for candidate in ELLIPTIC_PP_DEFAULT_DIRS:
        if Path(candidate, "txs_classes.csv").is_file():
            return candidate
    raise FileNotFoundError(
        "Elliptic++ dataset directory not found (expected txs_classes.csv). "
        "Checked default paths under Dataset/."
    )


def load_elliptic_pp_transactions(
    data_dir: str | None = None,
    max_steps: int | None = None,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """
    Load Elliptic++ transaction-level features, classes, and edgelist.
    Normalizes 'Time step' -> 'time_step' and maps class '3'/'unknown' -> -1.
    """
    resolved = resolve_elliptic_pp_dir(data_dir)
    features_df = pd.read_csv(Path(resolved, "txs_features.csv"))
    if "Time step" in features_df.columns:
        features_df = features_df.rename(columns={"Time step": "time_step"})

    classes_df = pd.read_csv(Path(resolved, "txs_classes.csv"))
    classes_df["class_mapped"] = _map_class_series(classes_df["class"])
    edgelist_df = pd.read_csv(Path(resolved, "txs_edgelist.csv"))

    if max_steps is not None:
        selected_steps = set(sorted(features_df["time_step"].unique())[:max_steps])
        features_df = features_df[features_df["time_step"].isin(selected_steps)].reset_index(drop=True)
        tx_ids = set(features_df["txId"])
        classes_df = classes_df[classes_df["txId"].isin(tx_ids)].reset_index(drop=True)
        edgelist_df = edgelist_df[
            edgelist_df["txId1"].isin(tx_ids) & edgelist_df["txId2"].isin(tx_ids)
        ].reset_index(drop=True)

    for df in (features_df, classes_df, edgelist_df):
        df.attrs["data_source"] = "real_dataset"
    return features_df, classes_df, edgelist_df


def load_elliptic_pp_actors(
    data_dir: str | None = None,
    max_steps: int | None = None,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """
    Load Elliptic++ wallet/actor-level features and classes.
    Normalizes 'Time step' -> 'time_step' and maps class '3'/'unknown' -> -1.
    """
    resolved = resolve_elliptic_pp_dir(data_dir)
    features_df = pd.read_csv(Path(resolved, "wallets_features.csv"))
    if "Time step" in features_df.columns:
        features_df = features_df.rename(columns={"Time step": "time_step"})

    classes_df = pd.read_csv(Path(resolved, "wallets_classes.csv"))
    classes_df["class_mapped"] = _map_class_series(classes_df["class"])

    if max_steps is not None:
        selected_steps = set(sorted(features_df["time_step"].unique())[:max_steps])
        features_df = features_df[features_df["time_step"].isin(selected_steps)].reset_index(drop=True)
        addrs = set(features_df["address"])
        classes_df = classes_df[classes_df["address"].isin(addrs)].reset_index(drop=True)

    features_df.attrs["data_source"] = "real_dataset"
    classes_df.attrs["data_source"] = "real_dataset"
    return features_df, classes_df


def prepare_elliptic_pp_actor_splits(
    features_df: pd.DataFrame,
    classes_df: pd.DataFrame,
    split_cfg: EllipticSplitConfig,
    allow_demo_data: bool = False,
) -> dict[str, Any]:
    """
    Prepare leakage-safe, address-disjoint temporal splits for Elliptic++ actors.
    Any address appearing in training steps is excluded from val/test; any address
    appearing in validation is excluded from test. Unknown (-1) labels are excluded.
    """
    if (is_synthetic_data(features_df) or is_synthetic_data(classes_df)) and not allow_demo_data:
        raise ValueError(
            "Synthetic demo data is prohibited in evaluation pipelines unless allow_demo_data=True."
        )
    if split_cfg.train_steps[1] >= split_cfg.val_steps[0]:
        raise ValueError("Train steps overlap or follow validation steps")
    if split_cfg.val_steps[1] >= split_cfg.test_steps[0]:
        raise ValueError("Validation steps overlap or follow test steps")

    merged = pd.merge(features_df, classes_df[["address", "class_mapped"]], on="address", how="inner")
    feat_cols = [c for c in features_df.columns if c not in ("address", "time_step")]

    steps = merged["time_step"].to_numpy(dtype=int)
    addrs = merged["address"].to_numpy()
    y_all = merged["class_mapped"].to_numpy(dtype=int)
    X_all = merged[feat_cols].to_numpy(dtype=np.float32)

    raw_train_mask = (steps >= split_cfg.train_steps[0]) & (steps <= split_cfg.train_steps[1])
    raw_val_mask = (steps >= split_cfg.val_steps[0]) & (steps <= split_cfg.val_steps[1])
    raw_test_mask = (steps >= split_cfg.test_steps[0]) & (steps <= split_cfg.test_steps[1])

    addrs_series = pd.Series(addrs)
    train_addrs = set(addrs[raw_train_mask])
    val_disjoint_mask = raw_val_mask & ~addrs_series.isin(train_addrs).to_numpy()
    val_addrs = set(addrs[val_disjoint_mask])
    seen_addrs = train_addrs | val_addrs
    test_disjoint_mask = raw_test_mask & ~addrs_series.isin(seen_addrs).to_numpy()

    preprocessor = LeakageSafePreprocessor().fit(X_all[raw_train_mask], steps[raw_train_mask])
    X_scaled = preprocessor.transform(X_all)

    known_mask = y_all != -1
    tr_mask = raw_train_mask & known_mask
    va_mask = val_disjoint_mask & known_mask
    te_mask = test_disjoint_mask & known_mask

    return {
        "X_train": X_scaled[tr_mask],
        "y_train": y_all[tr_mask],
        "steps_train": steps[tr_mask],
        "addrs_train": addrs[tr_mask],
        "X_val": X_scaled[va_mask],
        "y_val": y_all[va_mask],
        "steps_val": steps[va_mask],
        "addrs_val": addrs[va_mask],
        "X_test": X_scaled[te_mask],
        "y_test": y_all[te_mask],
        "steps_test": steps[te_mask],
        "addrs_test": addrs[te_mask],
        "feature_cols": feat_cols,
        "preprocessor": preprocessor,
        "excluded_overlap_counts": {
            "val": int((raw_val_mask & ~val_disjoint_mask).sum()),
            "test": int((raw_test_mask & ~test_disjoint_mask).sum()),
        },
        "excluded_unknown_counts": {
            "train": int((raw_train_mask & ~known_mask).sum()),
            "val": int((val_disjoint_mask & ~known_mask).sum()),
            "test": int((test_disjoint_mask & ~known_mask).sum()),
        },
        "data_source": features_df.attrs.get("data_source", "unknown"),
    }
