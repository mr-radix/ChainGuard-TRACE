"""Contract tests for Evidence Object v1 schema and provenance invariants."""

import pytest

from src.chainguard_trace.schema.evidence import (
    EVIDENCE_SCHEMA_VERSION,
    STANDING_NON_CLAIMS,
    ComponentOutput,
    EvidenceObject,
    EvidenceRecord,
    HeuristicHit,
    validate_evidence_object,
)


def _valid_evidence_object() -> EvidenceObject:
    return EvidenceObject(
        case_id="case-001",
        subject_type="transaction",
        subject_id="tx_12345",
        versions={"schema_version": EVIDENCE_SCHEMA_VERSION, "code_version": "0.1.0", "split_id": "fixed_chronological"},
        decision={"status": "flag_for_review", "calibrated_risk": 0.82},
        components=[
            ComponentOutput(
                component_type="tabular",
                model_id="xgboost",
                version="seed-42",
                evaluation_state="evaluated",
                calibrated_score=0.82,
                calibration_status="fitted",
                data_source="elliptic",
            ),
            ComponentOutput(
                component_type="gnn",
                model_id=None,
                version=None,
                evaluation_state="not_evaluated",
                calibrated_score=None,
                calibration_status="unavailable",
                data_source=None,
            ),
        ],
        evidence_records=[
            EvidenceRecord(
                evidence_id="ev-1",
                evidence_type="feature",
                description="Feature 53 above training 95th percentile",
                value=2.41,
                direction="increases_risk",
                magnitude=0.45,
                explainer="tree_attribution",
                source_pointers=["elliptic:tx_12345:feature_53"],
            )
        ],
        heuristic_hits=[
            HeuristicHit(
                detector_name="peel_chain",
                parameters={"max_peel_ratio": 0.1},
                matched_structure="2-hop chain",
                confidence_qualifier="low",
                validation_status="unvalidated",
            )
        ],
        data_quality={"missing_fraction": 0.0, "period_reliability": "normal"},
        limitations=["dataset_label_uncertainty"],
    )


def test_valid_evidence_object_passes():
    obj = _valid_evidence_object()
    validate_evidence_object(obj)
    assert obj.to_dict()["non_claims"] == STANDING_NON_CLAIMS


def test_evaluated_component_requires_model_id_and_version():
    obj = _valid_evidence_object()
    obj.components[0].model_id = None
    with pytest.raises(ValueError, match="must declare non-empty model_id and version"):
        validate_evidence_object(obj)


def test_not_evaluated_component_cannot_have_zero_score():
    obj = _valid_evidence_object()
    obj.components[1].calibrated_score = 0.0
    with pytest.raises(ValueError, match="calibrated_score must be None"):
        validate_evidence_object(obj)


def test_evidence_record_requires_source_pointer():
    obj = _valid_evidence_object()
    obj.evidence_records[0].source_pointers = []
    with pytest.raises(ValueError, match="source_pointer"):
        validate_evidence_object(obj)
