"""Dataset integrity audit and SHA-256 manifest utilities."""

import hashlib
from typing import Any

import numpy as np
import pandas as pd


def sha256_file(path: str) -> str:
    """Compute SHA-256 hex digest of a file."""
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def audit_elliptic_dataset(
    features_df: pd.DataFrame,
    classes_df: pd.DataFrame,
    edgelist_df: pd.DataFrame,
) -> dict[str, Any]:
    """Run structural, temporal, and feature-quality audit on an Elliptic-format dataset."""
    feat_cols = [c for c in features_df.columns if c not in ("txId", "time_step")]
    merged = pd.merge(features_df[["txId", "time_step"]], classes_df[["txId", "class_mapped"]], on="txId", how="left")

    tx_set = set(features_df["txId"])
    duplicate_txs = int(features_df["txId"].duplicated().sum())
    missing_src = int((~edgelist_df["txId1"].isin(tx_set)).sum()) if len(edgelist_df) > 0 else 0
    missing_dst = int((~edgelist_df["txId2"].isin(tx_set)).sum()) if len(edgelist_df) > 0 else 0
    self_loops = int((edgelist_df["txId1"] == edgelist_df["txId2"]).sum()) if len(edgelist_df) > 0 else 0

    step_map = dict(zip(features_df["txId"], features_df["time_step"]))
    cross_step_edges = 0
    if len(edgelist_df) > 0:
        s_steps = edgelist_df["txId1"].map(step_map)
        d_steps = edgelist_df["txId2"].map(step_map)
        valid_e = s_steps.notna() & d_steps.notna()
        cross_step_edges = int((s_steps[valid_e] != d_steps[valid_e]).sum())

    X = features_df[feat_cols].to_numpy(dtype=np.float32)
    missing_cells = int(np.isnan(X).sum())
    col_stds = np.nanstd(X, axis=0)
    constant_cols = [feat_cols[i] for i, s in enumerate(col_stds) if s == 0.0]

    per_step: list[dict[str, Any]] = []
    for step_val, grp in merged.groupby("time_step"):
        n_total = len(grp)
        n_illicit = int((grp["class_mapped"] == 1).sum())
        n_licit = int((grp["class_mapped"] == 0).sum())
        n_unknown = int((grp["class_mapped"] == -1).sum())
        per_step.append({
            "time_step": int(step_val),
            "total": n_total,
            "illicit": n_illicit,
            "licit": n_licit,
            "unknown": n_unknown,
            "unknown_fraction": round(n_unknown / max(n_total, 1), 4),
        })

    return {
        "node_count": len(features_df),
        "edge_count": len(edgelist_df),
        "feature_count": len(feat_cols),
        "duplicate_tx_ids": duplicate_txs,
        "missing_edge_endpoints": missing_src + missing_dst,
        "self_loops": self_loops,
        "cross_step_edges": cross_step_edges,
        "missing_feature_cells": missing_cells,
        "constant_feature_columns": constant_cols,
        "label_counts": {
            "illicit": int((merged["class_mapped"] == 1).sum()),
            "licit": int((merged["class_mapped"] == 0).sum()),
            "unknown": int((merged["class_mapped"] == -1).sum()),
        },
        "per_step_summary": per_step,
    }
