"""Export SHA-256 allowlisted inductive GraphSAGE artifact (lower-performing comparison) to artifacts/release/."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

import numpy as np
import torch
from torch import nn

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from api.artifact_loader import sha256_file
from src.chainguard_trace.calibration.calibrators import PlattCalibrator
from src.chainguard_trace.evaluation.metrics import compute_full_metrics
from src.chainguard_trace.ingestion.elliptic import load_split_config
from src.chainguard_trace.models.graph.gnn import (
    ConfigurableGNN,
    prepare_edge_direction,
)
from src.data_loading import load_elliptic
from src.models.elliptic_gnn import EllipticGNNPipeline


def export_graphsage(
    out_dir: str | Path = "artifacts/release",
    data_dir: str = "Dataset/Elliptic",
    seed: int = 42,
    epochs: int = 40,
) -> dict[str, Any]:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    cfg = load_split_config("configs/splits/elliptic_splits.json")
    e_feat, e_cls, e_edge = load_elliptic(data_dir=data_dir)

    device = "cuda" if torch.cuda.is_available() else "cpu"
    pipe = EllipticGNNPipeline(hidden_dim=64, device=device)
    data = pipe.prepare_data(e_feat, e_cls, e_edge)

    torch.manual_seed(seed)
    np.random.seed(seed)

    model = ConfigurableGNN(in_features=data["x"].shape[1], hidden_dim=64, num_layers=2, arch="graphsage").to(device)
    x = data["x"].to(device)
    ei = prepare_edge_direction(data["edge_index"].to(device), "both")
    y = data["y"].to(device)
    tr_mask = data["train_mask"].to(device)
    va_mask = data["val_mask"].to(device)
    te_mask = data["test_mask"].to(device)

    pos = max((y[tr_mask] == 1).sum().item(), 1)
    neg = max((y[tr_mask] == 0).sum().item(), 1)
    criterion = nn.BCEWithLogitsLoss(pos_weight=torch.tensor([neg / pos], device=device))
    opt = torch.optim.Adam(model.parameters(), lr=0.005, weight_decay=5e-4)

    model.train()
    for _ in range(epochs):
        opt.zero_grad()
        logits = model(x, ei)
        loss = criterion(logits[tr_mask], y[tr_mask])
        loss.backward()
        opt.step()

    model.eval()
    with torch.no_grad():
        probs = torch.sigmoid(model(x, ei)).cpu().numpy()

    y_va = y[va_mask].cpu().numpy()
    p_va = probs[va_mask.cpu().numpy()]
    cal = PlattCalibrator().fit(p_va, y_va)
    va_cal = cal.predict(p_va)

    y_te = y[te_mask].cpu().numpy()
    te_cal = cal.predict(probs[te_mask.cpu().numpy()])

    # Compute training graph degree stats for graph-level OOD checks
    n_nodes = x.size(0)
    deg = torch.zeros(n_nodes)
    if ei.numel() > 0:
        deg.scatter_add_(0, ei[1].cpu(), torch.ones(ei.size(1)))
    tr_deg = deg[tr_mask.cpu()].numpy()

    # Recover scaler params from training steps
    feat_cols = [c for c in e_feat.columns if c not in ("txId", "time_step")]
    tr_raw = e_feat[e_feat["time_step"].between(cfg.train_steps[0], cfg.train_steps[1])][feat_cols].to_numpy(dtype=np.float32)
    mean = np.nanmean(tr_raw, axis=0)
    std = np.where(np.nanstd(tr_raw, axis=0) == 0.0, 1.0, np.nanstd(tr_raw, axis=0))

    weights_path = out / "graphsage_inductive.pt"
    torch.save({k: v.cpu() for k, v in model.state_dict().items()}, weights_path)

    metadata = {
        "schema_version": "1.0.0",
        "model_id": "elliptic_graphsage_2layer_both",
        "version": f"seed-{seed}",
        "role": "lower_performing_comparison",
        "note": "H1 Negative: static/inductive GraphSAGE did not beat tuned tabular XGBoost.",
        "data_source": "elliptic",
        "calibration_status": "fitted",
        "split_id": cfg.name,
        "arch": "graphsage",
        "hidden_dim": 64,
        "num_layers": 2,
        "edge_direction": "both",
        "feature_cols": feat_cols,
        "preprocessor": {"mean": mean.tolist(), "std": std.tolist()},
        "platt_calibrator": {"coef": float(cal._lr.coef_[0][0]), "intercept": float(cal._lr.intercept_[0])},
        "graph_stats": {
            "train_mean_degree": float(np.mean(tr_deg)),
            "train_std_degree": float(np.std(tr_deg)),
        },
        "metrics": {
            "validation": compute_full_metrics(y_va, va_cal),
            "test": compute_full_metrics(y_te, te_cal),
        },
    }
    meta_path = out / "graphsage_metadata.json"
    meta_path.write_text(json.dumps(metadata, indent=2), encoding="utf-8")

    allow_path = out / "allowlist.json"
    allow = json.loads(allow_path.read_text(encoding="utf-8")) if allow_path.is_file() else {"schema_version": "1.0.0", "sha256_allowlist": {}, "files": {}}
    allow["sha256_allowlist"]["graphsage_weights"] = sha256_file(str(weights_path))
    allow["sha256_allowlist"]["graphsage_metadata"] = sha256_file(str(meta_path))
    allow["files"]["graphsage_weights"] = str(weights_path)
    allow["files"]["graphsage_metadata"] = str(meta_path)
    allow_path.write_text(json.dumps(allow, indent=2), encoding="utf-8")

    print(f"[export_graphsage] Exported inductive GraphSAGE to {out} (test AP={metadata['metrics']['test']['average_precision']:.4f})")
    return allow


if __name__ == "__main__":
    export_graphsage()
