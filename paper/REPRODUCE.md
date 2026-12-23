# Reproducing ChainGuard-TRACE v2 (`paper/REPRODUCE.md`)

This document lists the datasets, pinned dependencies, configurations, experiment scripts, and verification steps required to reproduce the v2 manuscript (`paper/main.tex` and `paper/main.md`).

## 1. Environment and Dependencies

Python `3.12.16` with pinned packages in `requirements.lock.txt`:

- `pandas==2.2.3`
- `numpy==2.1.3`
- `scikit-learn==1.5.2`
- `joblib==1.4.2`
- `xgboost==2.1.3`
- `torch==2.5.1`
- `networkx==3.4.2`
- `matplotlib==3.9.2`
- `seaborn==0.13.2`
- `pytest==8.3.3`

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.lock.txt
```

For the interactive web companion (`web/`), Node.js with `npm`:

```bash
cd web
npm ci
npm run typecheck && npm run build
```

## 2. Dataset Acquisition and Verification

Raw datasets are not redistributed in this repository (`DATA_LICENSES.md`). Place downloaded CSVs in `Dataset/`:

1. **Elliptic (CC BY-NC-ND 4.0, public):** `Dataset/Elliptic/`
   - `elliptic_txs_classes.csv` (SHA-256: `93e2e7b2405c735ba752bf6ba06b947561deddd1f5a8fc91e46f6a4c0e439493`)
   - `elliptic_txs_edgelist.csv` (SHA-256: `a35053ba68a98e4382cae2ba65b9d9e36b23b6439e02dff084971b1b72a5156e`)
   - `elliptic_txs_features.csv` (SHA-256: `fd7f83573443c9e302e371d3f110e3b6224160f5d1ed8a287757936127800ff0`)
2. **BitcoinHeist (CC BY 4.0, public):** `Dataset/Bitcoin Heist Ransomware Address/BitcoinHeistData.csv`
   - Source: UCI Machine Learning Repository (`dataset/526`, SHA-256: `8ecc3744e444f35534a1bcabedc7a3b405fb5bbf41a752e51ee9a57987b8c438`)
3. **Elliptic++ (Restricted local research only):** `Dataset/Elliptic++ Dataset/`
   - Withheld from public serving because no upstream open-source licence was identified.

## 3. Versioned Configurations and Core Modules

- **Splits:** `configs/splits/elliptic_splits.json` (fixed `1..34 / 35..39 / 40..49`, pre/post shift `40..42 / 43..49`, rolling windows `w1..w4`) and `configs/splits/elliptic_pp_splits.json` (address-disjoint actor split).
- **Reliability Policy:** `configs/reliability/policy.json` (`calibration_method="platt"`, `low_risk_threshold=0.25`, `high_risk_threshold=0.65`, `max_missing_fraction=0.20`, `alert_multiplier=1.25`).
- **Implementation:**
  - Ingestion & leakage-safe scaling: `src/chainguard_trace/ingestion/elliptic.py`, `src/chainguard_trace/ingestion/elliptic_pp.py`
  - Tabular, graph, and temporal hybrid models: `src/chainguard_trace/models/tabular/baselines.py`, `src/chainguard_trace/models/graph/gnn.py`, `src/chainguard_trace/models/temporal/hybrid.py`
  - Calibration, drift detection, and abstention: `src/chainguard_trace/calibration/calibrators.py`, `src/chainguard_trace/uncertainty/abstention.py`
  - BitcoinHeist temporal holdout: `src/training/data.py`, `src/training/pipeline.py`
  - Claim verification: `src/chainguard_trace/reporting/pipeline.py`

## 4. Running Experiments and Regenerating Manifests

Phase 2 through Phase 7 manifests live under `experiments/phase2_baselines/manifest.json` through `experiments/phase7_robustness/manifest.json`. To reproduce the Phase 8 v2 diagnostics (early-warning drift indicators, temporal calibration intercept/slope and 10-bin reliability curves, shift-disaggregated abstention, and 93-local vs. 165-full feature comparison):

```bash
.venv/bin/python3 experiments/phase8_v2_experiments/run_phase8.py
```

Output is written to `experiments/phase8_v2_experiments/manifest.json`.

## 5. Verification and Paper Compilation

Run the non-contract Python unit and integration tests (note that `tests/contract/` requires legacy generator scripts removed in an earlier repository cleanup):

```bash
.venv/bin/pytest tests/ --ignore=tests/contract -q
```

Build the LaTeX manuscript (`paper/main.tex`, requires `pdflatex` and `bibtex`):

```bash
cd paper
pdflatex -interaction=nonstopmode main.tex
bibtex main
pdflatex -interaction=nonstopmode main.tex
pdflatex -interaction=nonstopmode main.tex
```
