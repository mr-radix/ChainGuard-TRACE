# Launch Blockers Fix Report (`fix_report.md`)

| Finding ID | Root Cause | Regression Test | Commit | Re-Check Result |
|---|---|---|---|---|
| `AUD-01` | Pre-cleanup git history contained `.joblib`, `.pt`, `.ipynb`, `.mp4`, `.mp3` blobs | `git rev-list --objects --all` scan on `~/launch_clean/` | N/A (cleaned in `~/launch_clean/`) | **PASS** (empty in `~/launch_clean/`; original repo kept private) |
| `AUD-02` | Only `/v1/score` checked unknown keys; `/v1/public/score/rows` & other POST routes accepted arbitrary/score-like keys | `tests/contract/test_aud02_strict_validation.py` | `1c50b05` | **PASS** (all POST routes + nested keys + dup JSON keys return `422`/`400`) |
| `AUD-03` | `feature/northline-design` had uncommitted Northline web & docs changes | `tests/contract/test_northline_design.py`, `scripts/check_web_budgets.py` | `a4d47ac`, `2b5e5c5` | **PASS** (explicitly staged & committed; zero secrets/paths) |
| `AUD-04` | Clean clone without `Dataset/` or `artifacts/` failed 4 tests | `tests/contract/test_clean_clone_synthetic_api.py` + reasoned `skipif` | `5391fa8` | **PASS** (`0` failures on clean clone; synthetic API fixture always runs) |
| `AUD-05` | Playwright E2E, Lighthouse, GPU FPS, contrast capture absent offline | `tests/contract/test_human_evidence_verifier.py`, `docs/readiness/HUMAN_RUN.md` | `3fb6ecf` | **UNVERIFIED** (scripts & verifier ready for human run) |
| `AUD-06` | Container dry-run, backup/restore, rollback drills not run offline | `docs/readiness/HUMAN_RUN.md`, `scripts/verify_human_evidence.py` | `3fb6ecf` | **UNVERIFIED** (scripts & verifier ready for human run) |
| `AUD-07` | Placeholder `.example` takedown email; `DRAFT` legal docs | `tests/contract/test_launch_guards.py`, `scripts/launch_preflight.py` | `e7d00fa` | **HUMAN-ONLY** (blocked in production by Launch Guards until real values set) |
| `AUD-08` | `mypy` 56 errors (missing stubs + `pipeline.py`); `ruff` `EXE001`/`I001` | `.venv/bin/mypy`, `.venv/bin/ruff check` | `5edacb1` | **PASS** (`mypy` 0 errors in 52/53 files; `ruff` clean on CI scope) |
