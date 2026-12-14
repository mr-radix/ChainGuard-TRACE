# Chapter 7: Explainability and the Evidence Object

## 7.1 Feature-Attribution Fidelity Audit (`E10`, `n=100`)

| Model Class | Deletion Gap vs Random | Deletion Gap vs Global | Stability / Audit Notes |
|---|---|---|---|
| **XGBoost (Served)** | **`+0.8030`** | **`+0.0988`** | Top-k local attributions outperform random & global baselines (`H5` supported for XGB) |
| **Random Forest** | Included in `E10` (`n=100`) | Included in `E10` (`n=100`) | Evaluated under identical deletion/insertion protocol |

## 7.2 Typed `EvidenceObject` Contract (`schema_version: 2.1.0`)

| Field | Type / Enum | Enforcement Rule |
|---|---|---|
| `decision_status` | `flag_for_review` \| `low_risk_no_flag` \| `insufficient_evidence` \| `unreliable_period` \| `pattern_only` \| `model_stale` | Every output carries an explicit decision state; `insufficient_evidence` is an explicit outcome |
| `calibrated_risk` | `float \| null` | `null` when abstained or live model disabled; never `0` for `not_evaluated` |
| `components` | `dict[str, ComponentStatus]` | Every component states `evaluated`, `not_evaluated`, or `abstained` with `model_id` & `version` |
| `evidence_records` | `list[EvidenceRecord]` | Must resolve to real identifiers (`txId` / `address`); synthetic/fabricated IDs rejected |
| `limitations` & `non_claims` | `list[str]` | Always populated with `D-26` leakage caveats and standing non-claims |

*Evidence: `docs/EVAL_REPORT_phase5_explain_actors.md`, `tests/contract/test_evidence_schema.py`, `B4_evidence_50.txt`, commit `c0c80de`*
