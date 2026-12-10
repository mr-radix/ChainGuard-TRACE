"""Grounded report retrieval, generation, and deterministic claim verification."""

import re
from collections.abc import Callable
from typing import Any

from src.chainguard_trace.schema.evidence import (
    STANDING_NON_CLAIMS,
    EvidenceObject,
    validate_evidence_object,
)

PROHIBITED_TERMS = (
    "criminal",
    "launderer",
    "guilty",
    "proven",
    "court-ready",
    "enterprise-grade",
    "owner is",
    "owned by",
)

_CITE_RE = re.compile(r"\[([A-Za-z0-9_.:-]+)\]")
_NUM_RE = re.compile(r"(?<![A-Za-z0-9_.-])(-?\d+(?:\.\d+)?)(?![A-Za-z0-9_.-])")


def retrieve_evidence_context(ev: EvidenceObject) -> dict[str, Any]:
    """Validate EvidenceObject and extract indexed evidence records and heuristics."""
    validate_evidence_object(ev)
    records_by_id = {rec.evidence_id: rec for rec in ev.evidence_records}
    heuristics_by_id = {f"heuristic:{h.detector_name}": h for h in ev.heuristic_hits}
    return {
        "case_id": ev.case_id,
        "subject_type": ev.subject_type,
        "subject_id": ev.subject_id,
        "decision_status": ev.decision.get("status"),
        "calibrated_risk": ev.decision.get("calibrated_risk"),
        "records_by_id": records_by_id,
        "heuristics_by_id": heuristics_by_id,
        "non_claims": list(ev.non_claims),
        "limitations": list(ev.limitations),
    }


def _default_grounded_draft(ctx: dict[str, Any]) -> list[str]:
    """Deterministic evidence-linked narrative generator (each sentence cites an ID)."""
    sentences: list[str] = [
        (
            f"Case {ctx['case_id']} for {ctx['subject_type']} {ctx['subject_id']} has decision status "
            f"{ctx['decision_status']} with calibrated risk {float(ctx['calibrated_risk']):.4f} [decision]."
        )
    ]
    for ev_id, rec in ctx["records_by_id"].items():
        sentences.append(
            f"Evidence {ev_id} ({rec.evidence_type}): {rec.description} "
            f"(value={rec.value}, direction={rec.direction}) [{ev_id}]."
        )
    for h_id, hit in ctx["heuristics_by_id"].items():
        sentences.append(
            f"Heuristic {hit.detector_name} matched {hit.matched_structure} "
            f"(validation_status={hit.validation_status}) [{h_id}]."
        )
    return sentences


def verify_report(
    sentences: list[str],
    ev: EvidenceObject,
) -> dict[str, Any]:
    """
    Deterministic claim verifier:
    - Rejects sentences with prohibited guilt/ownership/intent wording.
    - Checks every sentence cites at least one valid ID ('decision', evidence_id, or 'heuristic:<name>').
    - Checks numeric literals in cited evidence sentences match the underlying record value when numeric.
    """
    ctx = retrieve_evidence_context(ev)
    valid_ids = {"decision"} | set(ctx["records_by_id"].keys()) | set(ctx["heuristics_by_id"].keys())

    accepted: list[str] = []
    rejected: list[dict[str, str]] = []
    total_citations = 0
    valid_citations = 0

    for sent in sentences:
        s_clean = sent.strip()
        if not s_clean:
            continue
        low = s_clean.lower()
        prohibited_hit = next((term for term in PROHIBITED_TERMS if term in low), None)
        if prohibited_hit is not None:
            rejected.append({"sentence": s_clean, "reason": f"prohibited_term:{prohibited_hit}"})
            continue

        cites = _CITE_RE.findall(s_clean)
        if not cites:
            rejected.append({"sentence": s_clean, "reason": "missing_citation"})
            continue

        total_citations += len(cites)
        unknown_cites = [c for c in cites if c not in valid_ids]
        valid_citations += len(cites) - len(unknown_cites)
        if unknown_cites:
            rejected.append({"sentence": s_clean, "reason": f"unknown_citation:{unknown_cites[0]}"})
            continue

        # Check numeric consistency for cited evidence_records with numeric values
        num_mismatch = False
        for c in cites:
            if c in ctx["records_by_id"]:
                rec = ctx["records_by_id"][c]
                if isinstance(rec.value, (int, float)):
                    nums = [float(n) for n in _NUM_RE.findall(s_clean)]
                    if nums and not any(abs(n - float(rec.value)) <= 1e-2 for n in nums):
                        num_mismatch = True
                        break
        if num_mismatch:
            rejected.append({"sentence": s_clean, "reason": "numeric_mismatch"})
            continue

        accepted.append(s_clean)

    total_claims = len(accepted) + len(rejected)
    support_rate = float(len(accepted) / total_claims) if total_claims > 0 else 0.0
    unsupported_rate = float(len(rejected) / total_claims) if total_claims > 0 else 0.0
    citation_accuracy = float(valid_citations / total_citations) if total_citations > 0 else 0.0

    return {
        "accepted_sentences": accepted,
        "rejected_sentences": rejected,
        "non_claims": list(STANDING_NON_CLAIMS),
        "review_state": ev.review.get("state", "pending"),
        "metrics": {
            "total_claims": total_claims,
            "supported_claims": len(accepted),
            "unsupported_claims": len(rejected),
            "claim_support_rate": support_rate,
            "unsupported_claim_rate": unsupported_rate,
            "citation_accuracy": citation_accuracy,
        },
    }


def generate_grounded_report(
    ev: EvidenceObject,
    generator_fn: Callable[[dict[str, Any]], list[str]] | None = None,
    apply_verifier: bool = True,
) -> dict[str, Any]:
    """Run retrieval -> generation -> optional deterministic verification."""
    ctx = retrieve_evidence_context(ev)
    draft = generator_fn(ctx) if generator_fn is not None else _default_grounded_draft(ctx)
    verified = verify_report(draft, ev)
    if apply_verifier:
        output_sentences = verified["accepted_sentences"]
    else:
        output_sentences = [s.strip() for s in draft if s.strip()]
    return {
        "case_id": ev.case_id,
        "report_sentences": output_sentences,
        "non_claims": list(STANDING_NON_CLAIMS),
        "review_state": ev.review.get("state", "pending"),
        "verification": verified,
    }
