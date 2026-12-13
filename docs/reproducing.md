# Reproducing Results

This guide explains how to reproduce the tests, manifests, and tables from a clean checkout.

## Clean-Clone Behavior (Without `Dataset/`)

A fresh clone without raw datasets skips data-dependent tests with explicit reasons and runs synthetic fixture equivalents so API, schema, leakage, and provenance guards remain verified:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.lock.txt
pytest tests/ -q
```

To prepare local synthetic/smoke artifacts without external data:

```bash
python3 scripts/bootstrap_clean_clone.py
```

## Full Reproduction (With Official `Dataset/`)

Once the official datasets are placed in `Dataset/` and verified against `configs/data/dataset_manifest.json`:

```bash
python3 scripts/reproduce_all.py
```

This runs the experiment pipeline scripts (`run_e0_data_audit.py` through `run_phase7_e15_robustness.py`), writing clean-HEAD JSON manifests under `experiments/phase*/manifest.json`.

## Regenerating Derived Assets & Checking Claims Sync

```bash
python3 scripts/generate_web_claims.py
python3 scripts/generate_docs_portal.py
python3 scripts/generate_book.py
python3 scripts/generate_paper.py
pytest tests/contract/test_web_copy_and_claims.py tests/contract/test_docs_truth.py -q
```

## Expected Runtimes and Numerical Tolerance

- **Contract & Unit Tests (no data):** ~10–40 seconds on a modern x86_64 CPU.
- **Full Pipeline (`reproduce_all.py`):** ~15–45 minutes on CPU depending on seed count (`5` seeds `[42..46]`).
- **Numerical Tolerance:** Deterministic tabular runs (`XGBoost`, `LogisticRegression`) match manifest values within `1e-4`; multi-seed neural runs (`GraphSAGE`, `Hybrid`) match within `1` standard deviation across seeds `[42..46]`.
- **History Rewrite Note:** If you publish from a cleaned clone with rewritten git history, commit hashes in older manifests map to the archive via `COMMIT_MAP.md` while dataset SHA-256 hashes remain identical.
