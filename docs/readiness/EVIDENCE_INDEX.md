# ChainGuard-TRACE Readiness Evidence Index

**Branch:** `release/readiness` | **Base Tag:** `pre-readiness` (`07ab01a`)

| Check ID | Area | Command / Procedure | Evidence File | Result | Severity | Finding |
|---|---|---|---|---|---|---|
| **A1** | Git & Env Snapshot | `git status`, `git log`, `git ls-files` | `evidence/A1_snapshot.txt` | **PASS** | — | — |
| **A2** | Lock & Dataset SHA-256 | Python `importlib.metadata` + SHA-256 vs `dataset_manifest.json` | `evidence/A2_dataset_sha256.txt` | **PASS** | — | — |
| **A3** | Baseline Suite | `ruff`, `mypy`, `vite build`, `pytest tests/ -q` | `evidence/A3_baselines.txt` | **FAIL** | S2 | `F-01` |
| **A4** | Clean Clone (No `Dataset/`) | `git clone` in `~/readiness_workdir/repo` + `pytest` | `evidence/A4_clean_clone.txt` | **PASS** | — | — |
| **B1.1** | Integrity & Leakage | `pytest tests/leakage tests/contract/test_evidence_schema.py tests/regression -q` | `evidence/B1_integrity.txt` | **PASS** | — | — |
| **B2.1** | Clean-HEAD Manifests | Inspect `experiments/phase*/manifest.json` & `champion_metadata.json` | `evidence/B2_manifests.txt` | **PASS** | — | — |
| **B3.1** | Banned Terms & Caveats | Regex scan of `README.md`, `PROTOCOL.md`, `CLAIMS.md`, `MODEL_CARD`, `web/src` | `evidence/B3_claims_banned.txt` | **PARTIAL** | S2 | `F-08` |
| **B4.1** | Evidence Contract (>=50) | `TraceArtifactRuntime.score_subject` on 50 cases + 20 source pointers | `evidence/B4_evidence_50.txt` | **PARTIAL** | S3 | `F-06` |
| **B5.1** | Explainability & Heuristics | `pytest tests/unit/test_phase5_modules.py tests/unit/test_heuristics_runner.py -q` | `evidence/B5_explain_heuristics.txt` | **PASS** | — | — |
| **B6.1** | Reporting Verifier | `pytest tests/unit/test_reporting.py -q` (check expanded adversarial probes) | `evidence/B6_reporting_verifier.txt` | **PARTIAL** | S2 | `F-05` |
| **B7.1** | API & Web Integration | `pytest tests/integration/test_phase2_backend_endpoints.py test_accounts_and_public_routes.py test_graphsage_parity.py -q` | `evidence/B7_B8_api_web_integration.txt` | **PASS** | — | — |
| **B8.1** | Web Build & Copy/Claims | `tsc --noEmit && vite build` + `test_web_copy_and_claims.py` | `evidence/A3_baselines.txt` | **PASS** | — | — |
| **B8.2** | Lighthouse Offline | `command -v lighthouse` | `evidence/B13_engineering.txt` | **UNVERIFIED** | — | Offline |
| **B9.1** | Git History Secrets Scan | `git log --all -S` for AWS/GitHub/OpenAI/PEM patterns | `evidence/B9_B11_history_scan.txt` | **PASS** | — | — |
| **B10.1** | DPDP Compliance Map | Check `docs/DPDP_COMPLIANCE_MAP.md`, `PRIVACY_DRAFT.md`, `TERMS_DRAFT.md` | `evidence/B10_B11_B12_docs_check.txt` | **FAIL** | S2 | `F-03`, `F-07` |
| **B11.1** | Git History Binary/Data Scan | `git rev-list --objects --all` + `cat-file` | `evidence/B9_B11_history_scan.txt` | **FAIL** | S1 | `F-02` |
| **B11.2** | Licence / NOTICE / Attribution | Check `LICENSE`, `NOTICE`, `DATA_LICENSES.md` | `evidence/B10_B11_B12_docs_check.txt` | **FAIL** | S2 | `F-04` |
| **B12.1** | Docs & Deployment | Check `README.md`, `DEPLOY.md`, `SECURITY.md`, `Dockerfile.web`, `compose` | `evidence/B10_B11_B12_docs_check.txt` | **PARTIAL** | S2 | `F-08` |
| **B13.1** | Engineering & Test Layers | Collect counts across `unit`/`leakage`/`contract`/`integration`/`regression` | `evidence/B13_engineering.txt` | **PASS** | — | — |
| **B8.3** | Docs Portal & SafeMarkdown | `scripts/generate_docs_portal.py`, `test_docs_index_integrity`, `test_safe_markdown_no_dangerous_html` | `docs/readiness/docs_paper_playground_report.md` | **PASS** | — | — |
| **B8.4** | Playground & SPA Routes | `tsc --noEmit && vite build` + `test_server_serves_spa_routes_and_downloads` | `docs/readiness/docs_paper_playground_report.md` | **PASS** | — | — |
| **B12.2** | Research Paper & Manifest Sync | `scripts/generate_paper.py`, `test_paper_sources_exist_and_sync_with_manifests`, `test_paper_and_book_have_no_banned_terms` | `docs/readiness/docs_paper_playground_report.md` | **PASS** | — | — |
| **B13.1** | Northline Web Build & Budgets | `cd web && npm run build && .venv/bin/python scripts/check_web_budgets.py` | `docs/design/PERFORMANCE_REPORT.md` | **PASS** | — | — |
| **B13.2** | Northline Unit & Contract Tests | `node --test web/tests/northline.test.ts && .venv/bin/pytest tests/contract/test_northline_design.py tests/contract/test_web_copy_and_claims.py` | `docs/design/CONTENT_MAP.md`, `docs/DESIGN_ASSETS.md` | **PASS** | — | — |
| **B13.3** | Northline Live Browser / Mobile / Font | Headless Lighthouse, GPU p95 FPS, physical mobile, SIL OFL Exo 2 WOFF2 | `docs/design/PERFORMANCE_REPORT.md`, `docs/design/ACCESSIBILITY_REPORT.md` | **UNVERIFIED / HUMAN-ONLY** | — | — |
| **B14.1** | AUD-02 Strict Input Validation | `pytest tests/contract/test_aud02_strict_validation.py` | `docs/readiness/fix_report.md` | **PASS** | — | — |
| **B14.2** | AUD-04 Clean-Clone Synthetic API | `pytest tests/contract/test_clean_clone_synthetic_api.py` | `docs/readiness/fix_report.md` | **PASS** | — | — |
| **B14.3** | Launch Guards & Preflight | `pytest tests/contract/test_launch_guards.py`, `scripts/launch_preflight.py` | `docs/readiness/fix_report.md` | **PASS** | — | — |
| **B14.4** | AUD-08 Ruff & Mypy CI Scope | `ruff check` + `mypy api/ src/chainguard_trace/` | `docs/readiness/fix_report.md` | **PASS** | — | — |
| **B14.5** | Human-Run Evidence Verifier | `pytest tests/contract/test_human_evidence_verifier.py` | `docs/readiness/HUMAN_RUN.md` | **PASS** | — | — |
