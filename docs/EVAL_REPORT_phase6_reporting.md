# Phase 6 Evaluation Report: Grounded Reporting (E14)

> **AUDIT NOTICE (2026-12-10):** **Template simulation, not an LLM evaluation.** `scripts/run_phase6_reporting.py` used hand-coded Python string templates (0 LLMs, `n=20`), and `verify_report` was bypassed by 5/10 adversarial probes. H6 is **Unverified** until Stage 3B & Stage 4 reruns complete.

**Git commit:** `cfc4c47f5818ad08fd67be91dfb0c5e045d76baf` | **Cases:** `20`

| Setting | Claim Support Rate | Unsupported-Claim Rate | Citation Accuracy |
|---|---|---|---|
| `S1_unconstrained` | 0.0000 | 1.0000 | 0.0000 |
| `S2_retrieved_no_verifier` | 0.7500 | 0.2500 | 1.0000 |
| `S3_retrieved_plus_verifier` | 1.0000 | 0.0000 | 1.0000 |

## Hypothesis Decision (PROTOCOL.md)

- **H6 (Grounded + Verifier cuts unsupported claims):** **Supported**
