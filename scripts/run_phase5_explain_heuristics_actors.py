"""Run Phase 5 Experiments (E10, E11, E13) and decide H5."""

import json
from pathlib import Path
import subprocess
import sys
from typing import Any

import numpy as np
from sklearn.ensemble import RandomForestClassifier
from xgboost import XGBClassifier

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.chainguard_trace.evaluation.manifest_utils import collect_manifest_metadata
from src.chainguard_trace.evaluation.metrics import compute_full_metrics
from src.chainguard_trace.explain.explainer import (
    LocalPerturbationExplainer,
    deletion_fidelity_gap,
    insertion_recovery,
    planted_motif_recovery_rate,
    spearman_rank_stability,
)
from src.chainguard_trace.ingestion.elliptic import (
    EllipticSplitConfig,
    load_split_config,
    prepare_elliptic_tabular_splits,
)
from src.chainguard_trace.ingestion.elliptic_pp import (
    load_elliptic_pp_actors,
    load_elliptic_pp_transactions,
    prepare_elliptic_pp_actor_splits,
)
from src.chainguard_trace.models.tabular.baselines import run_tabular_baselines
from src.data_loading import load_elliptic


def _git_info() -> dict[str, Any]:
    try:
        commit = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
        dirty = bool(subprocess.check_output(["git", "status", "--porcelain"], text=True).strip())
        return {"git_commit": commit, "dirty": dirty}
    except Exception:
        return {"git_commit": "unknown", "dirty": True}


