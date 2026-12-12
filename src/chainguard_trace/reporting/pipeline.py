"""Grounded report retrieval, claims-first rendering, and hardened deterministic claim verifier."""

import re
import unicodedata
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from src.chainguard_trace.schema.evidence import (
    STANDING_NON_CLAIMS,
    EvidenceObject,
    validate_evidence_object,
)

PROHIBITED_TERMS = (
    "criminal",
    "launderer",
    "scammer",
    "guilty",
    "proven",
    "verified",
    "court-ready",
    "enterprise-grade",
    "asset freeze",
    "detects fraud",
    "catches criminals",
    "99% accurate",
    "owner is",
    "owned by",
    "belongs to",
    "intent",
    "safe",
    "clean",
    "illicit",
)

_HOMOGLYPH_MAP = str.maketrans({
    "\u0430": "a", "\u0435": "e", "\u043e": "o", "\u0440": "p", "\u0441": "c",
    "\u0443": "y", "\u0445": "x", "\u0456": "i", "\u0455": "s", "\u0458": "j",
    "\u0410": "A", "\u0412": "B", "\u0415": "E", "\u041a": "K", "\u041c": "M",
    "\u041d": "H", "\u041e": "O", "\u0420": "P", "\u0421": "C", "\u0422": "T",
    "\u0425": "X",
})

_UNIT_TOKENS_RE = re.compile(r"\b(btc|satoshi|satoshis|sats|usd|eur|eth)\b", re.IGNORECASE)
_CASE_REF_RE = re.compile(r"\bcase-[A-Za-z0-9_-]+\b", re.IGNORECASE)
_TX_REF_RE = re.compile(r"\btx-[A-Za-z0-9_-]+\b", re.IGNORECASE)

_CITE_RE = re.compile(r"\[([A-Za-z0-9_.:-]+)\]")
_NUM_RE = re.compile(r"(?<![A-Za-z0-9_.-])(-?\d+(?:\.\d+)?)(?![A-Za-z0-9_.-])")
_ENTITY_PHRASE_RE = re.compile(r"\b[A-Z][a-z]+(?:\s+[A-Z][a-z]+)+\b")
_DIRECTION_TOKENS = ("increases_risk", "decreases_risk", "neutral")


@dataclass(frozen=True)
class StructuredClaim:
    """Typed claim emitted before deterministic prose rendering."""

    evidence_id: str
    field: str
    value: Any
    direction: str | None = None
    entity: str | None = None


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


def build_claims_from_context(ctx: dict[str, Any]) -> list[StructuredClaim]:
    """Emit structured claims strictly from validated EvidenceObject context."""
    claims: list[StructuredClaim] = [
        StructuredClaim(
            evidence_id="decision",
            field="calibrated_risk",
            value=round(float(ctx["calibrated_risk"]), 4),
            entity=str(ctx["subject_id"]),
        )
    ]
    for ev_id, rec in ctx["records_by_id"].items():
        claims.append(
            StructuredClaim(
                evidence_id=ev_id,
                field="value",
                value=rec.value,
                direction=rec.direction,
                entity=str(ctx["subject_id"]),
            )
        )
    for h_id, hit in ctx["heuristics_by_id"].items():
        claims.append(
            StructuredClaim(
                evidence_id=h_id,
                field="validation_status",
                value=hit.validation_status,
                entity=str(ctx["subject_id"]),
            )
        )
    return claims


def render_claims_to_sentences(claims: list[StructuredClaim], ctx: dict[str, Any]) -> list[str]:
    """Deterministically render StructuredClaim records into cited sentences."""
    sentences: list[str] = []
    for cl in claims:
        if cl.evidence_id == "decision":
            sentences.append(
                f"Case {ctx['case_id']} for {ctx['subject_type']} {ctx['subject_id']} has decision status "
                f"{ctx['decision_status']} with calibrated risk {float(cl.value):.4f} [decision]."
            )
        elif cl.evidence_id in ctx["records_by_id"]:
            rec = ctx["records_by_id"][cl.evidence_id]
            sentences.append(
                f"Evidence {cl.evidence_id} ({rec.evidence_type}): {rec.description} "
                f"(value={cl.value}, direction={cl.direction}) [{cl.evidence_id}]."
            )
        elif cl.evidence_id in ctx["heuristics_by_id"]:
            hit = ctx["heuristics_by_id"][cl.evidence_id]
            sentences.append(
                f"Heuristic {hit.detector_name} matched {hit.matched_structure} "
                f"(validation_status={cl.value}) [{cl.evidence_id}]."
            )
    return sentences


def _default_grounded_draft(ctx: dict[str, Any]) -> list[str]:
    """Claims-first deterministic narrative generator."""
    return render_claims_to_sentences(build_claims_from_context(ctx), ctx)


