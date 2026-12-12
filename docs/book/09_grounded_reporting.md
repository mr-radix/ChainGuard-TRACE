# Chapter 9: Grounded Reporting and Adversarial Verification

## 9.1 Claims-First Pipeline (`E14`, `n=30` Synthetic Cases)
Every generated narrative statement must cite a valid `evidence_id` from the underlying `EvidenceObject`. A deterministic verifier checks every claim against the object before output:

| Setting | Unsupported Claim Rate (`E14`) | Behavior |
|---|---|---|
| `S1_unconstrained` | **`1.0000`** (`100%`) | Free-form generation invents ungrounded numbers and identifiers |
| `S2_retrieved_no_verifier` | **`0.9056`** (`90.56%`) | Retrieval alone still hallucinates unsupported claims |
| `S3_retrieved_plus_verifier` | **`0.0000`** (`0.00%`) | Deterministic verifier blocks every unsupported or mismatched claim |

## 9.2 Adversarial Verifier Suite & Why Reporting UI Is Hidden
- `tests/unit/test_reporting.py` tests `14+` adversarial probes: wrong units, changed `txId`, **Cyrillic homoglyph** spoofing, mismatched `case_id`, and fabricated metrics.
- **Why Hidden in Web UI (`H6 UNVERIFIED`):** Under `PROTOCOL.md` Amendment `A6`, enabling the Reports tab requires evaluation across `>=2` real LLM families on `>=30` archived cases. Because `E14` used deterministic synthetic templates (`0` real LLM families), **H6 remains `UNVERIFIED`** and the Reports UI stays hidden.

*Evidence: `experiments/phase6_reporting/manifest.json`, `B6_reporting_verifier.txt`, commit `c0c80de`*
