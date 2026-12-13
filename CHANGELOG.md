# Changelog

All notable user-visible changes to ChainGuard-TRACE are recorded here.

## [0.1.1-trace] - 2026-12-13

### Added
- Strict allowlist schema validation across all JSON and CSV API routes (`api/validation.py`).
- Production launch guards (`scripts/launch_preflight.py`) and human-evidence verification scripts.
- Northline WebGL2 landing experience with Simple view fallback, quality tiers, and self-hosted docs/paper/playground pages.
- Consolidated documentation tree (`docs/index.md`, `docs/architecture.md`, `docs/data.md`, `docs/evaluation.md`, `docs/reproducing.md`, `docs/results.md`, `docs/limitations.md`, `docs/ethics.md`, `docs/privacy.md`, `docs/deployment.md`, `docs/api.md`).

### Changed
- Updated clean-clone tests to skip dataset-dependent assertions cleanly with synthetic fixture equivalents.
- Updated `docs/book/` and docs portal links to remove duplicate chapter files.

### Fixed
- Corrected import ordering and typing issues across `api/`, `src/chainguard_trace/`, and `tests/`.

### Removed
- Archived build-process planning notes, scratch readiness dumps, and stale build reports outside the repository.
- Removed unused scripts (`src/phases/phase_03_eda.py`, `scripts/seed_demo.py`) and superseded duplicate book chapters.

## [0.1.0-trace] - 2026-12-10

### Added
- Initial ChainGuard-TRACE release with chronological Elliptic evaluation, Platt calibration, abstention policy, structural heuristics, and `EvidenceObject` v1 API.
