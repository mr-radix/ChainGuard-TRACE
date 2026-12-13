#!/usr/bin/env python3
"""Bootstrap generated docs/paper/web downloads in a clean clone (no Dataset/ required)."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path


def main() -> int:
    root = Path(__file__).resolve().parent.parent
    steps = [
        [sys.executable, "scripts/generate_web_claims.py"],
        [sys.executable, "scripts/generate_book.py"],
        [sys.executable, "scripts/generate_docs_portal.py"],
        [sys.executable, "scripts/generate_paper.py"],
        [sys.executable, "scripts/generate_media_kit_pdf.py"],
    ]
    for cmd in steps:
        print(f"[bootstrap] Running {' '.join(cmd)}")
        res = subprocess.run(cmd, cwd=root, check=False)
        if res.returncode != 0:
            print(f"[bootstrap] FAILED: {' '.join(cmd)}")
            return res.returncode

    print("\n[bootstrap] Generated docs, claims, paper, and media kit downloads.")
    if not (root / "artifacts/release/allowlist.json").is_file():
        print("[bootstrap] NOTE: artifacts/release/allowlist.json is absent (gitignored).")
        print("            To run full dataset-dependent integration tests, obtain Elliptic")
        print("            into Dataset/Elliptic/ per docs/data/MANIFEST.md and run:")
        print("            python scripts/export_release_artifact.py && python scripts/export_graphsage_artifact.py")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
