# Phase 7 Evaluation Report: Efficiency & Robustness (E15)

**Git commit:** `cfc4c47f5818ad08fd67be91dfb0c5e045d76baf`
- **Train time:** `2.241s` | **Batch inference latency:** `0.00060 ms/tx` (`n=11,184`)

| Scenario | AP | F1 | Brier |
|---|---|---|---|
| `clean` | 0.6710 | 0.5780 | 0.0414 |
| `missing_attrs_10pct` | 0.6042 | 0.5882 | 0.0374 |
| `missing_attrs_30pct` | 0.3961 | 0.3130 | 0.0432 |
| `missing_attrs_50pct` | 0.2237 | 0.0633 | 0.0516 |
| `incomplete_neighborhood_zeroed` | 0.6356 | 0.6722 | 0.0285 |
