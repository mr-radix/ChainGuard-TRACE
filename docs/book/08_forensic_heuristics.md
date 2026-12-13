# Chapter 8: Forensic Heuristics and Pattern Status

## 8.1 Implemented Structural Detectors (`/v1/heuristics`)
`api/server.py` runs real graph detectors (never a static stub) on supplied transaction graphs, returning descriptive **Pattern Status** (`matched` / `not_matched` / `not_evaluated`):

| Detector | Parameters | Measured Benchmark (`E11`, `n=11,184`) | Known Failure Modes |
|---|---|---|---|
| `common_input_cluster` | Union-Find co-spent inputs | Unvalidated (no cluster labels) | Fails under **CoinJoin**, **PayJoin**, and custodial batching |
| `peel_chain` | `max_peel_ratio`, min hops | Unvalidated | Ambiguous vs normal change-address spending |
| `fan_in_out` | `out_degree >= 10` (`fanout_ge_10`) | Precision **`0.0000`**, Recall **`0.0000`** | High false positives on exchanges, mining pools, and batch payouts |
| `taint_tracing` | Policy: `haircut`, `poison`, `fifo` | Unvalidated | Accounting convention only; not legal tracing or proof |
| `behavior_drift` | Windowed degree/value shift | Unvalidated | Sensitive to fee-rate spikes and wallet software upgrades |

## 8.2 Strict Pattern-Status Semantics
- Heuristics **never** output `"safe"`, `"clean"`, `"low risk"`, or `"illicit"`.
- `"not_matched"` is always paired with `"does not indicate safety"`, and `"matched"` carries CoinJoin/truncation cautions and the detector's `E11` Evaluation Card.

*Evidence: `experiments/phase5_explain_actors/manifest.json`, `B5_explain_heuristics.txt`, commit `c0c80de`*
