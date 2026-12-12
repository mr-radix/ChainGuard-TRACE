# Git History Cleanup Procedure (Finding F-02)

> **Why Required:** `git rev-list --objects --all` found historical model binary blobs (`exported_models/*.joblib`, `exported_models/elliptic_graphsage.pt`, `deployment/model/exported_models/*`, 5 blobs > 1 MB) in pre-cleanup commits. While `HEAD` is clean, pushing the full history to a public GitHub repository would expose model weights trained on Elliptic.
> **Rule:** Never rewrite history on the working repository directly. Run this on a **fresh clone** only.

## Option A: Fresh-Clone `git filter-repo` (Preserves Clean Commit History)
```bash
# 1. Create a fresh mirror/clone in a temporary directory
git clone --no-local /home/mrradix/Projects/ChainGuard ~/chainguard_public_clean
cd ~/chainguard_public_clean

# 2. Strip historical model binaries and any Dataset/ blobs from all history
git filter-repo --invert-paths \
  --path exported_models/ \
  --path deployment/model/ \
  --path Dataset/ \
  --path-glob '*.joblib' \
  --path-glob '*.pt' \
  --path-glob '*.pkl'

# 3. Verify zero restricted blobs remain in history
git rev-list --objects --all | grep -E '\.(joblib|pt|pth|pkl|npz|parquet)$|Dataset/' || echo "CLEAN"

# 4. Push ONLY from the cleaned clone to the public remote
git remote add public https://github.com/mr-radix/ChainGuard-TRACE.git
git push public release/readiness:main
```

## Option B: Single-Commit Public Snapshot (Orphan Branch)
```bash
git clone --branch release/readiness --depth 1 file:///home/mrradix/Projects/ChainGuard ~/chainguard_public_orphan
cd ~/chainguard_public_orphan
git checkout --orphan public-main
git commit -m "chore: initial public release of ChainGuard-TRACE (v0.1.1-trace)"
```
