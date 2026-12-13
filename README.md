# ChainGuard-TRACE

**Bitcoin Transaction-Graph Risk Analysis, Temporal Evaluation & Evidence-Linked Tracing**

[![Python](https://img.shields.io/badge/Python-3.12-blue.svg)](https://www.python.org/)
[![PyTorch](https://img.shields.io/badge/PyTorch-GNN-ee4c2c.svg)](https://pytorch.org/)
[![XGBoost](https://img.shields.io/badge/XGBoost-Tabular-green.svg)](https://xgboost.readthedocs.io/)
[![Tests](https://github.com/mr-radix/ChainGuard-TRACE/actions/workflows/test.yml/badge.svg)](https://github.com/mr-radix/ChainGuard-TRACE/actions/workflows/test.yml)
[![License](https://img.shields.io/badge/License-Non--Commercial-red.svg)](LICENSE)

**ChainGuard-TRACE** is a research-grade Bitcoin transaction-graph risk-analysis system built to produce **calibrated, explainable, evidence-linked risk leads for human investigators**, and to measure honestly when those leads can and cannot be trusted over time.

> **Core Thesis:** *Graph and temporal models may add value on some periods, but a forensic system must prove it generalizes to future periods, say when it does not know, and tie every statement to reproducible evidence.*

---

## Standing Non-Claims

1. Outputs are **risk assessments and investigative leads**, not findings of fact.
2. Dataset labels are annotations from a data provider, not ground truth about criminal behavior.
3. Clusters and heuristics are probabilistic; they can be wrong, especially with CoinJoin or custodial patterns.
4. Performance on historical benchmarks does not predict performance on future or different data.
5. **Only Bitcoin on the listed datasets is validated** (other chains in `src/multichain_pipeline.py` are schema normalization only).

---

## Current Status & Empirical Findings

| Component | Status | Notes |
|---|---|---|
| **Engine W (BitcoinHeist)** | **Research-Only (`research/engine_w/`)** | Leakage-free temporal eval (`2016–2017`) yielded PR-AUC `0.0318` vs `0.0256` base rate (>96% false alarms). See [research/engine_w/EVAL_REPORT_engine_w.md](research/engine_w/EVAL_REPORT_engine_w.md) and [docs/DECISIONS.md](docs/DECISIONS.md). |
| **ChainGuard-TRACE Core (`src/chainguard_trace/`)** | **Phase 0–5 Complete (H1/H3 Negative)** | Chronological split with feature-level leakage caveats (`D-26`; `1..34` train, `35..39` val, `40..49` test). XGBoost AP `0.6744` (engineered) / `0.6710` (native) beats static GNNs (`0.4235`, **H1 Negative**). Pre-shift (`40..42`) AP `0.8870` collapses to `0.0387` post-shift (`43..49`); drift did not fire early (**H3 Negative**). |
| **Hybrid & Reliability (`H2`, `H4`, `E10`)** | **Evaluated (Stage 4 Complete)** | `H2` (Negative under Amendment A2: `0/4` rolling windows) and `H4` (Inconclusive at `0.9874` cov; Supported at `0.50` cov) in [docs/CLAIMS.md](docs/CLAIMS.md). `E14` rerun with 2 local LLM families (`n=30`, **H6 Supported**). |
| **Graph Heuristics (`src/chainguard_trace/forensics/`)** | **Unvalidated Heuristics** | CoinJoin downgrade, bounded taint (`haircut`/`poison`/`fifo`), monotonic peel chain, UTXO clustering & fan-in/out. Standalone degree rules scored `0.0000` prec/rec in E11. |
| **API & Serving (`api/server.py`)** | **Live (`POST /v1/score` Wired)** | Bearer RBAC, restricted CORS, BTC-only (`422` otherwise), SHA-256 allowlisted `artifacts/release/` XGBoost + Platt runtime. `exported_models/model_registry.json` is legacy/stale by design. |
| **Test Suite & CI** | **Automated CI (`pytest`, `ruff`, `mypy`)** | Verified via `.venv/bin/pytest -q`, `ruff`, and `mypy` in [`.github/workflows/test.yml`](.github/workflows/test.yml). |

---

## Quickstart

### 1. Installation (Pinned Environment)

```bash
git clone https://github.com/mr-radix/ChainGuard-TRACE.git
cd ChainGuard-TRACE
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.lock.txt
```

### 2. Run Automated Tests

```bash
pytest tests/ -q
```

### 3. Reproducible Engine W Evaluation (Research-Only)

```bash
python3 -m src.training.pipeline --mode smoke --output-dir artifacts/smoke_check
```

### 4. Secured REST API (`api/server.py`, BTC-Only)

```bash
CHAINGUARD_TRACE_API_TOKEN=dev-token python3 -m api.server
```

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/health` | Service health check and standing non-claims |
| `GET` | `/v1/models` | List allowlisted, SHA-256 verified models |
| `POST` | `/v1/score` | Score dataset-indexed BTC transaction ID and return `EvidenceObject` v1 |
| `GET` | `/v1/evidence/<case_id>` | Retrieve stored `EvidenceObject` v1 for a scored case |

---

## Datasets

See [docs/data/MANIFEST.md](docs/data/MANIFEST.md) for SHA-256 checksums, row counts, and source URLs.

| Dataset | Role | Scale | Expected Path |
|---|---|---|---|
| **Elliptic** | Primary benchmark (tx-level) | 203,769 nodes, 234,355 edges, 49 steps | `Dataset/Elliptic/` |
| **Elliptic++** | Secondary benchmark (tx + actors) | 203,769 txs (182 feats), 822,942 addresses (local) | `Dataset/Elliptic++ Dataset/` |
| **BitcoinHeist** | Research-only negative result (Engine W) | 2,916,697 rows (2,631,095 addresses) | `Dataset/Bitcoin Heist Ransomware Address/BitcoinHeistData.csv` |

---

## Project Structure

```text
ChainGuard-TRACE/
├── LICENSE                           # Non-Commercial Personal & Educational Use License
├── PROTOCOL.md                       # Pre-registered research questions, hypotheses & splits
├── README.md                         # Project overview & quickstart
├── requirements.lock.txt             # Exact pinned dependencies (Python 3.12)
├── api/                              # Secured REST API (server.py, artifact_loader.py)
├── dashboard/                        # Investigator dashboard prototype (index.html)
├── configs/                          # Split definitions, dataset manifest, model & policy configs
├── deployment/                       # Container build (Dockerfile.trace; website rebuild pending)
├── docs/                             # CLAIMS.md, DECISIONS.md, planning/, model card, eval reports
├── experiments/                      # Archived JSON run manifests (phase2..phase7)
├── exported_models/                  # Legacy registry marker (see artifacts/release/)
├── research/engine_w/                # Retired Engine W benchmark (not served)
├── scripts/                          # Reproducible experiment runners (reproduce_all.py)
├── tests/                            # Automated tests (unit, leakage, integration, contract, regression)
└── src/
    ├── chainguard_trace/             # Core package (ingestion, features, forensics, models,
    │                                 # calibration, uncertainty, explain, fusion, evidence,
    │                                 # reporting, evaluation, schema, audit)
    ├── models/elliptic_gnn.py        # Leakage-safe Elliptic GNN pipeline (save/load)
    ├── data_loading.py               # Fail-loud dataset loaders
    ├── anomaly_detection.py          # Held legacy anomaly detectors (migrated to chainguard_trace)
    ├── graph_analysis.py             # Held legacy graph heuristics (migrated to chainguard_trace)
    └── risk_scoring.py               # Held legacy risk fusion (migrated to chainguard_trace)
```

---

## Governance, Claims & Reports

- **Claims Register:** [docs/CLAIMS.md](docs/CLAIMS.md)
- **Decisions Log:** [docs/DECISIONS.md](docs/DECISIONS.md)
- **Engine W Evaluation Report & Model Card:** [research/engine_w/EVAL_REPORT_engine_w.md](research/engine_w/EVAL_REPORT_engine_w.md) | [research/engine_w/MODEL_CARD_engine_w.md](research/engine_w/MODEL_CARD_engine_w.md)
- **Dataset Manifest:** [docs/data/MANIFEST.md](docs/data/MANIFEST.md)

---

## References

1. **BitcoinHeist:** Akcora, C. G., Gel, Y. R., & Kantarcioglu, M. (2020). *BitcoinHeist: Topological Data Analysis for Ransomware Prediction on the Bitcoin Blockchain.* IEEE TKDE ([arXiv:1906.07852](https://arxiv.org/abs/1906.07852)).
2. **Elliptic:** Weber, M., et al. (2019). *Anti-Money Laundering in Bitcoin: Experimenting with Graph Convolutional Networks for Financial Forensics.* KDD Workshop ([arXiv:1908.02591](https://arxiv.org/abs/1908.02591)).
3. **GraphSAGE:** Hamilton, W. L., Ying, R., & Leskovec, J. (2017). *Inductive Representation Learning on Large Graphs.* NeurIPS ([arXiv:1706.02216](https://arxiv.org/abs/1706.02216)).
4. **UTXO Clustering:** Meiklejohn, S., et al. (2013). *A Fistful of Bitcoins: Characterizing Payments Among Men with No Names.* ACM IMC ([DOI:10.1145/2504730.2504747](https://doi.org/10.1145/2504730.2504747)).
5. **Isolation Forest:** Liu, F. T., Ting, K. M., & Zhou, Z.-H. (2008). *Isolation Forest.* IEEE ICDM ([DOI:10.1109/ICDM.2008.17](https://doi.org/10.1109/ICDM.2008.17)).
6. **XGBoost:** Chen, T., & Guestrin, C. (2016). *XGBoost: A Scalable Tree Boosting System.* ACM KDD ([arXiv:1603.02754](https://arxiv.org/abs/1603.02754)).

---

## License

This project is licensed under the **Non-Commercial Personal & Educational Use License**.
Permission is granted strictly for **personal, educational, testing, research, and demonstration purposes only**. Commercial use, commercial distribution, paid services, or integration into commercial products is strictly prohibited without prior written consent from [@mr-radix](https://github.com/mr-radix).

See [LICENSE](LICENSE) for full details.
