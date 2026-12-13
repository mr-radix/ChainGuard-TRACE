"""Unit & contract tests for StateAwareFusion, calibrators, drift, and abstention."""

import numpy as np
import pytest

from src.chainguard_trace.calibration.calibrators import (
    IsotonicCalibrator,
    PlattCalibrator,
    TemperatureScaler,
)
from src.chainguard_trace.fusion.stacking import StateAwareFusion
from src.chainguard_trace.uncertainty.abstention import (
    AbstentionPolicy,
    FeatureDriftDetector,
    ScoreDriftDetector,
)


def test_calibrators_fit_and_predict():
    val_p = np.array([0.1, 0.2, 0.3, 0.7, 0.8, 0.9])
    val_y = np.array([0, 0, 0, 1, 1, 1])

    for cal in (PlattCalibrator(), TemperatureScaler(), IsotonicCalibrator()):
        cal.fit(val_p, val_y)
        assert cal.status == "fitted"
        preds = cal.predict(val_p)
        assert preds.shape == val_p.shape
        assert np.all((preds >= 0.0) & (preds <= 1.0))


def test_state_aware_fusion_provenance_and_conflict():
    val_scores = {
        "gnn": np.array([0.1, 0.2, 0.8, 0.9]),
        "tabular": np.array([0.15, 0.25, 0.85, 0.92]),
    }
    val_y = np.array([0, 0, 1, 1])
    fusion = StateAwareFusion(max_disagreement=0.40).fit(val_scores, val_y)

    test_scores = {
        "gnn": np.array([0.1, 0.9]),
        "tabular": np.array([0.1, 0.2]),  # disagreement = 0.7 > 0.40 on idx 1
    }
    with pytest.raises(ValueError, match="Missing or incomplete provenance"):
        fusion.predict(test_scores, provenance={"gnn": {"model_id": "sage"}})

    valid_prov = {
        "gnn": {"model_id": "sage", "version": "v1", "data_source": "elliptic", "evaluation_state": "evaluated"},
        "tabular": {"model_id": "xgb", "version": "v1", "data_source": "elliptic", "evaluation_state": "evaluated"},
    }
    out = fusion.predict(test_scores, provenance=valid_prov)
    assert out["conflict_mask"].tolist() == [False, True]


def test_drift_and_abstention_policy():
    rng = np.random.default_rng(0)
    X_tr = rng.normal(0.0, 1.0, size=(50, 4))
    X_va = rng.normal(0.0, 1.0, size=(20, 4))
    steps_va = np.array([35] * 10 + [36] * 10)
    drift = FeatureDriftDetector(alert_multiplier=1.5).fit(X_tr, X_va, steps_va)

    X_shifted = rng.normal(5.0, 1.0, size=(10, 4))
    assert drift.is_alert(X_shifted)

    policy = AbstentionPolicy()
    assert policy.decide_one(0.9, drift_alert=True) == "unreliable_period"
    assert policy.decide_one(0.9, missing_fraction=0.5) == "insufficient_evidence"
    assert policy.decide_one(0.9, component_disagreement=0.6) == "insufficient_evidence"
    assert policy.decide_one(0.8) == "flag_for_review"
    assert policy.decide_one(0.1) == "low_risk_no_flag"
    assert policy.decide_one(0.5) == "insufficient_evidence"


def test_score_drift_detector_psi():
    rng = np.random.default_rng(7)
    val_p = rng.uniform(0.0, 0.2, size=200)
    sdd = ScoreDriftDetector(psi_threshold=0.25).fit(val_p)
    assert not sdd.is_alert(rng.uniform(0.0, 0.2, size=100))
    assert sdd.is_alert(rng.uniform(0.8, 1.0, size=100))