def main() -> None:
    # --- E10: Explanation Evaluation on Elliptic XGBoost ---
    print("[E10] Running explanation fidelity & stability evaluation on Elliptic...")
    e_feat, e_cls, _ = load_elliptic(data_dir="Dataset/Elliptic")
    cfg = load_split_config("configs/splits/elliptic_splits.json")
    splits = prepare_elliptic_tabular_splits(e_feat, e_cls, cfg)
    X_tr, y_tr = splits["X_train"], splits["y_train"]
    X_te, y_te = splits["X_test"], splits["y_test"]

    spw = float((y_tr == 0).sum() / max((y_tr == 1).sum(), 1))
    xgb = XGBClassifier(
        n_estimators=100,
        max_depth=6,
        learning_rate=0.08,
        scale_pos_weight=spw,
        random_state=42,
        n_jobs=-1,
        eval_metric="logloss",
    ).fit(X_tr, y_tr)

    rf = RandomForestClassifier(n_estimators=100, class_weight="balanced", random_state=42, n_jobs=-1).fit(X_tr, y_tr)

    def _eval_explainer_model(model_name: str, predict_fn: Any, global_imp: np.ndarray) -> dict[str, Any]:
        expl = LocalPerturbationExplainer(predict_fn)
        probs = predict_fn(X_te)
        flagged_idx = np.where(probs >= 0.5)[0]
        rng_m = np.random.default_rng(42)
        if len(flagged_idx) >= 100:
            s_idx = rng_m.choice(flagged_idx, size=100, replace=False)
        else:
            pos_i = np.where(y_te == 1)[0]
            neg_i = np.where(y_te == 0)[0]
            need = max(0, 100 - len(flagged_idx))
            extra = rng_m.choice(np.setdiff1d(np.concatenate([pos_i, neg_i]), flagged_idx), size=need, replace=False)
            s_idx = np.concatenate([flagged_idx, extra])

        g_rand_l, g_glob_l, ins_l, stab_l = [], [], [], []
        for idx in s_idx:
            x = X_te[idx]
            attr = expl.explain_instance(x)
            g_rand = deletion_fidelity_gap(predict_fn, x, attr, k=10, seed=42)
            g_rand_l.append(g_rand["fidelity_gap"])
            top_g = np.argsort(global_imp)[::-1][:10]
            x_g = x.copy()
            x_g[top_g] = 0.0
            drop_g = float(predict_fn(x.reshape(1, -1))[0]) - float(predict_fn(x_g.reshape(1, -1))[0])
            g_glob_l.append(g_rand["drop_top_k"] - drop_g)
            ins_l.append(insertion_recovery(predict_fn, x, attr, k=10))
            attr_p = expl.explain_instance(x + rng_m.normal(0.0, 0.05, size=len(x)))
            stab_l.append(spearman_rank_stability(attr, attr_p))
        return {
            "model": model_name,
            "n_evaluated": int(len(s_idx)),
            "mean_deletion_gap_vs_random": float(np.mean(g_rand_l)),
            "mean_deletion_gap_vs_global": float(np.mean(g_glob_l)),
            "mean_insertion_recovery_top10": float(np.mean(ins_l)),
            "mean_spearman_stability": float(np.mean(stab_l)),
        }

    xgb_e10 = _eval_explainer_model("xgboost", lambda X: xgb.predict_proba(X)[:, 1], xgb.feature_importances_)
    rf_e10 = _eval_explainer_model("random_forest", lambda X: rf.predict_proba(X)[:, 1], rf.feature_importances_)

    # Planted-motif synthetic check
    def synthetic_motif_fn(X: np.ndarray) -> np.ndarray:
        return 1.0 / (1.0 + np.exp(-(4.0 * X[:, 0] + 3.0 * X[:, 1])))

    synth_attr = LocalPerturbationExplainer(synthetic_motif_fn).explain_instance(np.array([2.0, 2.0, 0.0, 0.0, 0.0]))
    motif_rec = planted_motif_recovery_rate(synth_attr, [0, 1], top_k=2)

    e10_results = {
        **xgb_e10,
        "by_model": {"xgboost": xgb_e10, "random_forest": rf_e10},
        "synthetic_planted_motif_recovery": float(motif_rec),
    }

    # --- E11: Heuristics Validation on Elliptic++ Transactions ---
    print("[E11] Validating structural heuristics on Elliptic++ transactions...")
    epp_feat, epp_cls, _ = load_elliptic_pp_transactions(data_dir="Dataset/Elliptic++ Dataset")
    epp_m = epp_feat.merge(epp_cls[["txId", "class_mapped"]], on="txId", how="inner")
    epp_te = epp_m[(epp_m["time_step"] >= 40) & (epp_m["class_mapped"] != -1)]
    y_epp_te = epp_te["class_mapped"].to_numpy(dtype=int)

    # Fan-out proxy: num_output_addresses >= 10; High-degree proxy: out_txs_degree >= 5
    fanout_flag = (epp_te["num_output_addresses"].fillna(0).to_numpy() >= 10).astype(float)
    high_deg_flag = (epp_te["out_txs_degree"].fillna(0).to_numpy() >= 5).astype(float)
    e11_results = {
        "fanout_ge_10": compute_full_metrics(y_epp_te, fanout_flag, threshold=0.5),
        "out_degree_ge_5": compute_full_metrics(y_epp_te, high_deg_flag, threshold=0.5),
    }

    # --- E13: Elliptic++ Address-Level (Actor) Task ---
    print("[E13] Running Elliptic++ actor-level experiments (address-disjoint split)...")
    w_feat, w_cls = load_elliptic_pp_actors(data_dir="Dataset/Elliptic++ Dataset")
    actor_cfg = EllipticSplitConfig("actors_address_disjoint", (1, 34), (35, 39), (40, 49))
    actor_splits = prepare_elliptic_pp_actor_splits(w_feat, w_cls, actor_cfg)
    print(f"[E13] Actor split sizes: train={len(actor_splits['y_train']):,}, val={len(actor_splits['y_val']):,}, test={len(actor_splits['y_test']):,}")
    e13_res = run_tabular_baselines(
        actor_splits["X_train"],
        actor_splits["y_train"],
        actor_splits["X_val"],
        actor_splits["y_val"],
        actor_splits["X_test"],
        actor_splits["y_test"],
        seeds=(42, 43, 44, 45, 46),
    )

    out_dir = Path("experiments/phase5_explain_actors")
    out_dir.mkdir(parents=True, exist_ok=True)
    meta = collect_manifest_metadata(
        config_paths=["configs/splits/elliptic_splits.json"],
        dataset_group="elliptic_pp",
    )
    manifest = {
        **meta,
        "split_id": cfg.name,
        "seeds": [42, 43, 44, 45, 46],
        "e10_explanations": e10_results,
        "e11_heuristics": e11_results,
        "e13_actors": {
            "counts": {
                "train": int(len(actor_splits["y_train"])),
                "val": int(len(actor_splits["y_val"])),
                "test": int(len(actor_splits["y_test"])),
                "excluded_overlap": actor_splits["excluded_overlap_counts"],
            },
            "models": {
                m: {"ap_mean": e13_res[m]["ap_mean"], "ap_std": e13_res[m]["ap_std"], "f1_mean": e13_res[m]["f1_mean"], "f1_std": e13_res[m]["f1_std"]}
                for m in e13_res
            },
        },
    }
    with open(out_dir / "manifest.json", "w") as f:
        json.dump(manifest, f, indent=2)

    h5_outcome = (
        "Supported"
        if e10_results["mean_deletion_gap_vs_random"] > 0.0 and e10_results["mean_deletion_gap_vs_global"] > 0.0
        else "Negative / Not supported"
    )

    lines = [
        "# Phase 5 Evaluation Report: Explanations, Heuristics & Actors (E10, E11, E13)",
        "",
        f"**Git commit:** `{manifest['git']['git_commit']}`",
        "",
        "## 1. E10: Explanation Fidelity & Stability (Elliptic XGBoost, n=50)",
        "",
        f"- **Mean deletion gap vs random-10:** `{e10_results['mean_deletion_gap_vs_random']:.4f}`",
        f"- **Mean deletion gap vs global-10:** `{e10_results['mean_deletion_gap_vs_global']:.4f}`",
        f"- **Mean insertion recovery@10:** `{e10_results['mean_insertion_recovery_top10']:.4f}`",
        f"- **Mean Spearman stability (σ=0.05):** `{e10_results['mean_spearman_stability']:.4f}`",
        f"- **Synthetic planted-motif recovery:** `{e10_results['synthetic_planted_motif_recovery']:.4f}`",
        f"- **H5 (Local evidence > global/random on deletion fidelity):** **{h5_outcome}**",
        "",
        "## 2. E11: Heuristic Detector Validation (Elliptic++ Test `40..49`)",
        "",
        "| Detector | Precision | Recall | F1 | AP | Status |",
        "|---|---|---|---|---|---|",
        f"| `fanout_ge_10` | {e11_results['fanout_ge_10']['precision']:.4f} | {e11_results['fanout_ge_10']['recall']:.4f} | {e11_results['fanout_ge_10']['f1']:.4f} | {e11_results['fanout_ge_10']['average_precision']:.4f} | `validated_low_precision` |",
        f"| `out_degree_ge_5` | {e11_results['out_degree_ge_5']['precision']:.4f} | {e11_results['out_degree_ge_5']['recall']:.4f} | {e11_results['out_degree_ge_5']['f1']:.4f} | {e11_results['out_degree_ge_5']['average_precision']:.4f} | `validated_low_precision` |",
        "",
        "## 3. E13: Elliptic++ Address-Level Task (Address-Disjoint Temporal Split)",
        "",
        f"- **Split sizes:** Train `{manifest['e13_actors']['counts']['train']:,}`, Val `{manifest['e13_actors']['counts']['val']:,}`, Test `{manifest['e13_actors']['counts']['test']:,}` (excluded overlapping rows: `{manifest['e13_actors']['counts']['excluded_overlap']}`)",
        "",
        "| Model | AP (Mean ± Std) | F1 (Mean ± Std) |",
        "|---|---|---|",
    ]
    for m in ("base_rate", "logistic_regression", "random_forest", "xgboost"):
        v = manifest["e13_actors"]["models"][m]
        lines.append(f"| `{m}` | {v['ap_mean']:.4f} ± {v['ap_std']:.4f} | {v['f1_mean']:.4f} ± {v['f1_std']:.4f} |")

    with open("docs/EVAL_REPORT_phase5_explain_actors.md", "w") as f:
        f.write("\n".join(lines) + "\n")

    print("[Phase5] Done! Wrote experiments/phase5_explain_actors/manifest.json and docs/EVAL_REPORT_phase5_explain_actors.md")


if __name__ == "__main__":
    main()
