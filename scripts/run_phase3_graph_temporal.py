"""Run Phase 3 Experiments (E3, E6, E12) on Elliptic & Elliptic++ and decide H1/H2."""

import json
import subprocess
import sys
from pathlib import Path
from typing import Any

import numpy as np
import torch
from torch import nn

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.chainguard_trace.evaluation.manifest_utils import collect_manifest_metadata
from src.chainguard_trace.evaluation.metrics import compute_full_metrics
from src.chainguard_trace.ingestion.elliptic import (
    load_split_config,
    prepare_elliptic_tabular_splits,
)
from src.chainguard_trace.ingestion.elliptic_pp import load_elliptic_pp_transactions
from src.chainguard_trace.models.graph.gnn import (
    ConfigurableGNN,
    prepare_edge_direction,
)
from src.chainguard_trace.models.tabular.baselines import run_tabular_baselines
from src.chainguard_trace.models.temporal.hybrid import HybridGatedModel
from src.data_loading import load_elliptic
from src.models.elliptic_gnn import EllipticGNNPipeline
from src.training.evaluate import find_optimal_thresholds


def _git_info() -> dict[str, Any]:
    try:
        commit = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
        dirty = bool(subprocess.check_output(["git", "status", "--porcelain"], text=True).strip())
        return {"git_commit": commit, "dirty": dirty}
    except (subprocess.SubprocessError, OSError):
        return {"git_commit": "unknown", "dirty": True}


def _train_torch_model(
    model: nn.Module,
    data: dict[str, Any],
    edge_index: torch.Tensor,
    device: str,
    seed: int,
    epochs: int = 40,
    lr: float = 0.005,
    pass_time_steps: bool = False,
) -> dict[str, Any]:
    torch.manual_seed(seed)
    x = data["x"].to(device)
    y = data["y"].to(device)
    ei = edge_index.to(device)
    steps = data["time_steps"].to(device)
    tr_mask = data["train_mask"].to(device)
    va_mask = data["val_mask"].to(device)
    te_mask = data["test_mask"].to(device)

    y_tr = y[tr_mask]
    pos = float((y_tr == 1).sum().item())
    neg = float((y_tr == 0).sum().item())
    pos_weight = torch.tensor([neg / max(pos, 1.0)], device=device)

    criterion = nn.BCEWithLogitsLoss(pos_weight=pos_weight)
    optimizer = torch.optim.Adam(model.parameters(), lr=lr, weight_decay=1e-4)
    scheduler = torch.optim.lr_scheduler.ReduceLROnPlateau(optimizer, mode="max", factor=0.5, patience=5)

    best_val_ap = -1.0
    best_state = None
    for _ in range(epochs):
        model.train()
        optimizer.zero_grad()
        logits = model(x, ei, steps) if pass_time_steps else model(x, ei)
        loss = criterion(logits[tr_mask], y[tr_mask])
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), max_norm=1.0)
        optimizer.step()

        model.eval()
        with torch.no_grad():
            v_logits = model(x, ei, steps) if pass_time_steps else model(x, ei)
            v_probs = torch.sigmoid(v_logits[va_mask]).cpu().numpy()
            v_y = y[va_mask].cpu().numpy().astype(int)
            v_ap = compute_full_metrics(v_y, v_probs)["average_precision"]
            scheduler.step(v_ap)
            if v_ap > best_val_ap:
                best_val_ap = v_ap
                best_state = {k: v.detach().cpu().clone() for k, v in model.state_dict().items()}

    if best_state is not None:
        model.load_state_dict({k: v.to(device) for k, v in best_state.items()})

    model.eval()
    with torch.no_grad():
        if pass_time_steps and hasattr(model, "forward_with_gates"):
            logits, gates = model.forward_with_gates(x, ei, steps)
            mean_gates = gates[te_mask].mean(dim=0).cpu().tolist()
        else:
            logits = model(x, ei, steps) if pass_time_steps else model(x, ei)
            mean_gates = None
        v_probs = torch.sigmoid(logits[va_mask]).cpu().numpy()
        v_y = y[va_mask].cpu().numpy().astype(int)
        t_probs = torch.sigmoid(logits[te_mask]).cpu().numpy()
        t_y = y[te_mask].cpu().numpy().astype(int)

    tau = find_optimal_thresholds(v_y, v_probs)["tau_star"] if len(np.unique(v_y)) > 1 else 0.5
    m = compute_full_metrics(t_y, t_probs, threshold=tau)
    m["val_threshold"] = float(tau)
    if mean_gates is not None:
        m["mean_gates"] = [round(float(g), 4) for g in mean_gates]
    return m


