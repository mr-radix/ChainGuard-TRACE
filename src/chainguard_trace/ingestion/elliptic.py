"""Leakage-safe Elliptic/Elliptic++ ingestion, versioned splits, and preprocessing."""

import json
from dataclasses import dataclass
from typing import Any

import numpy as np
import pandas as pd

from src.data_loading import is_synthetic_data


@dataclass(frozen=True)
class EllipticSplitConfig:
    """Versioned temporal split specification."""

    name: str
    train_steps: tuple[int, int]
    val_steps: tuple[int, int]
    test_steps: tuple[int, int]
    seeds: tuple[int, ...] = (42, 43, 44, 45, 46)


def load_split_config(
    config_path: str = "configs/splits/elliptic_splits.json",
    window_name: str | None = None,
) -> EllipticSplitConfig:
    """Load a versioned split configuration from JSON."""
    with open(config_path, "r") as f:
        raw = json.load(f)

    seeds = tuple(int(s) for s in raw.get("seeds", [42, 43, 44, 45, 46]))
    if window_name is None:
        fc = raw["fixed_chronological"]
        return EllipticSplitConfig(
            name="fixed_chronological",
            train_steps=(int(fc["train_steps"][0]), int(fc["train_steps"][1])),
            val_steps=(int(fc["val_steps"][0]), int(fc["val_steps"][1])),
            test_steps=(int(fc["test_steps"][0]), int(fc["test_steps"][1])),
            seeds=seeds,
        )

    for win in raw.get("rolling_origin_windows", []):
        if win["name"] == window_name:
            return EllipticSplitConfig(
                name=window_name,
                train_steps=(int(win["train_steps"][0]), int(win["train_steps"][1])),
                val_steps=(int(win["val_steps"][0]), int(win["val_steps"][1])),
                test_steps=(int(win["test_steps"][0]), int(win["test_steps"][1])),
                seeds=seeds,
            )
    raise ValueError(f"Unknown split window '{window_name}' in {config_path}")


class LeakageSafePreprocessor:
    """Standardizer that fits strictly on training rows and tracks fit step bounds."""

    def __init__(self) -> None:
        self.mean_: np.ndarray | None = None
        self.std_: np.ndarray | None = None
        self.fit_max_step_: int | None = None

    def fit(self, X_train: np.ndarray, train_steps: np.ndarray) -> "LeakageSafePreprocessor":
        if len(X_train) == 0:
            raise ValueError("Cannot fit preprocessor on empty training array")
        self.mean_ = np.nanmean(X_train, axis=0)
        self.std_ = np.nanstd(X_train, axis=0) + 1e-5
        self.fit_max_step_ = int(np.max(train_steps))
        return self

    def transform(self, X: np.ndarray, preserve_nan: bool = False) -> np.ndarray:
        if self.mean_ is None or self.std_ is None:
            raise RuntimeError("LeakageSafePreprocessor must be fitted before transform")
        scaled = (X - self.mean_) / self.std_
        if preserve_nan:
            return np.where(np.isinf(scaled), np.nan, scaled)
        return np.nan_to_num(scaled)


def prepare_elliptic_tabular_splits(
    features_df: pd.DataFrame,
    classes_df: pd.DataFrame,
    split_cfg: EllipticSplitConfig,
    allow_demo_data: bool = False,
    preserve_nan: bool = False,
) -> dict[str, Any]:
    """
    Prepare leakage-safe train/val/test matrices from Elliptic DataFrames.
    Refuses synthetic demo data unless allow_demo_data=True.
    Excludes unknown (-1) labels from train/val/test evaluation arrays.
    """
    if (is_synthetic_data(features_df) or is_synthetic_data(classes_df)) and not allow_demo_data:
        raise ValueError(
            "Synthetic demo data is prohibited in evaluation pipelines unless allow_demo_data=True."
        )

    # Validate non-overlapping chronological splits
    if split_cfg.train_steps[1] >= split_cfg.val_steps[0]:
        raise ValueError("Train steps overlap or follow validation steps")
    if split_cfg.val_steps[1] >= split_cfg.test_steps[0]:
        raise ValueError("Validation steps overlap or follow test steps")

    merged = pd.merge(features_df, classes_df[["txId", "class_mapped"]], on="txId", how="inner")
    feat_cols = [c for c in features_df.columns if c not in ("txId", "time_step")]

    steps = merged["time_step"].to_numpy(dtype=int)
    y_all = merged["class_mapped"].to_numpy(dtype=int)
    X_all = merged[feat_cols].to_numpy(dtype=np.float32)

    train_step_mask = (steps >= split_cfg.train_steps[0]) & (steps <= split_cfg.train_steps[1])
    val_step_mask = (steps >= split_cfg.val_steps[0]) & (steps <= split_cfg.val_steps[1])
    test_step_mask = (steps >= split_cfg.test_steps[0]) & (steps <= split_cfg.test_steps[1])

    # Fit preprocessor strictly on training steps
    preprocessor = LeakageSafePreprocessor().fit(X_all[train_step_mask], steps[train_step_mask])
    X_scaled = preprocessor.transform(X_all, preserve_nan=preserve_nan)

    known_mask = y_all != -1
    tr_mask = train_step_mask & known_mask
    va_mask = val_step_mask & known_mask
    te_mask = test_step_mask & known_mask

    return {
        "X_train": X_scaled[tr_mask],
        "y_train": y_all[tr_mask],
        "steps_train": steps[tr_mask],
        "X_val": X_scaled[va_mask],
        "y_val": y_all[va_mask],
        "steps_val": steps[va_mask],
        "X_test": X_scaled[te_mask],
        "y_test": y_all[te_mask],
        "steps_test": steps[te_mask],
        "tx_ids_test": merged["txId"].to_numpy(dtype=np.int64)[te_mask],
        "feature_cols": feat_cols,
        "preprocessor": preprocessor,
        "excluded_unknown_counts": {
            "train": int((train_step_mask & ~known_mask).sum()),
            "val": int((val_step_mask & ~known_mask).sum()),
            "test": int((test_step_mask & ~known_mask).sum()),
        },
        "data_source": features_df.attrs.get("data_source", "unknown"),
    }