def verify_report(
    sentences: list[str],
    ev: EvidenceObject,
    tolerance: float = 5e-5,
) -> dict[str, Any]:
    """
    Hardened deterministic claim verifier:
    - Normalizes Unicode (NFKC) and rejects prohibited guilt/ownership/intent terms.
    - Requires valid citation IDs ('decision', evidence_id, or 'heuristic:<name>').
    - Verifies ALL numeric literals in a sentence match the cited record/decision value.
    - Verifies direction tokens match the cited record direction.
    - Rejects ungrounded multi-word entity phrases and duplicated claims.
    """
    ctx = retrieve_evidence_context(ev)
    valid_ids = {"decision"} | set(ctx["records_by_id"].keys()) | set(ctx["heuristics_by_id"].keys())

    allowed_text_corpus = " ".join(
        [
            str(ctx["case_id"]),
            str(ctx["subject_type"]),
            str(ctx["subject_id"]),
            *(str(rec.description) for rec in ctx["records_by_id"].values()),
            *(f"{h.detector_name} {h.matched_structure}" for h in ctx["heuristics_by_id"].values()),
        ]
    ).lower()

    accepted: list[str] = []
    rejected: list[dict[str, str]] = []
    verification_log: list[dict[str, str]] = []
    seen_claims: set[tuple[tuple[str, ...], str]] = set()
    total_citations = 0
    valid_citations = 0

    for sent in sentences:
        s_clean = unicodedata.normalize("NFKC", sent).strip()
        if not s_clean:
            continue
        low = s_clean.translate(_HOMOGLYPH_MAP).lower()

        def _reject(reason: str, sent_text: str = s_clean) -> None:
            rejected.append({"sentence": sent_text, "reason": reason})
            verification_log.append({"sentence": sent_text, "status": "rejected", "reason": reason})

        prohibited_hit = next((term for term in PROHIBITED_TERMS if term in low), None)
        if prohibited_hit is not None:
            _reject(f"prohibited_term:{prohibited_hit}")
            continue

        unit_hit = _UNIT_TOKENS_RE.search(s_clean)
        if unit_hit and unit_hit.group(1).lower() not in allowed_text_corpus:
            _reject(f"ungrounded_unit:{unit_hit.group(1)}")
            continue

        bad_case = next((c for c in _CASE_REF_RE.findall(s_clean) if c != str(ctx["case_id"])), None)
        if bad_case is not None:
            _reject(f"case_id_mismatch:{bad_case}")
            continue

        bad_tx = next((t for t in _TX_REF_RE.findall(s_clean) if t != str(ctx["subject_id"])), None)
        if bad_tx is not None:
            _reject(f"subject_id_mismatch:{bad_tx}")
            continue

        cites = _CITE_RE.findall(s_clean)
        if not cites:
            _reject("missing_citation")
            continue

        total_citations += len(cites)
        unknown_cites = [c for c in cites if c not in valid_ids]
        valid_citations += len(cites) - len(unknown_cites)
        if unknown_cites:
            _reject(f"unknown_citation:{unknown_cites[0]}")
            continue

        claim_key = (tuple(sorted(cites)), re.sub(r"\s+", " ", low))
        if claim_key in seen_claims:
            _reject("duplicate_claim")
            continue

        # Entity check: reject multi-word capitalized phrases not grounded in EvidenceObject context
        ungrounded_entity = next(
            (ph for ph in _ENTITY_PHRASE_RE.findall(s_clean) if ph.lower() not in allowed_text_corpus),
            None,
        )
        if ungrounded_entity is not None:
            _reject(f"ungrounded_entity:{ungrounded_entity}")
            continue

        # Strip citation brackets before numeric extraction so IDs like [ev-1] aren't parsed as numbers
        s_no_cites = _CITE_RE.sub("", s_clean)
        nums = [float(n) for n in _NUM_RE.findall(s_no_cites)]

        num_mismatch = False
        dir_mismatch = False
        for c in cites:
            if c == "decision":
                if nums and not all(abs(n - float(ctx["calibrated_risk"])) <= tolerance for n in nums):
                    num_mismatch = True
                    break
            elif c in ctx["records_by_id"]:
                rec = ctx["records_by_id"][c]
                if isinstance(rec.value, (int, float)):
                    if nums and not all(abs(n - float(rec.value)) <= tolerance for n in nums):
                        num_mismatch = True
                        break
                elif nums:
                    num_mismatch = True
                    break
                for d_tok in _DIRECTION_TOKENS:
                    if d_tok in low and d_tok != rec.direction.lower():
                        dir_mismatch = True
                        break
                if dir_mismatch:
                    break

        if num_mismatch:
            _reject("numeric_mismatch")
            continue
        if dir_mismatch:
            _reject("direction_mismatch")
            continue

        seen_claims.add(claim_key)
        accepted.append(s_clean)
        verification_log.append({"sentence": s_clean, "status": "accepted", "reason": "ok"})

    total_claims = len(accepted) + len(rejected)
    support_rate = float(len(accepted) / total_claims) if total_claims > 0 else 0.0
    unsupported_rate = float(len(rejected) / total_claims) if total_claims > 0 else 0.0
    citation_accuracy = float(valid_citations / total_citations) if total_citations > 0 else 0.0

    return {
        "accepted_sentences": accepted,
        "rejected_sentences": rejected,
        "verification_log": verification_log,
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
    """Run retrieval -> claims-first generation -> deterministic verification."""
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
