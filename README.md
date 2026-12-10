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
| **Engine W (BitcoinHeist)** | **Research-Only (Retired from Serving)** | Leakage-free temporal eval (`2016–2017`) yielded PR-AUC `0.0318` vs `0.0256` base rate (>96% false alarms). See [docs/EVAL_REPORT_engine_w.md](docs/EVAL_REPORT_engine_w.md) and [docs/DECISIONS.md](docs/DECISIONS.md). |
| **Elliptic GNN (`src/models/elliptic_gnn.py`)** | **Research Baseline (Phase 0 Fixes Pending)** | Static 2-layer GraphSAGE evaluated on chronological split (`<=34` train, `35–39` val, `>=40` test). Open debts: full-graph scaler leakage, unused `val_mask`, missing `pipeline.save()`. |
| **Graph Heuristics (`src/graph_analysis.py`)** | **Unvalidated Heuristics** | Common-input clustering (Union-Find), BFS/DFS tracing, peel-chain (ratio threshold), fan-in/fan-out. Not yet benchmarked against ground-truth labels. |
| **Risk Fusion & Serving (`src/risk_scoring.py`, `src/model_serving.py`)** | **BTC-Only / Uncalibrated** | No fabricated scores; missing signals remain `None` and weights dynamically renormalize. `exported_models/model_registry.json` is marked `STALE` (500-row sample). |
| **Test Suite & CI** | **74 Passing Tests** | Verified via `.venv/bin/pytest tests/ -q` and [`.github/workflows/test.yml`](.github/workflows/test.yml). |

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

### 4. Legacy Serving API (Local Demo Only, BTC-Only)

```bash
python3 serve_models.py --serve --port 8080
```

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/health` | Service health check |
| `GET` | `/models` | List loaded tabular and GNN models |
| `POST` | `/predict/ransomware` | Score caller-supplied BTC tabular features (legacy unvalidated) |
| `POST` | `/predict/risk` | Composite risk fusion over explicitly supplied/computed signals |

---

## Datasets

See [docs/data/MANIFEST.md](docs/data/MANIFEST.md) for SHA-256 checksums, row counts, and source URLs.

| Dataset | Role | Scale | Expected Path |
|---|---|---|---|
| **Elliptic** | Primary benchmark (tx-level) | 203,769 nodes, 234,355 edges, 49 steps | `Dataset/Elliptic/` |
| **Elliptic++** | Secondary benchmark (tx + actors) | *Not yet downloaded* | `Dataset/EllipticPlusPlus/` |
| **BitcoinHeist** | Research-only negative result (Engine W) | 2,916,697 rows (2,631,095 addresses) | `Dataset/Bitcoin Heist Ransomware Address/BitcoinHeistData.csv` |

---

## Project Structure

```text
ChainGuard-TRACE/
├── LICENSE                           # Non-Commercial Personal & Educational Use License
├── README.md                         # Project overview & quickstart
├── notes.md                          # Technical notes & module reference
├── requirements.txt                  # Loose dependency ranges
├── requirements.lock.txt             # Exact pinned dependencies (Python 3.12)
├── pytest.ini                        # Pytest configuration
├── docker-compose.yml                # Multi-container orchestration
├── render.yaml                       # Render Blueprint specification
├── train.py                          # Legacy CLI trainer
├── serve_models.py                   # Legacy model export & HTTP REST server
├── .github/workflows/test.yml        # CI pytest workflow
├── deployment/
│   ├── Dockerfile.model              # Model server Dockerfile (repo root context)
│   ├── .dockerignore                 # Docker build exclusions
│   └── website/                      # Static dashboard UI
├── docs/
│   ├── CLAIMS.md                     # Claims register & verification status
│   ├── DECISIONS.md                  # Owner scope & governance decisions (D-1, D-2, D-10)
│   ├── EVAL_PROTOCOL_engine_w.md     # Frozen Engine W evaluation protocol
│   ├── EVAL_REPORT_engine_w.md       # Engine W held-out evaluation report
│   ├── MODEL_CARD_engine_w.md        # Engine W model card
│   ├── MULTI_CHAIN_ARCHITECTURE.md   # Design doc (BTC-only validated)
│   ├── RENDER_DEPLOYMENT.md          # Render deployment guide
│   ├── UPDATE.md                     # Product transformation specification
│   ├── data/MANIFEST.md              # Dataset manifest & SHA-256 checksums
│   └── assets/                       # Diagrams & launch video assets
├── exported_models/                  # Legacy 500-row exports (marked STALE)
├── notebooks/
│   └── crypto_intel_pipeline.ipynb   # End-to-end demonstration notebook
├── scripts/                          # Analysis, profiling & verification scripts
├── tests/                            # Pytest suite (74 tests)
└── src/
    ├── data_loading.py               # Dataset loaders (fail-loud when missing)
    ├── features.py                   # Tabular & address behavioral features
    ├── graph_analysis.py             # Union-Find clustering, BFS/DFS, peel/fan heuristics
    ├── anomaly_detection.py          # Isolation Forest, LOF, rolling z-score drift
    ├── risk_scoring.py               # Composite risk fusion (dynamic weight renormalization)
    ├── multichain_pipeline.py        # UTXO & Account schema normalization only
    ├── model_serving.py              # Registry loader & HTTP REST API
    ├── phases/phase_03_eda.py        # Exploratory Data Analysis helpers
    ├── training/                     # Reproducible leakage-free evaluation pipeline
    │   ├── data.py                   # Temporal, GroupKFold & Leave-Family-Out splits
    │   ├── models.py                 # Baselines & model factories
    │   ├── evaluate.py               # Metrics, val thresholds & cluster bootstrap
    │   └── pipeline.py               # Checkpointed evaluation runner
    └── models/
        ├── ransomware_model.py       # Dual-head XGBoost & spectrum suite
        └── elliptic_gnn.py           # GraphSAGE, DeepResGraphSAGE, GCN, MLP & TorchScript
```

---

## Governance, Claims & Reports

- **Claims Register:** [docs/CLAIMS.md](docs/CLAIMS.md)
- **Decisions Log:** [docs/DECISIONS.md](docs/DECISIONS.md)
- **Engine W Evaluation Report & Model Card:** [docs/EVAL_REPORT_engine_w.md](docs/EVAL_REPORT_engine_w.md) | [docs/MODEL_CARD_engine_w.md](docs/MODEL_CARD_engine_w.md)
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
