"""Evidence Object v1 schema and strict provenance/contract validator."""

from dataclasses import asdict, dataclass, field
from typing import Any

EVIDENCE_SCHEMA_VERSION = "1.1.0"

STANDING_NON_CLAIMS: list[str] = [
    "Outputs are risk assessments and investigative leads, not findings of fact.",
    "Dataset labels are annotations from a data provider, not ground truth about criminal behavior.",
    "Clusters and heuristics are probabilistic; they can be wrong, especially with CoinJoin or custodial patterns.",
    "Performance on historical benchmarks does not predict performance on future or different data.",
    "Only Bitcoin on the listed datasets is validated.",
]

VALID_DECISION_STATUSES = {
    "flag_for_review",
    "low_risk_no_flag",
    "insufficient_evidence",
    "unreliable_period",
    "pattern_only",
    "model_disabled",
    "model_stale",
    "experimental_model_score",
}

VALID_EVAL_STATES = {"evaluated", "not_evaluated"}
VALID_CALIBRATION_STATES = {"fitted", "stale", "unavailable"}
VALID_HEURISTIC_VALIDATION = {"validated", "unvalidated", "validated_low_precision"}


@dataclass
class ComponentOutput:
    component_type: str
    model_id: str | None
    version: str | None
    evaluation_state: str
    calibrated_score: float | None
    calibration_status: str
    data_source: str | None
    evaluated_at: str | None = None


@dataclass
class EvidenceRecord:
    evidence_id: str
    evidence_type: str  # feature | relation | temporal_pattern | heuristic_hit | drift_note
    description: str
    value: Any
    direction: str  # increases_risk | decreases_risk | neutral
    magnitude: float
    explainer: str
    source_pointers: list[str] = field(default_factory=list)


@dataclass
class HeuristicHit:
    detector_name: str
    parameters: dict[str, Any]
    matched_structure: str
    confidence_qualifier: str
    validation_status: str  # validated | unvalidated


@dataclass
class EvidenceObject:
    case_id: str
    subject_type: str  # transaction | address | cluster
    subject_id: str
    versions: dict[str, str]
    decision: dict[str, Any]
    components: list[ComponentOutput]
    evidence_records: list[EvidenceRecord]
    heuristic_hits: list[HeuristicHit]
    data_quality: dict[str, Any]
    limitations: list[str]
    non_claims: list[str] = field(default_factory=lambda: list(STANDING_NON_CLAIMS))
    review: dict[str, Any] = field(default_factory=lambda: {"state": "pending", "reviewer_role": None, "timestamp": None})

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def validate_evidence_object(obj: EvidenceObject) -> None:
    """
    Enforce Evidence Object v1 contract rules:
    1. Version fields present (schema_version, code_version, split_id).
    2. Decision status is one of the 4 valid abstention/decision states.
    3. No component marked 'evaluated' without non-empty model_id and version.
    4. Any component marked 'not_evaluated' must have calibrated_score is None.
    5. Every evidence record has non-empty evidence_id and source_pointers.
    6. Every heuristic hit has valid validation_status ('validated' or 'unvalidated').
    7. Standing non-claims are present.
    """
    if not obj.case_id or not obj.subject_id:
        raise ValueError("EvidenceObject requires non-empty case_id and subject_id.")

    for req_ver in ("schema_version", "code_version", "split_id"):
        if not obj.versions.get(req_ver):
            raise ValueError(f"EvidenceObject.versions missing required key '{req_ver}'.")

    status = obj.decision.get("status")
    if status not in VALID_DECISION_STATUSES:
        raise ValueError(f"Invalid decision.status '{status}'; must be one of {sorted(VALID_DECISION_STATUSES)}.")

    for comp in obj.components:
        if comp.evaluation_state not in VALID_EVAL_STATES:
            raise ValueError(f"Invalid evaluation_state '{comp.evaluation_state}' for {comp.component_type}.")
        if comp.calibration_status not in VALID_CALIBRATION_STATES:
            raise ValueError(f"Invalid calibration_status '{comp.calibration_status}' for {comp.component_type}.")
        if comp.evaluation_state == "evaluated":
            if not comp.model_id or not comp.version:
                raise ValueError(
                    f"Evaluated component '{comp.component_type}' must declare non-empty model_id and version."
                )
        elif comp.evaluation_state == "not_evaluated" and comp.calibrated_score is not None:
            raise ValueError(
                f"Component '{comp.component_type}' is not_evaluated; calibrated_score must be None, not {comp.calibrated_score}."
            )

    for rec in obj.evidence_records:
        if not rec.evidence_id:
            raise ValueError("EvidenceRecord must have a non-empty evidence_id.")
        if not rec.source_pointers:
            raise ValueError(f"EvidenceRecord '{rec.evidence_id}' must have at least one source_pointer.")

    for hit in obj.heuristic_hits:
        if hit.validation_status not in VALID_HEURISTIC_VALIDATION:
            raise ValueError(
                f"HeuristicHit '{hit.detector_name}' has invalid validation_status '{hit.validation_status}'."
            )

    if len(obj.non_claims) < len(STANDING_NON_CLAIMS):
        raise ValueError("EvidenceObject must include all standing non-claims.")
