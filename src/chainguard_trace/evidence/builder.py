"""EvidenceObject v1 builder with automatic schema validation."""

from typing import Any

from src.chainguard_trace.schema.evidence import (
    EVIDENCE_SCHEMA_VERSION,
    ComponentOutput,
    EvidenceObject,
    EvidenceRecord,
    HeuristicHit,
    validate_evidence_object,
)


def build_evidence_object(
    case_id: str,
    subject_type: str,
    subject_id: str,
    code_version: str,
    split_id: str,
    decision_status: str,
    calibrated_risk: float,
    components: list[ComponentOutput],
    evidence_records: list[EvidenceRecord],
    heuristic_hits: list[HeuristicHit],
    data_quality: dict[str, Any],
    limitations: list[str],
) -> EvidenceObject:
    """Construct and validate an EvidenceObject v1 instance."""
    obj = EvidenceObject(
        case_id=case_id,
        subject_type=subject_type,
        subject_id=subject_id,
        versions={
            "schema_version": EVIDENCE_SCHEMA_VERSION,
            "code_version": code_version,
            "split_id": split_id,
        },
        decision={
            "status": decision_status,
            "calibrated_risk": round(float(calibrated_risk), 6),
        },
        components=components,
        evidence_records=evidence_records,
        heuristic_hits=heuristic_hits,
        data_quality=data_quality,
        limitations=limitations,
    )
    validate_evidence_object(obj)
    return obj
