import pytest
from src.risk_scoring import RiskAssessment

_PROV = {
    "ransomware": {"model_id": "xgboost", "version": "test-v1", "data_source": "manual_features", "evaluation_state": "evaluated"},
    "gnn": {"model_id": "graphsage", "version": "test-v1", "data_source": "elliptic", "evaluation_state": "evaluated"},
    "anomaly": {"model_id": "iforest", "version": "test-v1", "data_source": "elliptic", "evaluation_state": "evaluated"},
    "pattern": {"model_id": "heuristics", "version": "test-v1", "data_source": "graph_trace", "evaluation_state": "evaluated"},
}


def test_risk_assessment_high_risk():
    engine = RiskAssessment()
    report = engine.evaluate_entity(
        entity_id="test_wallet_high_risk",
        ransomware_score=0.88,
        ransomware_family="Locky",
        gnn_score=0.92,
        anomaly_score=0.85,
        peel_chain_detected=True,
        fan_out_detected=True,
        signal_provenance=_PROV,
    )

    assert report["score_band"] == "HIGH"
    assert "risk_tier" not in report
    assert report["composite_risk_score"] >= 0.75
    assert len(report["evidence_list"]) >= 3
    assert any("Locky" in ev for ev in report["evidence_list"])
    assert any("peel-chain" in ev for ev in report["evidence_list"])
    assert set(report["contributing_signals"]) == {"ransomware", "gnn", "anomaly", "pattern"}
    assert report["flags"]["peel_chain"] is True
    assert report["flags"]["fan_out"] is True
    assert report["flags"]["fan_in"] is None


def test_risk_assessment_minimal_risk():
    engine = RiskAssessment()
    report = engine.evaluate_entity(
        entity_id="normal_wallet_001",
        ransomware_score=0.02,
        gnn_score=0.01,
        anomaly_score=0.05,
        peel_chain_detected=False,
        signal_provenance=_PROV,
    )

    assert report["score_band"] == "LOW"
    assert "risk_tier" not in report
    assert report["composite_risk_score"] < 0.25
    assert "Evaluated signals: anomaly, gnn, pattern, ransomware. No signals exceeded anomaly thresholds." in report["evidence_list"][0]
    assert report["flags"]["peel_chain"] is False
    assert report["flags"]["fan_out"] is None
    assert report["flags"]["fan_in"] is None


def test_risk_scoring_single_signal_honest_evidence():
    engine = RiskAssessment()
    report = engine.evaluate_entity(
        entity_id="single_signal_wallet",
        ransomware_score=0.15,
        signal_provenance=_PROV,
    )

    assert report["score_band"] == "LOW"
    assert "Only one signal evaluated: legacy tabular model score from manually supplied features. Graph, anomaly and pattern signals were not computed." in report["evidence_list"][0]
    assert report["flags"]["peel_chain"] is None
    assert report["flags"]["fan_out"] is None
    assert report["flags"]["fan_in"] is None


def test_risk_scoring_null_signals_weight_renormalization():
    engine = RiskAssessment()
    # Only ransomware score is provided
    report = engine.evaluate_entity(
        entity_id="single_signal_wallet",
        ransomware_score=0.80,
        signal_provenance=_PROV,
    )

    # With only 1 signal, the weight renormalizes to 1.0; composite score must equal 0.80, NOT 0.35 * 0.8 = 0.28
    assert report["composite_risk_score"] == 0.80
    assert report["score_band"] == "HIGH"
    assert "risk_tier" not in report
    assert report["contributing_signals"] == ["ransomware"]
    assert report["normalized_weights"] == {"ransomware": 1.0}
    assert report["score_label"] == "Model score (uncalibrated)"
    assert report["score_semantics"] == "Model score (uncalibrated); not a probability and not a validated risk rating."
    assert report["model_status"] == "legacy_unvalidated"
    assert report["signals"]["ransomware_score"] == 0.80
    assert report["signals"]["gnn_score"] is None
    assert report["signals"]["anomaly_score"] is None
    assert report["signals"]["pattern_score"] is None
    assert report["flags"]["peel_chain"] is None


def test_risk_scoring_two_signals_renormalization():
    engine = RiskAssessment(w_ransomware=0.35, w_gnn=0.35, w_anomaly=0.15, w_pattern=0.15)
    # Provide ransomware and gnn (equal base weights)
    report = engine.evaluate_entity(
        entity_id="two_signal_wallet",
        ransomware_score=0.80,
        gnn_score=0.40,
        signal_provenance=_PROV,
    )

    # Each has 50% normalized weight (0.35 / 0.70)
    assert report["composite_risk_score"] == 0.60
    assert report["score_band"] == "MEDIUM"
    assert "risk_tier" not in report
    assert set(report["contributing_signals"]) == {"ransomware", "gnn"}
    assert report["normalized_weights"]["ransomware"] == 0.5
    assert report["normalized_weights"]["gnn"] == 0.5
    assert report["signals"]["anomaly_score"] is None
    assert report["signals"]["pattern_score"] is None


def test_risk_scoring_no_signals():
    engine = RiskAssessment()
    report = engine.evaluate_entity(entity_id="empty_wallet")

    assert report["composite_risk_score"] == 0.0
    assert report["score_band"] == "LOW"
    assert "risk_tier" not in report
    assert report["contributing_signals"] == []
    assert report["normalized_weights"] == {}
    assert report["signals"]["ransomware_score"] is None
    assert report["signals"]["gnn_score"] is None
    assert report["signals"]["anomaly_score"] is None
    assert report["signals"]["pattern_score"] is None
    assert report["evidence_list"] == ["No analytical signals evaluated."]


def test_risk_scoring_missing_provenance_raises():
    engine = RiskAssessment()
    with pytest.raises(ValueError, match="Missing or incomplete provenance"):
        engine.evaluate_entity(entity_id="unprovenanced_wallet", gnn_score=0.75)
