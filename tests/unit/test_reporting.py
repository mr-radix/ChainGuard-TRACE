"""Unit & safety tests for grounded reporting and deterministic claim verifier."""

from src.chainguard_trace.evidence.builder import build_evidence_object
from src.chainguard_trace.reporting.pipeline import (
    generate_grounded_report,
    verify_report,
)
from src.chainguard_trace.schema.evidence import (
    ComponentOutput,
    EvidenceRecord,
    HeuristicHit,
)


def _sample_ev():
    return build_evidence_object(
        case_id="case-r1",
        subject_type="transaction",
        subject_id="tx-99",
        code_version="0.1.0",
        split_id="fixed_chronological",
        decision_status="flag_for_review",
        calibrated_risk=0.8123,
        components=[
            ComponentOutput("tabular", "xgboost", "v1", "evaluated", 0.8123, "fitted", "elliptic")
        ],
        evidence_records=[
            EvidenceRecord(
                evidence_id="ev-1",
                evidence_type="feature",
                description="feature_53 attribution",
                value=0.45,
                direction="increases_risk",
                magnitude=0.45,
                explainer="local_perturbation",
                source_pointers=["elliptic:tx-99:feature_53"],
            )
        ],
        heuristic_hits=[
            HeuristicHit("peel_chain", {"max_ratio": 0.15}, "none", "none", "unvalidated")
        ],
        data_quality={"missing_fraction": 0.0},
        limitations=["dataset_label_uncertainty"],
    )


def test_grounded_report_passes_verifier():
    ev = _sample_ev()
    res = generate_grounded_report(ev, apply_verifier=True)
    m = res["verification"]["metrics"]
    assert m["unsupported_claim_rate"] == 0.0
    assert m["citation_accuracy"] == 1.0
    assert res["review_state"] == "pending"
    assert len(res["non_claims"]) == 5


def test_verifier_rejects_uncited_prohibited_and_mismatched_claims():
    ev = _sample_ev()
    bad_sentences = [
        "This sentence has no citation at all.",
        "The owner is a known criminal launderer [ev-1].",
        "Evidence ev-1 has value=99.99 [ev-1].",
        "Unknown citation [ev-999].",
        "Valid claim with exact value 0.45 [ev-1].",
    ]
    ver = verify_report(bad_sentences, ev)
    assert len(ver["accepted_sentences"]) == 1
    assert len(ver["rejected_sentences"]) == 4
    reasons = [r["reason"] for r in ver["rejected_sentences"]]
    assert "missing_citation" in reasons
    assert any(r.startswith("prohibited_term:") for r in reasons)
    assert "numeric_mismatch" in reasons
    assert "unknown_citation:ev-999" in reasons
