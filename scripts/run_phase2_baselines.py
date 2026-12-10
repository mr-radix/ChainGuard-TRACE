"""Run Phase 2 Experiments (E2, E4, E5) on Elliptic with 5 seeds & time-block bootstrap."""

import json
from pathlib import Path
import subprocess
import sys
from typing import Any

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.chainguard_trace.evaluation.metrics import (
    compute_full_metrics,
    time_block_bootstrap,
)
from src.chainguard_trace.features.engineering import build_elliptic_engineered_features
from src.chainguard_trace.forensics.heuristics import HeuristicsOnlyScorer
from src.chainguard_trace.ingestion.elliptic import (
    load_split_config,
    prepare_elliptic_tabular_splits,
)
from src.chainguard_trace.models.tabular.baselines import run_tabular_baselines
from src.data_loading import load_elliptic
from src.models.elliptic_gnn import EllipticGNNPipeline
from src.training.evaluate import find_optimal_thresholds


def _git_info() -> dict[str, Any]:
    try:
        commit = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
        dirty = bool(subprocess.check_output(["git", "status", "--porcelain"], text=True).strip())
        return {"git_commit": commit, "dirty": dirty}
    except Exception:
        return {"git_commit": "unknown", "dirty": True}


def _evaluate_best_tabular_details(
    splits: dict[str, Any],
    seeds: tuple[int, ...] = (42, 43, 44, 45, 46),
) -> dict[str, Any]:
    """Run Random Forest and XGBoost across seeds, returning per-step & pre/post shift details."""
    from sklearn.ensemble import RandomForestClassifier
    from xgboost import XGBClassifier

    X_tr, y_tr = splits["X_train"], splits["y_train"]
    X_va, y_va = splits["X_val"], splits["y_val"]
    X_te, y_te, steps_te = splits["X_test"], splits["y_test"], splits["steps_test"]
    neg = int((y_tr == 0).sum())
    pos = int((y_tr == 1).sum())
    spw = float(neg / max(pos, 1))

    out: dict[str, Any] = {}
    for name in ("random_forest", "xgboost"):
        seed_probs = []
        seed_taus = []
        for s in seeds:
            if name == "random_forest":
                clf = RandomForestClassifier(n_estimators=100, class_weight="balanced", random_state=s, n_jobs=-1)
            else:
                clf = XGBClassifier(
                    n_estimators=100,
                    max_depth=6,
                    learning_rate=0.08,
                    scale_pos_weight=spw,
                    random_state=s,
                    n_jobs=-1,
                    eval_metric="logloss",
                )
            clf.fit(X_tr, y_tr)
            val_p = clf.predict_proba(X_va)[:, 1]
            tau = find_optimal_thresholds(y_va, val_p)["tau_star"] if len(np.unique(y_va)) > 1 else 0.5
            seed_taus.append(tau)
            seed_probs.append(clf.predict_proba(X_te)[:, 1])

        mean_probs = np.mean(seed_probs, axis=0)
        mean_tau = float(np.mean(seed_taus))
        boot = time_block_bootstrap(y_te, mean_probs, steps_te, threshold=mean_tau, n_bootstraps=500, seed=42)

        pre_mask = steps_te <= 42
        post_mask = steps_te >= 43
        per_step = {}
        for st in sorted(np.unique(steps_te)):
            sm = steps_te == st
            per_step[int(st)] = compute_full_metrics(y_te[sm], mean_probs[sm], threshold=mean_tau)

        out[name] = {
            "bootstrap_ci": boot,
            "pre_shift_40_42": compute_full_metrics(y_te[pre_mask], mean_probs[pre_mask], threshold=mean_tau),
            "post_shift_43_49": compute_full_metrics(y_te[post_mask], mean_probs[post_mask], threshold=mean_tau),
            "per_step": per_step,
        }
    return out


