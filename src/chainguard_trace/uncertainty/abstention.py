"""Abstention policy and temporal feature-drift detection."""

import numpy as np

ABSTENTION_STATES = (
    "flag_for_review",
    "low_risk_no_flag",
    "insufficient_evidence",
    "unreliable_period",
)


class FeatureDriftDetector:
    """
    Detects per-step feature distribution shift relative to the training window.
    Uses standardized L2 mean shift across features, with alert threshold calibrated on validation steps.
    """

    def __init__(self, alert_multiplier: float = 1.5) -> None:
        self.alert_multiplier = alert_multiplier
        self.train_mean_: np.ndarray | None = None
        self.train_std_: np.ndarray | None = None
        self.threshold_: float | None = None

    def fit(
        self,
        X_train: np.ndarray,
        X_val: np.ndarray | None = None,
        steps_val: np.ndarray | None = None,
    ) -> "FeatureDriftDetector":
        self.train_mean_ = np.nanmean(X_train, axis=0)
        self.train_std_ = np.nanstd(X_train, axis=0) + 1e-5
        if X_val is not None and steps_val is not None and len(X_val) > 0:
            val_scores = [
                self.score_step(X_val[steps_val == s])
                for s in np.unique(steps_val)
            ]
            self.threshold_ = float(max(val_scores) * self.alert_multiplier) if val_scores else 1.0
        else:
            self.threshold_ = 1.0
        return self

    def score_step(self, X_step: np.ndarray) -> float:
        if self.train_mean_ is None or self.train_std_ is None:
            raise RuntimeError("FeatureDriftDetector must be fitted before scoring")
        if len(X_step) == 0:
            return 0.0
        step_mean = np.nanmean(X_step, axis=0)
        z_diff = (step_mean - self.train_mean_) / self.train_std_
        return float(np.sqrt(np.mean(np.square(z_diff))))

    def is_alert(self, X_step: np.ndarray) -> bool:
        if self.threshold_ is None:
            raise RuntimeError("FeatureDriftDetector must be fitted before alert check")
        return self.score_step(X_step) > self.threshold_


class AbstentionPolicy:
    """
    Decides between flag_for_review, low_risk_no_flag, insufficient_evidence, and unreliable_period.
    """

    def __init__(
        self,
        high_risk_threshold: float = 0.65,
        low_risk_threshold: float = 0.25,
        max_missing_fraction: float = 0.20,
        max_component_disagreement: float = 0.40,
    ) -> None:
        self.high_risk_threshold = high_risk_threshold
        self.low_risk_threshold = low_risk_threshold
        self.max_missing_fraction = max_missing_fraction
        self.max_component_disagreement = max_component_disagreement

    def decide_one(
        self,
        calibrated_prob: float,
        missing_fraction: float = 0.0,
        component_disagreement: float = 0.0,
        drift_alert: bool = False,
    ) -> str:
        if drift_alert:
            return "unreliable_period"
        if missing_fraction > self.max_missing_fraction:
            return "insufficient_evidence"
        if component_disagreement > self.max_component_disagreement:
            return "insufficient_evidence"
        if calibrated_prob >= self.high_risk_threshold:
            return "flag_for_review"
        if calibrated_prob <= self.low_risk_threshold:
            return "low_risk_no_flag"
        return "insufficient_evidence"

    def decide_batch(
        self,
        calibrated_probs: np.ndarray,
        missing_fractions: np.ndarray | None = None,
        component_disagreements: np.ndarray | None = None,
        drift_alerts: np.ndarray | None = None,
    ) -> list[str]:
        n = len(calibrated_probs)
        miss = missing_fractions if missing_fractions is not None else np.zeros(n)
        dis = component_disagreements if component_disagreements is not None else np.zeros(n)
        drf = drift_alerts if drift_alerts is not None else np.zeros(n, dtype=bool)
        return [
            self.decide_one(
                float(calibrated_probs[i]),
                missing_fraction=float(miss[i]),
                component_disagreement=float(dis[i]),
                drift_alert=bool(drf[i]),
            )
            for i in range(n)
        ]
