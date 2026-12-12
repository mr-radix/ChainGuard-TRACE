# Chapter 12: Using the App (Playground & Check Center)

## 12.1 Tool-by-Tool Guide

| Tool | What It Accepts | What It Outputs & Guardrails |
|---|---|---|
| **5-Min Tour** | Interactive synthetic walkthrough | Explains calibrated risk, abstention, step-43 collapse, and non-scored self-check quiz |
| **Benchmark Explorer** | Elliptic `txId` / time step | Calibrated risk, abstention reason, drift status, feature index attribution (no raw vectors; dataset annotation hidden per `D-28`) |
| **Model Lab** | Split & model comparison | Evaluation Cards, Model Ladder chart, Step-43 shift chart, Drift vs PSI chart, interactive Risk-Coverage |
| **Break It Labs** | Sliders & toggles | Time Machine (`40..49`), Missing-Data Lab (`E15`), Calibration Lab (`E7`) |
| **Try Your Own Data (Rows)** | CSV / pasted rows (benchmark schema) | Ephemeral tabular scoring with OOD abstention (`insufficient_evidence` for far rows); never stored or logged |
| **GraphSAGE (Comparison)** | Small synthetic/test graph JSON | Lower-performing comparison (`H1` negative) with graph-level OOD checks |
| **Heuristics Lab** | Small graph JSON or synthetic presets | Descriptive Pattern Status (`matched` / `not_matched`) + `E11` Evaluation Card + CoinJoin caution |
| **Live On-Chain Check** | Bitcoin mainnet address or `txid` | Esplora facts, capped subgraph, Pattern Status, exact-match public lists; **Live Model disabled (`D-25`)**; non-shareable |
| **API Sandbox** | Anonymous REST probes | Live calls to `/health`, `/v1/models`, `/v1/public/claims`, `/v1/heuristics` |

## 12.2 Decision Status Meanings
- **`flag_for_review`:** Calibrated score `>= 0.65` in a reliable period (lead for human review, not proof).
- **`low_risk_no_flag`:** Calibrated score `<= 0.25` in a reliable period (does not guarantee safety).
- **`insufficient_evidence`:** Abstention triggered by confidence band (`0.25..0.65`), OOD distance, or missing features.
- **`unreliable_period`:** Post-shift / drifted regime (e.g., Elliptic steps `43..49`).
- **`pattern_only`:** Live On-Chain Check output (facts + structural heuristics only; live ML model disabled).

*Evidence: `B8_4`, `web/src/pages/CheckCenter.tsx`, commit `c0c80de`*
