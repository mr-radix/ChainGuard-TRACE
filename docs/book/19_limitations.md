# Chapter 19: Complete Limitations and Open Problems

| Limitation | Scope Affected | Root Cause & Mitigation |
|---|---|---|
| **Feature-Level Leakage (`D-26`)** | All Elliptic benchmarks | Local features include block-`575,059` aggregates; train/test share addresses |
| **Historical Era (`2016–2017`)** | Elliptic & Elliptic++ | Mostly pre-SegWit; does not reflect modern Taproot/Lightning/DeFi flows |
| **Step-43 Regime Collapse** | Steps `43..49` | AP drops `0.8870` -> `0.0387` with `0`-step feature-drift lead time (`H3` negative) |
| **Unverifiable Provider Labels** | All labeled benchmarks | Provider labels are annotations, not ground truth (`77.15%` unknown) |
| **Unvalidated Heuristics** | `E11` / Live Check | `fanout_ge_10` measured `0.0000` precision/recall; pattern status only |
| **Live Model Disabled (`D-25`)** | Live 2026 chain data | No validated live model exists; live scoring disabled |
| **Reporting `H6` Unverified** | Reports UI | `0` real LLM families evaluated (`E14` synthetic only); UI stays hidden |

*Evidence: `docs/CLAIMS.md`, `docs/readiness/final_readiness_report.md`, commit `c0c80de`*
