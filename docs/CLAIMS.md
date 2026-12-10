# ChainGuard-TRACE Claims Register

> **Rule:** No claim enters `README.md`, documentation, dashboard, or API text without a register entry here.

| Claim | Source `file:line` | Status | Evidence |
|---|---|---|---|
| "enterprise-grade" / "court-ready" / "immediate asset freeze / FIU escalation" | `README.md:8`, `notes.md:23,268` (prior) | **Unsupported** (Removed/Softened) | No calibration, auth, or legal validation; Engine W false-alarm share >96% (`docs/EVAL_REPORT_engine_w.md:15`). |
| Multi-chain scanning for ETH/USDT/SOL/XRP/XMR | `docs/MULTI_CHAIN_ARCHITECTURE.md:3`, `README.md:8,23` (prior) | **Unsupported** (Banner added; README softened) | Only Bitcoin datasets exist; `src/model_serving.py:463,533` rejects non-BTC with HTTP 422; `src/multichain_pipeline.py` is schema normalization only. |
| "zero temporal data leakage" on Elliptic GNN | `README.md:15,198`, `notes.md:65` (prior) | **Unsupported** (Softened; open Phase 0 debt) | `src/models/elliptic_gnn.py:198-200` standardizes across ALL nodes (including val/test steps). |
| "Temporal Graph Neural Network" for Elliptic model | `notes.md:12,170` (prior) | **Unsupported** (Softened) | `src/models/elliptic_gnn.py:45-60` is a static 2-layer GraphSAGE evaluated on a chronological split. |
| "peel-chain ... incremental decay" | `README.md:19` (prior) | **Unsupported** (Softened) | `src/graph_analysis.py:297-299` checks `peel_ratio <= max_peel_ratio` per hop; no monotonic decay check; unvalidated against labels. |
| "proven to be the same entity" (common-input clustering) | `notes.md:218` (prior) | **Unsupported** (Softened) | `src/graph_analysis.py:31-47` is a heuristic that breaks under CoinJoin/PayJoin. |
| "XGBoost highest PR-AUC" (legacy tabular) | `notes.md:165` | **Unsupported** (In-sample/CV only) | On held-out 2016–2017 temporal split, XGBoost PR-AUC is `0.0318` vs `0.0256` base rate (`docs/EVAL_REPORT_engine_w.md:113,121`). |
| `exported_models/model_registry.json` benchmark numbers | `exported_models/model_registry.json:3-103` | **Unsupported** (Marked STALE) | Generated from `sample_size=500` with `train == test` (7 positives); cannot be reproduced on held-out data. |
| `/predict/risk` derives `gnn_score`/`anomaly_score` from ransomware score | `origin/main:src/model_serving.py:336-337` | **Fixed locally** (on `HEAD`) | `src/model_serving.py:609-620` passes caller values (`None` by default); `src/risk_scoring.py:81-154` renormalizes over active signals. |
| Engine W temporal collapse on BitcoinHeist (2016–2017) | `docs/EVAL_REPORT_engine_w.md:15-19` | **Supported** | Reproducible via `src/training/pipeline.py` (`eval_full_20261014_144146` / `161123`): XGBoost PR-AUC `0.0318`, RF `0.0314`, base rate `0.0256`. |
| Elliptic held-out temporal split: RF F1 `0.6551` (AP `0.6638`) vs GraphSAGE F1 `0.3566` (AP `0.2813`); collapse from step 43 | `audit_output/eval_elliptic_and_bh.py` | **Needs re-measure** | Single seed (`42`), untuned GraphSAGE (`30` epochs, threshold `0.5`), train-only scaling; must be re-run multi-seed in Phase 2. |
