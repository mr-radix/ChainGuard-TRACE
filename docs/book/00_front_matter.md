# ChainGuard-TRACE: Technical & Operational Reference Book

**Version:** `v0.1.1-trace` | **Commit:** `fe53629` | **Date:** 2026-12-12  
**Licence:** Non-Commercial Personal & Educational Use License (`LICENSE`; see `DATA_LICENSES.md` & `NOTICE`)

## Standing Non-Claims
1. Outputs are **risk assessments and investigative leads for human review**, never findings of fact or proof of crime.
2. Dataset labels are annotations from a data provider, not ground truth.
3. Clusters and heuristics are probabilistic; they can be wrong, especially with CoinJoin, PayJoin, or custodial wallets.
4. Performance on historical benchmarks does not predict performance on future or live data.
5. **Bitcoin only.** Non-Bitcoin chains return `not supported`.

## How to Read This Book
- **Investigator / Analyst:** Chapters 1, 2, 7, 8, 12, 16.
- **ML Researcher:** Chapters 3, 4, 5, 6, 9, 10, 18, 19.
- **Operator / Security Engineer:** Chapters 11, 13, 17, 18.
- **Legal / Compliance Reviewer:** Chapters 14, 15, 16 & Appendix K.

## Executive Summary
- **What Works:** Tuned tabular XGBoost on Elliptic (`AP 0.6744`), validation-fitted Platt calibration (`ECE 0.0479 -> 0.0242`), selective abstention at `0.50` coverage (`0.0073` risk vs `0.0281` always-predict), SHA-256 allowlisted artifact loading, and deterministic report verification (`0.0000` unsupported claims).
- **What Does Not Work:** Static GNNs (`AP 0.4235`, **H1 Negative**), hybrid temporal gating (`0/4` windows outside 1-std, **H2 Not Supported**), unsupervised feature-mean drift lead time (`first_alert_step=None`, **H3 Negative**), Engine W BitcoinHeist (`0.0318` PR-AUC vs `0.0256` base rate), and standalone degree heuristics (`0.0000` precision/recall, **E11**).
- **What Is Disabled / Unknown:** Live 2026 chain ML scoring (`Decision D-25`: Track L deferred); Elliptic++ public serving (`Decision D-27`); dataset annotation display (`Decision D-28`, hidden pending counsel permission).

*Evidence: `B2_manifests.txt`, `A2_dataset_sha256.txt`, commit `fe53629`*
