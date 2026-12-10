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
| **ChainGuard-TRACE Core (`src/chainguard_trace/`)** | **Phase 0–5 Complete (H1/H3 Negative)** | Leakage-safe chronological splits (`1..34` train, `35..39` val, `40..49` test). XGBoost AP `0.6728` beats static GNNs (`0.4235`, **H1 Negative**). Pre-shift (`40..42`) AP `0.8870` collapses to `0.0387` post-shift (`43..49`); drift did not fire early (**H3 Negative**). |
| **Hybrid & Reliability (`H2`, `H4`, `E10`)** | **Remediation Pending (Stage 4)** | `H2` (not yet on rolling windows) and `H4` (missing CIs) downgraded in [docs/CLAIMS.md](docs/CLAIMS.md). `E14` grounded reporting was a template simulation (`H6` Unverified pending LLM rerun). |
| **Graph Heuristics (`src/chainguard_trace/forensics/`)** | **Unvalidated Heuristics** | CoinJoin downgrade, bounded taint (`haircut`/`poison`/`fifo`), monotonic peel chain. Standalone degree rules scored `0.0000` prec/rec in E11. |
| **API & Serving (`api/server.py`)** | **Under Construction (Stub `/v1/score`)** | Bearer RBAC, restricted CORS, BTC-only (`422` otherwise). `POST /v1/score` currently returns `insufficient_evidence` until Stage 3 artifact wiring completes. `exported_models/model_registry.json` is empty by design. |
| **Test Suite & CI** | **108 Passing Tests** | Verified via `.venv/bin/pytest -q`, `ruff`, and `mypy` in [`.github/workflows/test.yml`](.github/workflows/test.yml). |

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
├── deployment/                       # Dockerfiles & legacy static site
├── docs/                             # CLAIMS.md, DECISIONS.md, model card, eval reports
├── experiments/                      # Archived JSON run manifests (phase2..phase7)
├── exported_models/                  # Validated serving registry (empty pending Stage 3)
├── research/engine_w/                # Retired Engine W benchmark (not served)
├── scripts/                          # Reproducible experiment runners (reproduce_all.py)
├── tests/                            # 108 tests (unit, leakage, integration, contract)
└── src/
    ├── chainguard_trace/             # Core package (ingestion, features, forensics, models,
    │                                 # calibration, uncertainty, explain, fusion, evidence,
    │                                 # reporting, evaluation, schema, audit)
    ├── models/elliptic_gnn.py        # Leakage-safe Elliptic GNN pipeline (save/load)
    ├── data_loading.py               # Fail-loud dataset loaders
    ├── risk_scoring.py               # Provenance-enforced composite risk fusion
    └── model_serving.py              # Legacy serving (to be quarantined in Stage 5)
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
