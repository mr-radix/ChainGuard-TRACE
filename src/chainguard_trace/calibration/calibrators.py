"""Validation-only probability calibration (Platt, Temperature Scaling, Isotonic)."""

import numpy as np
from scipy.optimize import minimize_scalar
from sklearn.isotonic import IsotonicRegression
from sklearn.linear_model import LogisticRegression


def _probs_to_logits(probs: np.ndarray, eps: float = 1e-6) -> np.ndarray:
    p = np.clip(np.asarray(probs, dtype=float), eps, 1.0 - eps)
    return np.log(p / (1.0 - p))


class PlattCalibrator:
    """Logistic calibration fitted strictly on validation predictions."""

    def __init__(self) -> None:
        self._lr = LogisticRegression(C=1.0, solver="lbfgs")
        self.status: str = "unavailable"

    def fit(self, val_probs: np.ndarray, val_labels: np.ndarray) -> "PlattCalibrator":
        y = np.asarray(val_labels, dtype=int)
        if len(np.unique(y)) < 2:
            raise ValueError("PlattCalibrator requires both classes in validation labels")
        logits = _probs_to_logits(val_probs).reshape(-1, 1)
        self._lr.fit(logits, y)
        self.status = "fitted"
        return self

    def predict(self, probs: np.ndarray) -> np.ndarray:
        if self.status != "fitted":
            raise RuntimeError("PlattCalibrator must be fitted before predict")
        logits = _probs_to_logits(probs).reshape(-1, 1)
        return np.clip(self._lr.predict_proba(logits)[:, 1], 0.0, 1.0)


class TemperatureScaler:
    """Single-parameter temperature scaling fitted strictly on validation predictions."""

    def __init__(self) -> None:
        self.temperature: float = 1.0
        self.status: str = "unavailable"

    def fit(self, val_probs: np.ndarray, val_labels: np.ndarray) -> "TemperatureScaler":
        y = np.asarray(val_labels, dtype=float)
        if len(np.unique(y)) < 2:
            raise ValueError("TemperatureScaler requires both classes in validation labels")
        logits = _probs_to_logits(val_probs)

        def _nll(temp: float) -> float:
            scaled = logits / max(temp, 1e-3)
            p = 1.0 / (1.0 + np.exp(-np.clip(scaled, -30.0, 30.0)))
            p = np.clip(p, 1e-7, 1.0 - 1e-7)
            return float(-np.mean(y * np.log(p) + (1.0 - y) * np.log(1.0 - p)))

        res = minimize_scalar(_nll, bounds=(0.1, 10.0), method="bounded")
        self.temperature = float(res.x)
        self.status = "fitted"
        return self

    def predict(self, probs: np.ndarray) -> np.ndarray:
        if self.status != "fitted":
            raise RuntimeError("TemperatureScaler must be fitted before predict")
        logits = _probs_to_logits(probs)
        scaled = logits / self.temperature
        return np.clip(1.0 / (1.0 + np.exp(-np.clip(scaled, -30.0, 30.0))), 0.0, 1.0)


class IsotonicCalibrator:
    """Isotonic regression calibrator fitted strictly on validation predictions."""

    def __init__(self) -> None:
        self._iso = IsotonicRegression(out_of_bounds="clip")
        self.status: str = "unavailable"

    def fit(self, val_probs: np.ndarray, val_labels: np.ndarray) -> "IsotonicCalibrator":
        y = np.asarray(val_labels, dtype=float)
        if len(np.unique(y)) < 2:
            raise ValueError("IsotonicCalibrator requires both classes in validation labels")
        self._iso.fit(np.clip(np.asarray(val_probs, dtype=float), 0.0, 1.0), y)
        self.status = "fitted"
        return self

    def predict(self, probs: np.ndarray) -> np.ndarray:
        if self.status != "fitted":
            raise RuntimeError("IsotonicCalibrator must be fitted before predict")
        return np.clip(self._iso.predict(np.clip(np.asarray(probs, dtype=float), 0.0, 1.0)), 0.0, 1.0)
