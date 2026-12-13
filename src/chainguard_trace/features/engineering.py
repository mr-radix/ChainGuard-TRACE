"""Leakage-safe structural, 1-hop neighbor, and data-quality feature engineering (Rung 3)."""


import numpy as np
import pandas as pd

FEATURE_REGISTRY: list[dict[str, str]] = [
    {"name": "in_degree", "family": "structural", "availability": "same_step_graph"},
    {"name": "out_degree", "family": "structural", "availability": "same_step_graph"},
    {"name": "total_degree", "family": "structural", "availability": "same_step_graph"},
    {"name": "missing_feature_count", "family": "data_quality", "availability": "current_node"},
    {"name": "pred_mean_f1", "family": "neighbor_aggregate", "availability": "same_step_graph"},
    {"name": "succ_mean_f1", "family": "neighbor_aggregate", "availability": "same_step_graph"},
]


def build_elliptic_engineered_features(
    features_df: pd.DataFrame,
    edgelist_df: pd.DataFrame,
) -> pd.DataFrame:
    """
    Compute Rung 3 structural, same-step 1-hop neighbor, and data-quality features.
    Strictly excludes edges crossing time steps so no future step information leaks.
    """
    out = features_df.copy()
    feat_cols = [c for c in features_df.columns if c not in ("txId", "time_step")]

    # Data-quality indicator
    out["missing_feature_count"] = features_df[feat_cols].isna().sum(axis=1).astype(np.float32)

    # Filter edges to same-step only (extra leakage guard)
    step_map = dict(zip(features_df["txId"], features_df["time_step"]))
    if len(edgelist_df) > 0:
        s_step = edgelist_df["txId1"].map(step_map)
        d_step = edgelist_df["txId2"].map(step_map)
        same_step = edgelist_df[s_step.notna() & d_step.notna() & (s_step == d_step)]
    else:
        same_step = edgelist_df

    in_deg = same_step.groupby("txId2").size() if len(same_step) > 0 else pd.Series(dtype=float)
    out_deg = same_step.groupby("txId1").size() if len(same_step) > 0 else pd.Series(dtype=float)

    out["in_degree"] = out["txId"].map(in_deg).fillna(0.0).astype(np.float32)
    out["out_degree"] = out["txId"].map(out_deg).fillna(0.0).astype(np.float32)
    out["total_degree"] = (out["in_degree"] + out["out_degree"]).astype(np.float32)

    # 1-hop neighbor aggregate over first local feature (feature_1 or Local_feature_1)
    f1_col = "feature_1" if "feature_1" in features_df.columns else feat_cols[0]
    f1_map = dict(zip(features_df["txId"], features_df[f1_col].fillna(0.0)))

    if len(same_step) > 0:
        edge_df = same_step[["txId1", "txId2"]].copy()
        edge_df["src_f1"] = edge_df["txId1"].map(f1_map).fillna(0.0)
        edge_df["dst_f1"] = edge_df["txId2"].map(f1_map).fillna(0.0)
        pred_mean = edge_df.groupby("txId2")["src_f1"].mean()
        succ_mean = edge_df.groupby("txId1")["dst_f1"].mean()
        out["pred_mean_f1"] = out["txId"].map(pred_mean).fillna(0.0).astype(np.float32)
        out["succ_mean_f1"] = out["txId"].map(succ_mean).fillna(0.0).astype(np.float32)
    else:
        out["pred_mean_f1"] = np.float32(0.0)
        out["succ_mean_f1"] = np.float32(0.0)

    out.attrs["data_source"] = features_df.attrs.get("data_source", "unknown")
    return out
