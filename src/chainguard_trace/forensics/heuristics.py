"""Rung 1 forensic heuristics-only scorer (unvalidated structural baseline)."""

from typing import Any

import numpy as np
import pandas as pd


class HeuristicsOnlyScorer:
    """
    Rule-based structural heuristics scorer (fan-in, fan-out, degree anomaly)
    calibrated on training quantiles only. Outputs carry validation_status='unvalidated'.
    """

    def __init__(self) -> None:
        self.in_q95_: float = 1.0
        self.out_q95_: float = 1.0
        self.validation_status: str = "unvalidated"

    def fit(self, train_df: pd.DataFrame) -> "HeuristicsOnlyScorer":
        self.in_q95_ = float(np.quantile(train_df["in_degree"].to_numpy(), 0.95)) if len(train_df) else 1.0
        self.out_q95_ = float(np.quantile(train_df["out_degree"].to_numpy(), 0.95)) if len(train_df) else 1.0
        self.in_q95_ = max(self.in_q95_, 1.0)
        self.out_q95_ = max(self.out_q95_, 1.0)
        return self

    def score(self, df: pd.DataFrame) -> np.ndarray:
        in_norm = np.clip(df["in_degree"].to_numpy(dtype=float) / self.in_q95_, 0.0, 1.0)
        out_norm = np.clip(df["out_degree"].to_numpy(dtype=float) / self.out_q95_, 0.0, 1.0)
        return np.clip(0.5 * in_norm + 0.5 * out_norm, 0.0, 1.0)

    def metadata(self) -> dict[str, Any]:
        return {
            "model_id": "heuristics_only_rung1",
            "in_q95": self.in_q95_,
            "out_q95": self.out_q95_,
            "validation_status": self.validation_status,
        }
