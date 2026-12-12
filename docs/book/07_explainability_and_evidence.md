# Chapter 7: Explainability and Evidence Schema

- **Deletion Fidelity (E10, H5, n=100):** XGBoost local perturbation beats random-10 by `0.8030` and global-10 by `0.0988`; synthetic planted-motif recovery `1.0000`.
- **EvidenceObject v1.1.0 (`src/chainguard_trace/schema/evidence.py`):** Enforces version fields, valid decision statuses (`flag_for_review`, `low_risk_no_flag`, `insufficient_evidence`, `unreliable_period`, `pattern_only`, `model_disabled`, `model_stale`, `experimental_model_score`), explicit `not_evaluated` states (`calibrated_score=None`), non-empty `source_pointers`, and standing non-claims.

*Evidence: `B1_integrity.txt`, `B4_evidence_50.txt`, `B5_explain_heuristics.txt`, commit `fe53629`*