def main() -> None:
    with open("configs/models/tabular_baselines.json", "r") as f:
        model_cfg = json.load(f)
    seeds = tuple(int(s) for s in model_cfg["seeds"])

    print("[Phase2] Loading Elliptic dataset...")
    features_df, classes_df, edgelist_df = load_elliptic(data_dir="Dataset/Elliptic")

    # E2: Fixed chronological split (Rung 0 & Rung 2 native)
    fixed_cfg = load_split_config("configs/splits/elliptic_splits.json")
    fixed_splits = prepare_elliptic_tabular_splits(features_df, classes_df, fixed_cfg)
    print("[E2] Running Rung 0 & Rung 2 (native features, 5 seeds)...")
    e2_native = run_tabular_baselines(
        fixed_splits["X_train"],
        fixed_splits["y_train"],
        fixed_splits["X_val"],
        fixed_splits["y_val"],
        fixed_splits["X_test"],
        fixed_splits["y_test"],
        seeds=seeds,
    )

    # Rung 1: Heuristics-only baseline
    print("[E2] Running Rung 1 (heuristics-only)...")
    eng_features_df = build_elliptic_engineered_features(features_df, edgelist_df)
    merged_eng = pd.merge(eng_features_df, classes_df[["txId", "class_mapped"]], on="txId", how="inner")
    tr_h = merged_eng[(merged_eng["time_step"] <= 34) & (merged_eng["class_mapped"] != -1)]
    va_h = merged_eng[(merged_eng["time_step"] >= 35) & (merged_eng["time_step"] <= 39) & (merged_eng["class_mapped"] != -1)]
    te_h = merged_eng[(merged_eng["time_step"] >= 40) & (merged_eng["class_mapped"] != -1)]
    heur = HeuristicsOnlyScorer().fit(tr_h)
    tau_h = find_optimal_thresholds(va_h["class_mapped"].to_numpy(), heur.score(va_h))["tau_star"]
    e2_rung1 = compute_full_metrics(te_h["class_mapped"].to_numpy(), heur.score(te_h), threshold=tau_h)

    # Rung 3: Engineered features (native + structural + 1-hop neighbor + quality)
    print("[E2] Running Rung 3 (engineered features, 5 seeds)...")
    eng_splits = prepare_elliptic_tabular_splits(eng_features_df, classes_df, fixed_cfg)
    e2_engineered = run_tabular_baselines(
        eng_splits["X_train"],
        eng_splits["y_train"],
        eng_splits["X_val"],
        eng_splits["y_val"],
        eng_splits["X_test"],
        eng_splits["y_test"],
        seeds=seeds,
    )

    # E5: Pre/post shift & time-block bootstrap on RF & XGBoost
    print("[E5] Running pre/post shift & per-step analysis...")
    e5_details = _evaluate_best_tabular_details(fixed_splits, seeds=seeds)

    # GraphSAGE 5-seed baseline in repaired EllipticGNNPipeline
    print("[E2-GNN] Running 5-seed GraphSAGE baseline...")
    gnn_runs = []
    for s in seeds:
        gnn_pipe = EllipticGNNPipeline(hidden_dim=64, lr=0.005, dropout=0.2, seed=s)
        gnn_data = gnn_pipe.prepare_data(features_df, classes_df, edgelist_df)
        gnn_m = gnn_pipe.train(gnn_data, epochs=30, verbose=False)
        gnn_m["seed"] = s
        gnn_runs.append(gnn_m)

    # E4: Rolling-origin windows w1..w4
    print("[E4] Running rolling-origin windows w1..w4...")
    e4_windows: dict[str, Any] = {}
    for w_name in ("w1", "w2", "w3", "w4"):
        w_cfg = load_split_config("configs/splits/elliptic_splits.json", window_name=w_name)
        w_splits = prepare_elliptic_tabular_splits(features_df, classes_df, w_cfg)
        w_res = run_tabular_baselines(
            w_splits["X_train"],
            w_splits["y_train"],
            w_splits["X_val"],
            w_splits["y_val"],
            w_splits["X_test"],
            w_splits["y_test"],
            seeds=seeds,
        )
        e4_windows[w_name] = {
            m: {"ap_mean": w_res[m]["ap_mean"], "ap_std": w_res[m]["ap_std"], "f1_mean": w_res[m]["f1_mean"], "f1_std": w_res[m]["f1_std"]}
            for m in w_res
        }

    # Archive manifest
    out_dir = Path("experiments/phase2_baselines")
    out_dir.mkdir(parents=True, exist_ok=True)
    manifest = {
        "git": _git_info(),
        "seeds": list(seeds),
        "e2_rung1_heuristics": e2_rung1,
        "e2_native": {m: {"ap_mean": e2_native[m]["ap_mean"], "ap_std": e2_native[m]["ap_std"], "f1_mean": e2_native[m]["f1_mean"], "f1_std": e2_native[m]["f1_std"]} for m in e2_native},
        "e2_engineered": {m: {"ap_mean": e2_engineered[m]["ap_mean"], "ap_std": e2_engineered[m]["ap_std"], "f1_mean": e2_engineered[m]["f1_mean"], "f1_std": e2_engineered[m]["f1_std"]} for m in e2_engineered},
        "e2_graphsage": {
            "ap_mean": float(np.mean([r["pr_auc"] for r in gnn_runs])),
            "ap_std": float(np.std([r["pr_auc"] for r in gnn_runs])),
            "f1_mean": float(np.mean([r["f1"] for r in gnn_runs])),
            "f1_std": float(np.std([r["f1"] for r in gnn_runs])),
            "runs": gnn_runs,
        },
        "e4_rolling_origin": e4_windows,
        "e5_shift_analysis": e5_details,
    }
    with open(out_dir / "manifest.json", "w") as f:
        json.dump(manifest, f, indent=2)

    # Write markdown report
    lines = [
        "# Phase 2 Evaluation Report: Elliptic Baselines (E2, E4, E5)",
        "",
        f"**Git commit:** `{manifest['git']['git_commit']}` (dirty: `{manifest['git']['dirty']}`)",
        f"**Seeds:** `{list(seeds)}` | **Fixed split:** Train `1..34`, Val `35..39`, Test `40..49`",
        "",
        "## 1. E2: Fixed Chronological Split (Rungs 0–3 + GraphSAGE)",
        "",
        "| Rung | Model | AP (Mean ± Std) | F1 (Mean ± Std) |",
        "|---|---|---|---|",
        f"| 0 | `base_rate` | {e2_native['base_rate']['ap_mean']:.4f} ± {e2_native['base_rate']['ap_std']:.4f} | {e2_native['base_rate']['f1_mean']:.4f} ± {e2_native['base_rate']['f1_std']:.4f} |",
        f"| 1 | `heuristics_only` | {e2_rung1['average_precision']:.4f} | {e2_rung1['f1']:.4f} |",
    ]
    for m in ("logistic_regression", "random_forest", "xgboost"):
        lines.append(
            f"| 2 | `{m}` (native) | {e2_native[m]['ap_mean']:.4f} ± {e2_native[m]['ap_std']:.4f} | {e2_native[m]['f1_mean']:.4f} ± {e2_native[m]['f1_std']:.4f} |"
        )
    for m in ("logistic_regression", "random_forest", "xgboost"):
        lines.append(
            f"| 3 | `{m}` (engineered) | {e2_engineered[m]['ap_mean']:.4f} ± {e2_engineered[m]['ap_std']:.4f} | {e2_engineered[m]['f1_mean']:.4f} ± {e2_engineered[m]['f1_std']:.4f} |"
        )
    lines.append(
        f"| 4 | `graphsage` (64d, 30ep) | {manifest['e2_graphsage']['ap_mean']:.4f} ± {manifest['e2_graphsage']['ap_std']:.4f} | {manifest['e2_graphsage']['f1_mean']:.4f} ± {manifest['e2_graphsage']['f1_std']:.4f} |"
    )

    lines.extend([
        "",
        "## 2. E4: Rolling-Origin Evaluation (`w1`–`w4`)",
        "",
        "| Window | `random_forest` AP | `xgboost` AP | `logistic_regression` AP |",
        "|---|---|---|---|",
    ])
    for w_name, w_data in e4_windows.items():
        lines.append(
            f"| `{w_name}` | {w_data['random_forest']['ap_mean']:.4f} ± {w_data['random_forest']['ap_std']:.4f} | "
            f"{w_data['xgboost']['ap_mean']:.4f} ± {w_data['xgboost']['ap_std']:.4f} | "
            f"{w_data['logistic_regression']['ap_mean']:.4f} ± {w_data['logistic_regression']['ap_std']:.4f} |"
        )

    lines.extend([
        "",
        "## 3. E5: Pre-Shift (`40..42`) vs Post-Shift (`43..49`)",
        "",
        "| Model | Pre-Shift AP | Pre-Shift F1 | Post-Shift AP | Post-Shift F1 |",
        "|---|---|---|---|---|",
    ])
    for m in ("random_forest", "xgboost"):
        pre = e5_details[m]["pre_shift_40_42"]
        post = e5_details[m]["post_shift_43_49"]
        lines.append(
            f"| `{m}` | {pre['average_precision']:.4f} | {pre['f1']:.4f} | {post['average_precision']:.4f} | {post['f1']:.4f} |"
        )

    with open("docs/EVAL_REPORT_phase2_elliptic.md", "w") as f:
        f.write("\n".join(lines) + "\n")

    print("[Phase2] Done! Wrote experiments/phase2_baselines/manifest.json and docs/EVAL_REPORT_phase2_elliptic.md")


if __name__ == "__main__":
    main()
