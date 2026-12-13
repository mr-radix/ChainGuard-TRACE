# Dependency Security & Vulnerability Audit (`requirements.lock.txt`)

**Scan Date:** 2026-12-10  
**Command:** `uvx pip-audit -r requirements.lock.txt --strict`  
**Status:** `COMPLETED — 25 known vulnerabilities in 2 packages (torch==2.5.1, pytest==8.3.3); 8 other pinned packages clean`

## 1. Pinned Environment (`requirements.lock.txt`)

| Package | Pinned Version | Known Vulnerabilities (`pip-audit`) |
|---|---|---|
| `pandas` | `2.2.3` | 0 |
| `numpy` | `2.1.3` | 0 |
| `scikit-learn` | `1.5.2` | 0 |
| `joblib` | `1.4.2` | 0 |
| `xgboost` | `2.1.3` | 0 |
| `networkx` | `3.4.2` | 0 |
| `matplotlib` | `3.9.2` | 0 |
| `seaborn` | `0.13.2` | 0 |
| `torch` | `2.5.1` | 23 advisories (see below) |
| `pytest` | `8.3.3` | 2 advisories (`PYSEC-2026-1845`) |

## 2. Vulnerability Findings (`pip-audit`)

| Package | Version | Advisory ID | Fix Versions |
|---|---|---|---|
| `torch` | `2.5.1` | `PYSEC-2025-41` (x2) | `2.6.0` |
| `torch` | `2.5.1` | `PYSEC-2025-198` | `2.7.0` |
| `torch` | `2.5.1` | `PYSEC-2025-191` | `2.7.1rc1` / none listed |
| `torch` | `2.5.1` | `PYSEC-2025-205`, `207`, `208`, `209` | `2.7.1` |
| `torch` | `2.5.1` | `PYSEC-2026-1970` (x2) | `2.8.0` |
| `torch` | `2.5.1` | `PYSEC-2025-203`, `204`, `206` | `2.9.0` |
| `torch` | `2.5.1` | `PYSEC-2025-193` | `2.9.1` |
| `torch` | `2.5.1` | `PYSEC-2025-195`, `PYSEC-2026-1856`, `PYSEC-2026-2286` | `2.10.0` |
| `torch` | `2.5.1` | `PYSEC-2025-194` | `2.13.0` |
| `torch` | `2.5.1` | `PYSEC-2025-189`, `190`, `192`, `PYSEC-2026-139` | *None listed* |
| `pytest` | `8.3.3` | `PYSEC-2026-1845` (x2) | `9.0.3` |

## 3. Risk Assessment & Remediation Plan
- **Serving Impact:** `api/server.py` serves the `XGBoost + PlattCalibrator` champion (`xgboost==2.1.3`, 0 known CVEs) and does not execute `torch` inference at runtime; `api/artifact_loader.py` enforces `weights_only=True` + SHA-256 allowlist if PyTorch weights are ever loaded. `pytest` is a dev/test dependency only.
- **Next Action:** Upgrade `torch` and `pytest` in `.venv` and `requirements.lock.txt` during the next environment refresh, followed by re-running `uvx pip-audit -r requirements.lock.txt --strict` and `pytest tests/ -q`.
