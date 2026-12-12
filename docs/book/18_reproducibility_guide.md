# Chapter 18: Reproducibility Guide

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.lock.txt
python scripts/reproduce_all.py
python scripts/export_release_artifact.py
python scripts/export_graphsage_artifact.py
```
Batch XGBoost latency: `0.00047 ms/tx`; 50% missing attributes degrades AP `0.6710 -> 0.2237`.

*Evidence: `A2_dataset_sha256.txt`, `A4_clean_clone.txt`, `experiments/phase7_robustness/manifest.json`, commit `7bcb945`*
