# Chapter 8: Forensic Heuristics

`src/chainguard_trace/forensics/runner.py` executes 6 structural detectors (`common_input_clustering`, `coinjoin_heuristic`, `taint_trace` with `haircut`/`poison`/`fifo`, `monotonic_peel_chain`, `fanout_ge_10`, `behavior_drift`).
- **E11 Benchmark:** `fanout_ge_10` measured precision `0.0000`, recall `0.0000` at base rate `0.0569` on Elliptic++ test `40..49`.
- **Semantics:** Outputs are **pattern statuses** (`matched` / `not_matched` / `not_evaluable`), never verdicts; `not_matched` is always accompanied by *"does not indicate safety"*.

*Evidence: `B5_explain_heuristics.txt`, `experiments/phase5_explain_actors/manifest.json`, commit `7bcb945`*
