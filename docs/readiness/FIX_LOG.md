# ChainGuard-TRACE Readiness Fix Log

| Finding ID | Category | Root Cause | Regression Test / Verification | Commit | Re-Check Result |
|---|---|---|---|---|---|
| `F-01` | AUTO-FIXABLE | `test_live_scoring_with_release_artifact` asserted `len(models) == 1` after GraphSAGE (`D-31`) was added to `/v1/models` | Updated assertion in `tests/contract/test_api_security.py` to check both `elliptic_xgb_platt_champion` and `elliptic_graphsage_2layer_both` | Pending | Pending |
| `F-02` | HISTORY-BLOCKER | Pre-cleanup git history contains `exported_models/*.joblib` & `elliptic_graphsage.pt` blobs | Documented fresh-clone cleanup in `docs/readiness/HISTORY_CLEANUP.md` (main repo history untouched per Rule 1) | N/A | **NOT READY** (`T1`) |
| `F-03` | AUTO-FIXABLE | `docs/DPDP_COMPLIANCE_MAP.md` missing on disk | Created `docs/DPDP_COMPLIANCE_MAP.md` verified against `db.py` & `routes_public.py` | Pending | Pending |
| `F-04` | AUTO-FIXABLE | `NOTICE` and `DATA_LICENSES.md` missing | Created `NOTICE` and `DATA_LICENSES.md` with dataset attributions | Pending | Pending |
| `F-05` | AUTO-FIXABLE | `tests/unit/test_reporting.py` lacked wrong-unit, changed-`txId`, Cyrillic-homoglyph, mismatched-case-ID + >=10 new adversarial probes | Added failing test probes in `tests/unit/test_reporting.py`, hardened `verify_report` if needed | Pending | Pending |
| `F-06` | AUTO-FIXABLE | `B4_evidence_50.txt` only sampled 2 of 4 decision statuses | Expanded B4 probe to verify all 4 decision statuses (`flag_for_review`, `low_risk_no_flag`, `insufficient_evidence`, `unreliable_period`) | Pending | Pending |
| `F-07` | HUMAN-ONLY | Legal review of `PRIVACY_DRAFT.md`, `TERMS_DRAFT.md`, DPDP Gazette date, provider country, takedown contact | Listed in `docs/readiness/RELEASE_CHECKLIST.md` | N/A | **HUMAN-ONLY** |
| `F-08` | AUTO-FIXABLE | `README.md` still cited `0.6728` and lacked `D-26` leakage caveat | Synced `README.md` with `docs/CLAIMS.md` (`v0.1.1-trace`) and `D-26` | Pending | Pending |
| `F-09` | HUMAN-ONLY | Northline external assets/fonts (`Exo 2` WOFF2, CloudFront textures, `sky-creatures-models`), live mobile & Lighthouse verification | Replaced with procedural GLSL/geometry in `web/src/northline/`; documented in `docs/DESIGN_ASSETS.md`, `docs/design/PERFORMANCE_REPORT.md` | `feature/northline-design` | **HUMAN-ONLY / UNVERIFIED** |
