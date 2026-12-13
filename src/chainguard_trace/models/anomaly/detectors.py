"""Unsupervised anomaly detectors (Isolation Forest, LOF, behavioral drift)."""

import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest
from sklearn.neighbors import LocalOutlierFactor

DEFAULT_ANOMALY_COLS = [
    "tx_count",
    "total_volume",
    "net_flow",
    "fan_out_ratio",
    "fan_in_ratio",
    "tx_velocity_per_hour",
    "sent_amount_std",
]


class _BaseSklearnAnomalyDetector:
    def __init__(self, feature_cols: list[str] | None = None, contamination: float = 0.05) -> None:
        self.feature_cols = feature_cols or list(DEFAULT_ANOMALY_COLS)
        self.contamination = contamination
        self.is_fitted = False
        self.model: IsolationForest | LocalOutlierFactor

    def _prepare_matrix(self, df: pd.DataFrame) -> np.ndarray:
        available = [c for c in self.feature_cols if c in df.columns]
        if not available:
            numeric_df = df.select_dtypes(include=[np.number])
            return np.asarray(numeric_df.fillna(0).values, dtype=float)
        X = df[available].copy()
        for col in X.columns:
            if "volume" in col or "amount" in col or "flow" in col:
                X[col] = np.log1p(np.maximum(0, X[col]))
        return np.asarray(X.fillna(0).values, dtype=float)

    def fit(self, df: pd.DataFrame) -> "_BaseSklearnAnomalyDetector":
        X = self._prepare_matrix(df)
        if len(X) > 0:
            self.model.fit(X)
            self.is_fitted = True
        return self

    def predict_anomaly_score(self, df: pd.DataFrame) -> np.ndarray:
        if not self.is_fitted:
            if len(df) >= 10:
                self.fit(df)
            else:
                return np.zeros(len(df), dtype=float)
        X = self._prepare_matrix(df)
        raw_scores = self.model.decision_function(X)
        scores_normalized = 1.0 - (raw_scores - raw_scores.min()) / (raw_scores.max() - raw_scores.min() + 1e-5)
        return np.asarray(np.clip(scores_normalized, 0.0, 1.0), dtype=float)


class IsolationForestDetector(_BaseSklearnAnomalyDetector):
    """Unsupervised Isolation Forest detector on behavioral feature vectors."""

    def __init__(self, feature_cols: list[str] | None = None, contamination: float = 0.05) -> None:
        super().__init__(feature_cols=feature_cols, contamination=contamination)
        self.model = IsolationForest(contamination=self.contamination, random_state=42, n_jobs=-1)


class LocalOutlierFactorDetector(_BaseSklearnAnomalyDetector):
    """Unsupervised Local Outlier Factor (LOF) detector."""

    def __init__(self, feature_cols: list[str] | None = None, contamination: float = 0.05) -> None:
        super().__init__(feature_cols=feature_cols, contamination=contamination)
        self.model = LocalOutlierFactor(n_neighbors=20, contamination=self.contamination, novelty=True)


def behavioral_change_score(address_history: pd.DataFrame, window: int = 5) -> float:
    """Compute rolling z-score behavioral change score in [0, 1]."""
    if address_history.empty or len(address_history) < 2:
        return 0.0
    df = address_history.sort_values("timestamp")
    amounts = df["amount"].values
    past = amounts[:-1] if len(amounts) < window else amounts[-window:-1]
    mean_past = float(np.mean(past))
    std_past = float(np.std(past)) + 1e-5
    z_score = (float(amounts[-1]) - mean_past) / std_past
    norm_score = 1.0 / (1.0 + np.exp(-0.5 * (z_score - 2.0)))
    return float(np.clip(norm_score, 0.0, 1.0))
