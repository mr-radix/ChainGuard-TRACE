"""Run Phase 7 Experiment E15: Efficiency & Robustness under missing/incomplete evidence."""

import json
from pathlib import Path
import subprocess
import sys
import time
from typing import Any

import numpy as np
from xgboost import XGBClassifier

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.chainguard_trace.evaluation.metrics import compute_full_metrics
from src.chainguard_trace.ingestion.elliptic import (
    load_split_config,
    prepare_elliptic_tabular_splits,
)
from src.data_loading import load_elliptic


def _git_info() -> dict[str, Any]:
    try:
        commit = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
        dirty = bool(subprocess.check_output(["git", "status", "--porcelain"], text=True).strip())
        return {"git_commit": commit, "dirty": dirty}
    except Exception:
        return {"git_commit": "unknown", "dirty": True}


def main() -> None:
    print("[E15] Loading Elliptic dataset...")
    e_feat, e_cls, _ = load_elliptic(data_dir="Dataset/Elliptic")
    cfg = load_split_config("configs/splits/elliptic_splits.json")
    splits = prepare_elliptic_tabular_splits(e_feat, e_cls, cfg)
    X_tr, y_tr = splits["X_train"], splits["y_train"]
    X_te, y_te = splits["X_test"], splits["y_test"]

    spw = float((y_tr == 0).sum() / max((y_tr == 1).sum(), 1))
    t0 = time.time()
    xgb = XGBClassifier(
        n_estimators=100,
        max_depth=6,
        learning_rate=0.08,
        scale_pos_weight=spw,
        random_state=42,
        n_jobs=-1,
        eval_metric="logloss",
    ).fit(X_tr, y_tr)
    train_s = time.time() - t0

    t1 = time.time()
    probs_clean = xgb.predict_proba(X_te)[:, 1]
    inf_ms_per_tx = ((time.time() - t1) / max(len(X_te), 1)) * 1000.0

    scenarios: dict[str, Any] = {
        "clean": compute_full_metrics(y_te, probs_clean),
    }

    # Missing node attributes (masking random fraction of features to 0.0)
    rng = np.random.default_rng(42)
    for frac in (0.10, 0.30, 0.50):
        X_m = X_te.copy()
        mask = rng.random(X_m.shape) < frac
        X_m[mask] = 0.0
        probs_m = xgb.predict_proba(X_m)[:, 1]
        scenarios[f"missing_attrs_{int(frac*100)}pct"] = compute_full_metrics(y_te, probs_m)

    # Incomplete neighborhood: zero out Elliptic's 72 aggregated neighbor features (indices 93..164)
    X_no_neigh = X_te.copy()
    X_no_neigh[:, 93:165] = 0.0
    scenarios["incomplete_neighborhood_zeroed"] = compute_full_metrics(y_te, xgb.predict_proba(X_no_neigh)[:, 1])

    out_dir = Path("experiments/phase7_robustness")
    out_dir.mkdir(parents=True, exist_ok=True)
    manifest = {
        "git": _git_info(),
        "efficiency": {"train_seconds": round(train_s, 3), "inference_ms_per_tx": round(inf_ms_per_tx, 5), "test_count": int(len(X_te))},
        "robustness": scenarios,
    }
    with open(out_dir / "manifest.json", "w") as f:
        json.dump(manifest, f, indent=2)

    lines = [
        "# Phase 7 Evaluation Report: Efficiency & Robustness (E15)",
        "",
        f"**Git commit:** `{manifest['git']['git_commit']}`",
        f"- **Train time:** `{train_s:.3f}s` | **Batch inference latency:** `{inf_ms_per_tx:.5f} ms/tx` (`n={len(X_te):,}`)",
        "",
        "| Scenario | AP | F1 | Brier |",
        "|---|---|---|---|",
    ]
    for k, v in scenarios.items():
        lines.append(f"| `{k}` | {v['average_precision']:.4f} | {v['f1']:.4f} | {v['brier_score']:.4f} |")

    with open("docs/EVAL_REPORT_phase7_robustness.md", "w") as f:
        f.write("\n".join(lines) + "\n")

    print("[Phase7] Done! Wrote experiments/phase7_robustness/manifest.json and docs/EVAL_REPORT_phase7_robustness.md")


if __name__ == "__main__":
    main()
