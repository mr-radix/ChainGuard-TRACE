"""Unit & contract tests for Phase 5 modules (evidence builder, explainers, heuristics)."""

import numpy as np

from src.chainguard_trace.evidence.builder import build_evidence_object
from src.chainguard_trace.explain.explainer import (
    LocalPerturbationExplainer,
    deletion_fidelity_gap,
    insertion_recovery,
    planted_motif_recovery_rate,
    spearman_rank_stability,
)
from src.chainguard_trace.forensics.detectors import (
    detect_coinjoin_pattern,
    detect_monotonic_peel_chain,
    trace_taint_with_policy,
)
from src.chainguard_trace.schema.evidence import ComponentOutput, EvidenceRecord


def test_explainer_fidelity_and_planted_motif():
    # Synthetic planted-motif test: only features [0, 1] drive the output
    def predict_fn(X: np.ndarray) -> np.ndarray:
        z = 3.0 * X[:, 0] + 2.0 * X[:, 1]
        return 1.0 / (1.0 + np.exp(-z))

    x = np.array([2.0, 2.0, 0.1, -0.1, 0.05, -0.05, 0.0, 0.0])
    explainer = LocalPerturbationExplainer(predict_fn)
    attr = explainer.explain_instance(x)

    assert planted_motif_recovery_rate(attr, [0, 1], top_k=2) == 1.0
    gap = deletion_fidelity_gap(predict_fn, x, attr, k=2)
    assert gap["fidelity_gap"] > 0.0
    assert insertion_recovery(predict_fn, x, attr, k=2) > 0.9

    attr_noisy = explainer.explain_instance(x + 0.01)
    assert spearman_rank_stability(attr, attr_noisy) > 0.8


def test_forensic_detectors_and_evidence_builder():
    cj = detect_coinjoin_pattern(5, 5, equal_output_count=4)
    assert cj.validation_status == "unvalidated"
    assert cj.confidence_qualifier == "heuristic_low"

    peel = detect_monotonic_peel_chain([10.0, 9.5, 9.0, 8.6], max_peel_ratio=0.15, min_hops=3)
    assert peel.matched_structure == "3-hop monotonic peel"

    taint = trace_taint_with_policy([("a", "b", 6.0), ("a", "c", 4.0)], source_node="a", policy="haircut")
    assert taint["tainted_nodes"]["b"] == 0.6
    assert taint["truncated"] is False

    ev = build_evidence_object(
        case_id="c1",
        subject_type="transaction",
        subject_id="tx1",
        code_version="0.1.0",
        split_id="fixed_chronological",
        decision_status="flag_for_review",
        calibrated_risk=0.85,
        components=[
            ComponentOutput("tabular", "xgboost", "v1", "evaluated", 0.85, "fitted", "elliptic")
        ],
        evidence_records=[
            EvidenceRecord("ev1", "feature", "top feature", 2.0, "increases_risk", 0.4, "local_perturbation", ["elliptic:tx1:f0"])
        ],
        heuristic_hits=[cj, peel],
        data_quality={"missing_fraction": 0.0},
        limitations=["unvalidated_heuristics"],
    )
    assert ev.case_id == "c1"
