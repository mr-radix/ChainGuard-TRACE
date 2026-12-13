"""Shared run-manifest metadata utilities (Amendment A6)."""

import hashlib
import json
import platform
import subprocess
from pathlib import Path
from typing import Any

import numpy
import pandas
import sklearn
import torch
import xgboost


def collect_manifest_metadata(
    config_paths: list[str] | None = None,
    dataset_group: str = "elliptic",
) -> dict[str, Any]:
    """Collect git commit/dirty, config hash, dataset hashes, and environment versions."""
    try:
        commit = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
        dirty = bool(subprocess.check_output(["git", "status", "--porcelain"], text=True).strip())
    except (subprocess.SubprocessError, OSError):
        commit, dirty = "unknown", True

    h = hashlib.sha256()
    for p in sorted(config_paths or []):
        fp = Path(p)
        if fp.is_file():
            h.update(fp.read_bytes())

    ds_hashes: dict[str, str] = {}
    ds_path = Path("configs/data/dataset_manifest.json")
    if ds_path.is_file():
        raw_ds = json.loads(ds_path.read_text(encoding="utf-8"))
        for item in raw_ds.get(dataset_group, []):
            ds_hashes[item["path"]] = item["sha256"]

    return {
        "git": {"git_commit": commit, "dirty": dirty},
        "config_hash": h.hexdigest(),
        "dataset_hashes": ds_hashes,
        "environment": {
            "python": platform.python_version(),
            "numpy": numpy.__version__,
            "pandas": pandas.__version__,
            "scikit_learn": sklearn.__version__,
            "xgboost": xgboost.__version__,
            "torch": torch.__version__,
        },
    }
