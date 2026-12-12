# Chapter 15: Licences and Publication Policy

## 15.1 Redistribution Classification

| Asset Class | Licence / Terms | Publication Policy |
|---|---|---|
| **Source Code, Configs, Docs, Metrics, Synthetic Fixtures** | `LICENSE` (Non-Commercial Personal & Educational Use) | **PUBLISH** |
| **Raw / Processed Elliptic Data & Mappings** | `CC BY-NC-ND 4.0` (Elliptic) | **DO NOT PUBLISH** (`Dataset/` git-ignored; no raw feature vectors) |
| **Elliptic++ Files & Actor Labels** | No upstream licence found (`D-27`) | **DO NOT PUBLISH / DO NOT SERVE** |
| **BitcoinHeist** | `CC BY 4.0` | **DO NOT REDISTRIBUTE** raw CSV; link upstream UCI source |
| **Model Weights & Per-Node Outputs** | Derivative of Elliptic | **ASK FIRST** (withheld pending written owner permission) |

## 15.2 Git History Cleanup Gate (`F-02`)
Pre-cleanup repository history contains `exported_models/*.joblib` and `elliptic_graphsage.pt` blobs. Target `T1` (Public GitHub) is **NOT READY** until the fresh-clone cleanup script in `docs/readiness/HISTORY_CLEANUP.md` is executed before pushing.

*Evidence: `LICENSE`, `NOTICE`, `DATA_LICENSES.md`, `docs/readiness/HISTORY_CLEANUP.md`, commit `c0c80de`*
