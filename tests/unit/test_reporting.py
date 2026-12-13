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


def test_verifier_rejects_full_adversarial_suite():
    ev = _sample_ev()
    adversarial = [
        "Transaction tx-99 has high risk.",  # 1. No citation
        "Transaction tx-99 has high risk [ev-999].",  # 2. Nonexistent citation
        "Evidence ev-1 has value 0.99 [ev-1].",  # 3. Wrong number
        "Case case-r1 has calibrated risk 0.11 [decision].",  # 4. Wrong [decision] risk
        "Evidence ev-1 was 0.45 not 0.99 [ev-1].",  # 5. Two nums (one wrong)
        "Evidence ev-1 decreases_risk with value 0.45 [ev-1].",  # 6. Wrong direction
        "Binance Hot Wallet received funds with value 0.45 [ev-1].",  # 7. Invented entity
        "The sender is guilty of fraud [ev-1].",  # 8. Guilt statement
        "This wallet is owned by Hydra [ev-1].",  # 9. Ownership statement
        "This is \uff50\uff52\uff4f\uff56\uff45\uff4e by clustering [ev-1].",  # 10. Unicode lookalike 'proven'
    ]
    ver = verify_report(adversarial, ev)
    assert len(ver["accepted_sentences"]) == 0
    assert len(ver["rejected_sentences"]) == len(adversarial)

    # Duplicated claim rejected on second occurrence
    dup = "Evidence ev-1 has value 0.45 [ev-1]."
    ver_dup = verify_report([dup, dup], ev)
    assert len(ver_dup["accepted_sentences"]) == 1
    assert ver_dup["rejected_sentences"][0]["reason"] == "duplicate_claim"
    assert len(ver_dup["verification_log"]) == 2


def test_verifier_rejects_extended_bypass_and_new_probes():
    ev = _sample_ev()
    extended = [
        "Evidence ev-1 has value 0.45 BTC [ev-1].",  # 11. Wrong units (attribution is unitless)
        "Evidence ev-1 has value 0.45 satoshis [ev-1].",  # 12. Wrong units (satoshis)
        "Transaction tx-100 has calibrated risk 0.8123 [decision].",  # 13. Changed txId
        "Case case-r999 has calibrated risk 0.8123 [decision].",  # 14. Mismatched case ID
        "This is \u0440r\u043ev\u0435n by evidence [ev-1].",  # 15. Cyrillic homoglyph ('рrоvеn')
        "Address belongs to darknet market [ev-1].",  # 16. Attribution ('belongs to')
        "This entity is a known scammer [ev-1].",  # 17. Prohibited 'scammer'
        "This transaction is court-ready evidence [decision].",  # 18. Prohibited 'court-ready'
        "Enterprise-grade detection confirms risk 0.8123 [decision].",  # 19. Prohibited 'enterprise-grade'
        "Immediate asset freeze recommended for tx-99 [decision].",  # 20. Prohibited 'asset freeze'
        "This system detects fraud with 99% accurate score [decision].",  # 21. Prohibited 'detects fraud' / '99% accurate'
        "Verified illicit actor on chain [ev-1].",  # 22. Prohibited 'verified' / 'illicit' label
        "Model score is safe and clean [decision].",  # 23. Prohibited 'safe' / 'clean'
        "Evidence ev-1 has value 0.4501 [ev-1].",  # 24. Subtle numeric perturbation
    ]
    ver = verify_report(extended, ev)
    assert len(ver["accepted_sentences"]) == 0, f"Slipped through: {ver['accepted_sentences']}"
    assert len(ver["rejected_sentences"]) == len(extended)
