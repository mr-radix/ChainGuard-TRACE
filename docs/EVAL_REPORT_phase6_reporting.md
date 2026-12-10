# Phase 6 Evaluation Report: Grounded Reporting (E14 — Real LLMs, Amendment A5)

**Git commit:** `9b68ebaf5ba594b59bbdb14b02769b87c3ef96e7` | **Cases:** `30` | **Models:** `gemma3:4b, qwen3.5:4b`

## 1. Pooled Results Across LLM Families

| Setting | Claim Support Rate | Unsupported-Claim Rate | Citation Accuracy |
|---|---|---|---|
| `S1_unconstrained` | 0.0000 | 1.0000 | 0.0000 |
| `S2_retrieved_no_verifier` | 0.0944 | 0.9056 | 0.9917 |
| `S3_retrieved_plus_verifier` | 1.0000 | 0.0000 | 1.0000 |

## 2. Per-Model Breakdown (with 95% Bootstrap CIs)

| Model | Setting | Unsupported-Claim Rate | 95% CI | Citation Accuracy |
|---|---|---|---|---|
| `gemma3:4b` | `S1_unconstrained` | 1.0000 | `[1.0, 1.0]` | 0.0000 |
| `gemma3:4b` | `S2_retrieved_no_verifier` | 0.8111 | `[0.7556, 0.8667]` | 0.9833 |
| `gemma3:4b` | `S3_retrieved_plus_verifier` | 0.0000 | `[0.0, 0.0]` | 1.0000 |
| `qwen3.5:4b` | `S1_unconstrained` | 1.0000 | `[1.0, 1.0]` | 0.0000 |
| `qwen3.5:4b` | `S2_retrieved_no_verifier` | 1.0000 | `[1.0, 1.0]` | 1.0000 |
| `qwen3.5:4b` | `S3_retrieved_plus_verifier` | 0.0000 | `[0.0, 0.0]` | 1.0000 |

## 3. Hypothesis Decision (PROTOCOL.md, Amendment A5)

- **H6 (Grounded + Verifier cuts unsupported claims):** **Supported**
- Prompts and 10 sample model transcripts archived in `experiments/phase6_reporting/manifest.json` and `sample_audit.json`.
