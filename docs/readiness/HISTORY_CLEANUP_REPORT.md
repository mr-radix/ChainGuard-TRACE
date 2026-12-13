# History Cleanup Report (`HISTORY_CLEANUP_REPORT.md`)

> **Original Repository Policy:** `/home/mrradix/Projects/ChainGuard` retains its full historical commit graph as the **private archive** (supporting `docs/CLAIMS.md` and `experiments/phase*/manifest.json` commit references). Never push directly from the original repository.

## 1. Cleanup Method
- `git-filter-repo` was not installed in the offline environment (`which git-filter-repo` returned not found).
- Fallback used on a **fresh clone** at `~/launch_clean/`:
  1. `git clone --branch fix/launch-blockers --single-branch file:///home/mrradix/Projects/ChainGuard ~/launch_clean`
  2. `git checkout --orphan clean-main` + root commit `"chore(release): ChainGuard-TRACE v0.1.1-trace clean public snapshot"`
  3. Deleted source branch & old tags; renamed `clean-main` -> `main`; created annotated tag `v0.1.1-trace`
  4. `git remote remove origin && git reflog expire --expire=now --all && git gc --prune=now --aggressive`

## 2. Verification on `~/launch_clean/`
- **Restricted Extensions Scan (`csv|parquet|joblib|pkl|pt|pth|onnx|h5|npz|npy|ipynb|mp4|mp3`):** `EMPTY (PASS)`
- **Large Blobs (> 500 KB) Scan:** `EMPTY (PASS)`
- **Secrets Scan:** `CLEAN (PASS)`
- **Clean-Clone Test Suite (`pytest -q` without `Dataset/` or `artifacts/`):** `104 passed, 10 skipped, 0 failed` (`PASS`)
- **Northline Unit & Scroll-Perf Tests (`node --test web/tests/northline.test.ts`):** `5/5 passed` (`PASS`)

## 3. Residual Risks & Notes
- Manifest commit hashes in `experiments/phase*/manifest.json` reference historical commits in the private archive; see `docs/readiness/COMMIT_MAP.md`.
- Human-run evidence (`AUD-05`, `AUD-06`) and `HUMAN-ONLY` legal/author gates remain open until executed on a networked host.
