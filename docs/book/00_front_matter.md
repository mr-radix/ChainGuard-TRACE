# ChainGuard-TRACE: Technical & Operational Reference Book

**Version:** `v0.1.1-trace` | **Commit:** `b77c4e2` | **Date:** 2026-12-12  
**Licence:** Non-Commercial Personal & Educational Use License (`LICENSE`; see `DATA_LICENSES.md` & `NOTICE`)

## 0.1 Standing Non-Claims
1. Outputs are **risk assessments and investigative leads for human review**, never findings of fact or proof of crime.
2. Dataset labels are annotations from a data provider, not ground truth.
3. Clusters and heuristics are probabilistic; they can be wrong, especially with CoinJoin, PayJoin, or custodial wallets.
4. Performance on historical benchmarks does not predict performance on future or live data.
5. **Bitcoin only.** Non-Bitcoin chains return `not supported`.

## 0.2 How to Read This Book
- **Investigator / Analyst:** Chapters 1, 2, 7, 8, 12, 16.
- **ML Researcher:** Chapters 3, 4, 5, 6, 9, 10, 18, 19.
- **Operator / Security Engineer:** Chapters 11, 13, 17, 18.
- **Legal / Compliance Reviewer:** Chapters 14, 15, 16, 19.

## 0.3 Executive Summary

| Category | Finding / Component | Measured Outcome (Clean-HEAD) | Operational Status |
|---|---|---|---|
| **What Works** | Tuned Tabular XGBoost (`E2`) | AP `0.6744`, F1 `0.7078` (Elliptic `40..49`, pre-shift `0.8870`) | Served in Benchmark Explorer & Rows |
| **What Works** | Platt Calibration (`E7`) & Abstention (`H4`) | ECE `0.0479` -> `0.0242`; `0.50` cov risk `0.0073` vs `0.0281` | Active on all scored outputs |
| **What Works** | SHA-256 Artifact Loader & Verifier (`E14`) | Tampered artifacts refused; synthetic unsupported claims `1.0000` -> `0.0000` | Enforced on startup; Reporting UI hidden |
| **Negative Result** | Static GraphSAGE (`H1`) & Hybrid (`H2`) | GraphSAGE AP `0.4235`; Hybrid `0.5248` (`0/4` windows) | Shown as lower-performing comparisons |
| **Negative Result** | Feature Drift (`H3`), Heuristics (`E11`), Engine W | Drift `first_alert_step=None`; heuristics `0.0000`/`0.0000`; Engine W `0.0318` | Reported plainly; Engine W retired |
| **Disabled / Deferred** | Live 2026 ML Scoring (`D-25`), Elliptic++ (`D-27`) | No validated model for live 2026 chain data | Disabled (`Experimental live model: not enabled`) |

*Evidence: `B2_manifests.txt`, `A2_dataset_sha256.txt`, commit `b77c4e2`*
