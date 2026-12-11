"""Unit tests for legacy capabilities migrated into src/chainguard_trace."""

import pandas as pd
import pytest

from src.chainguard_trace.forensics.clustering import (
    build_flow_graph,
    common_input_clustering,
    compute_gini_coefficient,
    compute_hhi_index,
    detect_fan_out_fan_in,
)
from src.chainguard_trace.fusion.risk_assessment import (
    RiskAssessment,
    classify_score_band,
)
from src.chainguard_trace.models.anomaly import (
    IsolationForestDetector,
    LocalOutlierFactorDetector,
    behavioral_change_score,
)


def test_clustering_and_fan_detection() -> None:
    inputs = pd.DataFrame([
        {"tx_hash": "tx1", "address": "a1"},
        {"tx_hash": "tx1", "address": "a2"},
        {"tx_hash": "tx2", "address": "a3"},
    ])
    clusters = common_input_clustering(inputs)
    assert clusters["a1"] == clusters["a2"]

    txs = pd.DataFrame([
        {"from_address": "hub", "to_address": f"t{i}", "amount": 1.0, "timestamp": float(i), "tx_hash": f"h{i}"}
        for i in range(5)
    ])
    g = build_flow_graph(txs)
    res = detect_fan_out_fan_in(g, min_fan_degree=4, include_subgraphs=False)
    assert len(res["fan_out"]) == 1
    assert res["fan_out"][0]["address"] == "hub"
    assert compute_gini_coefficient([1.0, 1.0, 1.0]) == pytest.approx(0.0)
    assert compute_hhi_index([1.0, 1.0]) == pytest.approx(0.5)


def test_risk_assessment_provenance_and_renormalization() -> None:
    ra = RiskAssessment()
    assert classify_score_band(0.8) == "HIGH"
    with pytest.raises(ValueError):
        ra.evaluate_entity("addr-1", gnn_score=0.9, require_provenance=True)

    out = ra.evaluate_entity(
        "addr-1",
        gnn_score=0.8,
        signal_provenance={"gnn": {"model_id": "g1", "version": "1", "data_source": "elliptic", "evaluation_state": "evaluated"}},
    )
    assert out["composite_risk_score"] == pytest.approx(0.8)
    assert out["normalized_weights"] == {"gnn": 1.0}


def test_anomaly_detectors_and_behavioral_change() -> None:
    df = pd.DataFrame({"tx_count": list(range(1, 26)), "total_volume": [10.0 * i for i in range(1, 26)]})
    iforest = IsolationForestDetector(feature_cols=["tx_count", "total_volume"]).fit(df)
    scores = iforest.predict_anomaly_score(df)
    assert len(scores) == 25
    assert (scores >= 0.0).all() and (scores <= 1.0).all()

    lof = LocalOutlierFactorDetector(feature_cols=["tx_count", "total_volume"]).fit(df)
    lof_scores = lof.predict_anomaly_score(df)
    assert len(lof_scores) == 25

    hist = pd.DataFrame({"timestamp": [1, 2, 3, 4, 5], "amount": [10.0, 10.0, 10.0, 10.0, 500.0]})
    assert behavioral_change_score(hist) > 0.5
