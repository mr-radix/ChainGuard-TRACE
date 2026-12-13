# Commit Map (Archive Repo -> Public Cleaned Clone)

> **Archive Policy:** The original private repository (`/home/mrradix/Projects/ChainGuard`) retains all historical commits cited in `experiments/phase*/manifest.json` and remains **private**.
> The public repository (`~/launch_clean/`) uses an orphan-branch squash (`git-filter-repo` was unavailable in the offline environment) so that zero historical `.joblib`, `.pt`, `.ipynb`, `.mp4`, or `.mp3` blobs exist in public git history.

| Archive Branch / Commit | Role | Cleaned Clone Target | Notes |
|---|---|---|---|
| `fix/launch-blockers` @ `3fb6ecf` (plus cleanup docs) | Pre-cleanup release candidate | `main` (squashed orphan root) + tag `v0.1.1-trace` | Identical working tree except restricted blobs already removed at `HEAD`; dataset SHA-256 hashes in `experiments/phase*/manifest.json` remain unchanged. |
| `7493c99`, `849b901` | HOML P1–P6 preprocessing & drift manifests | Archived in private repo | Referenced by `docs/CLAIMS.md` (`v0.1.1-trace`). |
| `4b09f87` (`release/readiness`) | Readiness Phases A–F | Archived in private repo | Book & readiness baseline. |
| `a1804bf` (`feature/docs-paper-playground`) | Docs, Paper & Playground | Archived in private repo | Base for `feature/northline-design`. |
