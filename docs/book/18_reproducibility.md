# Chapter 18: Reproducibility Guide

## 18.1 Clean-Clone Verification Commands
```bash
# 1. Verify dataset SHA-256 checksums (requires local Dataset/)
.venv/bin/python scripts/run_e0_data_audit.py

# 2. Run full test suite (runs cleanly with or without Dataset/)
.venv/bin/pytest tests/ -q

# 3. Verify lint, type checks, and web build
.venv/bin/ruff check api scripts/generate_docs_portal.py scripts/generate_paper.py tests/contract/test_docs_paper_playground.py
.venv/bin/mypy api src/chainguard_trace --ignore-missing-imports
cd web && npm run build
```

## 18.2 Missing-Attribute Robustness (`E15`) & Latency
- Clean test AP **`0.6710`** degrades to `0.6042` (`10%` missing), `0.3961` (`30%` missing), and **`0.2237`** (`50%` missing, triggering `missing_features_abstain`).
- Batch inference latency: `0.014` ms/tx on CPU.

*Evidence: `A4_clean_clone.txt`, `experiments/phase7_robustness/manifest.json`, commit `c0c80de`*