def _summarize_runs(runs: list[dict[str, Any]]) -> dict[str, Any]:
    aps = [r["average_precision"] for r in runs]
    f1s = [r["f1"] for r in runs]
    out: dict[str, Any] = {
        "ap_mean": float(np.mean(aps)),
        "ap_std": float(np.std(aps)),
        "f1_mean": float(np.mean(f1s)),
        "f1_std": float(np.std(f1s)),
        "runs": runs,
    }
    if runs and "mean_gates" in runs[0]:
        out["mean_gates"] = np.mean([r["mean_gates"] for r in runs], axis=0).round(4).tolist()
    return out


def main() -> None:
    device = "cuda" if torch.cuda.is_available() else "cpu"
    seeds = (42, 43, 44, 45, 46)
    print(f"[Phase3] Using device={device}, seeds={seeds}")

    features_df, classes_df, edgelist_df = load_elliptic(data_dir="Dataset/Elliptic")
    pipe = EllipticGNNPipeline(hidden_dim=64, device=device)
    data = pipe.prepare_data(features_df, classes_df, edgelist_df)
    in_feats = int(data["num_features"])
    base_ei = data["edge_index"]

    # E3: Static GNN architectures + direction + depth ablations
    print("[E3] Running static GNN architectures & ablations...")
    e3_results: dict[str, Any] = {}
    configs_e3 = [
        ("gcn_2layer_incoming", "gcn", 2, "incoming"),
        ("graphsage_2layer_incoming", "graphsage", 2, "incoming"),
        ("gat_2layer_incoming", "gat", 2, "incoming"),
        ("graphsage_2layer_outgoing", "graphsage", 2, "outgoing"),
        ("graphsage_2layer_both", "graphsage", 2, "both"),
        ("graphsage_1layer_incoming", "graphsage", 1, "incoming"),
        ("graphsage_3layer_incoming", "graphsage", 3, "incoming"),
    ]
    for label, arch, depth, direction in configs_e3:
        ei_dir = prepare_edge_direction(base_ei, direction=direction)
        runs = []
        for s in seeds:
            torch.manual_seed(s)
            m = ConfigurableGNN(in_feats, hidden_dim=64, num_layers=depth, arch=arch, dropout=0.2).to(device)
            runs.append(_train_torch_model(m, data, ei_dir, device=device, seed=s, epochs=40))
        e3_results[label] = _summarize_runs(runs)
        print(f"  {label}: AP={e3_results[label]['ap_mean']:.4f}±{e3_results[label]['ap_std']:.4f}, F1={e3_results[label]['f1_mean']:.4f}")

    # E6: Hybrid gated model & ablations
    print("[E6] Running HybridGatedModel & ablations...")
    e6_results: dict[str, Any] = {}
    configs_e6 = [
        ("hybrid_full", {"use_graph": True, "use_temporal": True, "use_skip": True, "fixed_gating": False}),
        ("hybrid_no_graph", {"use_graph": False, "use_temporal": True, "use_skip": True, "fixed_gating": False}),
        ("hybrid_static_no_temporal", {"use_graph": True, "use_temporal": False, "use_skip": True, "fixed_gating": False}),
        ("hybrid_no_skip", {"use_graph": True, "use_temporal": True, "use_skip": False, "fixed_gating": False}),
        ("hybrid_fixed_gating", {"use_graph": True, "use_temporal": True, "use_skip": True, "fixed_gating": True}),
    ]
    for label, kw in configs_e6:
        runs = []
        for s in seeds:
            torch.manual_seed(s)
            m = HybridGatedModel(in_feats, hidden_dim=64, dropout=0.2, **kw).to(device)
            runs.append(_train_torch_model(m, data, base_ei, device=device, seed=s, epochs=40, pass_time_steps=True))
        e6_results[label] = _summarize_runs(runs)
        print(f"  {label}: AP={e6_results[label]['ap_mean']:.4f}±{e6_results[label]['ap_std']:.4f}, F1={e6_results[label]['f1_mean']:.4f}")

    # E6-Rolling: Rolling-origin windows w1..w4 per Amendment A2
    print("[E6-Rolling] Evaluating static GNN vs HybridGatedModel on rolling windows w1..w4...")
    raw_splits_json = json.loads(Path("configs/splits/elliptic_splits.json").read_text(encoding="utf-8"))
    e6_rolling: dict[str, Any] = {}
    for w in raw_splits_json.get("rolling_origin_windows", []):
        wname = w["name"]
        w_data = pipe.prepare_data(
            features_df,
            classes_df,
            edgelist_df,
            train_end_step=int(w["train_steps"][1]),
            val_end_step=int(w["val_steps"][1]),
        )
        # Restrict test_mask to window's test_steps
        t_steps = w_data["time_steps"]
        y_vec = w_data["y"]
        w_data["test_mask"] = (t_steps >= int(w["test_steps"][0])) & (t_steps <= int(w["test_steps"][1])) & (y_vec != -1)
        ei_both_w = prepare_edge_direction(w_data["edge_index"], "both")
        in_f_w = w_data["x"].shape[1]

        gnn_w = _summarize_runs([
            _train_torch_model(ConfigurableGNN(in_f_w, 64, 2, "graphsage", 0.2).to(device), w_data, ei_both_w, device, s, epochs=30)
            for s in seeds
        ])
        hyb_full_w = _summarize_runs([
            _train_torch_model(HybridGatedModel(in_f_w, 64, 0.2, True, True, True, False).to(device), w_data, ei_both_w, device, s, epochs=30, pass_time_steps=True)
            for s in seeds
        ])
        hyb_notemp_w = _summarize_runs([
            _train_torch_model(HybridGatedModel(in_f_w, 64, 0.2, True, False, True, False).to(device), w_data, ei_both_w, device, s, epochs=30, pass_time_steps=True)
            for s in seeds
        ])
        e6_rolling[wname] = {
            "graphsage_2layer_both": gnn_w,
            "hybrid_full": hyb_full_w,
            "hybrid_static_no_temporal": hyb_notemp_w,
        }
        print(
            f"  {wname}: static_gnn={gnn_w['ap_mean']:.4f}, "
            f"hybrid_full={hyb_full_w['ap_mean']:.4f}, "
            f"hybrid_no_temp={hyb_notemp_w['ap_mean']:.4f}"
        )

    # E12: Elliptic++ transaction transfer (182 features vs 165 shared)
    print("[E12] Running Elliptic++ transaction evaluation...")
    epp_feat, epp_cls, _ = load_elliptic_pp_transactions(data_dir="Dataset/Elliptic++ Dataset")
    fixed_cfg = load_split_config("configs/splits/elliptic_splits.json")
    epp_splits = prepare_elliptic_tabular_splits(epp_feat, epp_cls, fixed_cfg, preserve_nan=True)
    e12_res = run_tabular_baselines(
        epp_splits["X_train"],
        epp_splits["y_train"],
        epp_splits["X_val"],
        epp_splits["y_val"],
        epp_splits["X_test"],
        epp_splits["y_test"],
        seeds=seeds,
    )

    # Archive manifest
    out_dir = Path("experiments/phase3_graph_temporal")
    out_dir.mkdir(parents=True, exist_ok=True)
    meta = collect_manifest_metadata(
        config_paths=["configs/splits/elliptic_splits.json"],
        dataset_group="elliptic",
    )
    manifest = {
        **meta,
        "split_id": fixed_cfg.name,
        "device": device,
        "seeds": list(seeds),
        "e3_static_gnn": e3_results,
        "e6_hybrid_ablations": e6_results,
        "e6_rolling_origin": e6_rolling,
        "e12_elliptic_pp_tx": {
            m: {"ap_mean": e12_res[m]["ap_mean"], "ap_std": e12_res[m]["ap_std"], "f1_mean": e12_res[m]["f1_mean"], "f1_std": e12_res[m]["f1_std"]}
            for m in e12_res
        },
    }
    with open(out_dir / "manifest.json", "w") as f:
        json.dump(manifest, f, indent=2)

    # Compare against Phase 2 best tabular (xgboost AP 0.6728) & Amendment A2
    best_e3_name = max(e3_results, key=lambda k: e3_results[k]["ap_mean"])
    best_e6_name = max(e6_results, key=lambda k: e6_results[k]["ap_mean"])
    h1_outcome = "Supported" if e3_results[best_e3_name]["ap_mean"] > 0.6728 else "Negative / Refuted (tabular XGBoost/RF matches or exceeds static GNNs)"

    wins_vs_static = sum(
        1 for wv in e6_rolling.values()
        if wv["hybrid_full"]["ap_mean"] > wv["graphsage_2layer_both"]["ap_mean"]
    )
    wins_vs_ablation = sum(
        1 for wv in e6_rolling.values()
        if wv["hybrid_full"]["ap_mean"] > (wv["hybrid_static_no_temporal"]["ap_mean"] + wv["hybrid_static_no_temporal"]["ap_std"])
    )
    h2_outcome = (
        f"Supported (beats static GNN on {wins_vs_static}/4 windows and ablation on {wins_vs_ablation}/4 windows)"
        if (wins_vs_static >= 2 and wins_vs_ablation >= 2)
        else f"Negative / Not Supported under Amendment A2 (beats static GNN on {wins_vs_static}/4 windows; beats no-temporal ablation outside 1-std on {wins_vs_ablation}/4 windows)"
    )

    lines = [
        "# Phase 3 Evaluation Report: Graph & Temporal Models (E3, E6, E12)",
        "",
        f"**Git commit:** `{manifest['git']['git_commit']}` | **Device:** `{device}` | **Seeds:** `{list(seeds)}`",
        "",
        "## 1. E3: Static GNNs, Edge Direction & Depth Ablations (Elliptic)",
        "",
        "| Variant | AP (Mean ± Std) | F1 (Mean ± Std) |",
        "|---|---|---|",
    ]
    for k, v in e3_results.items():
        lines.append(f"| `{k}` | {v['ap_mean']:.4f} ± {v['ap_std']:.4f} | {v['f1_mean']:.4f} ± {v['f1_std']:.4f} |")

    lines.extend([
        "",
        "## 2. E6: Hybrid Gated Model & Ablations (Elliptic)",
        "",
        "| Variant | AP (Mean ± Std) | F1 (Mean ± Std) | Mean Gates |",
        "|---|---|---|---|",
    ])
    for k, v in e6_results.items():
        gates_str = str(v.get("mean_gates", "N/A"))
        lines.append(f"| `{k}` | {v['ap_mean']:.4f} ± {v['ap_std']:.4f} | {v['f1_mean']:.4f} ± {v['f1_std']:.4f} | `{gates_str}` |")

    lines.extend([
        "",
        "## 3. E12: Elliptic++ Transaction Transfer (182 Features)",
        "",
        "| Model | AP (Mean ± Std) | F1 (Mean ± Std) |",
        "|---|---|---|",
    ])
    for m in ("logistic_regression", "random_forest", "xgboost"):
        v = e12_res[m]
        lines.append(f"| `{m}` | {v['ap_mean']:.4f} ± {v['ap_std']:.4f} | {v['f1_mean']:.4f} ± {v['f1_std']:.4f} |")

    lines.extend([
        "",
        "## 4. Pre-Registered Hypothesis Decisions (PROTOCOL.md)",
        "",
        f"- **H1 (Graph > Tabular):** **{h1_outcome}** (Best static GNN `{best_e3_name}` AP={e3_results[best_e3_name]['ap_mean']:.4f} vs Phase 2 XGBoost AP=0.6728).",
        f"- **H2 (Temporal/Hybrid > Static GNN):** **{h2_outcome}** (`hybrid_full` AP={e6_results['hybrid_full']['ap_mean']:.4f}, best hybrid `{best_e6_name}` AP={e6_results[best_e6_name]['ap_mean']:.4f}).",
    ])

    with open("docs/EVAL_REPORT_phase3_graph_temporal.md", "w") as f:
        f.write("\n".join(lines) + "\n")

    print("[Phase3] Done! Wrote experiments/phase3_graph_temporal/manifest.json and docs/EVAL_REPORT_phase3_graph_temporal.md")


if __name__ == "__main__":
    main()
