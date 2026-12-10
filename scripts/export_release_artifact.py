"""Export validated ChainGuard-TRACE champion artifact & SHA-256 allowlist to artifacts/release/."""

import hashlib
import json
import subprocess
import sys
from pathlib import Path
from typing import Any

import numpy as np
from xgboost import XGBClassifier

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from api.artifact_loader import sha256_file
from src.chainguard_trace.calibration.calibrators import PlattCalibrator
from src.chainguard_trace.evaluation.metrics import compute_full_metrics
from src.chainguard_trace.ingestion.elliptic import (
    load_split_config,
    prepare_elliptic_tabular_splits,
)
from src.chainguard_trace.uncertainty.abstention import (
    FeatureDriftDetector,
    ScoreDriftDetector,
)
from src.data_loading import load_elliptic


def _git_info() -> dict[str, Any]:
    try:
        commit = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
        dirty = bool(subprocess.check_output(["git", "status", "--porcelain"], text=True).strip())
        return {"git_commit": commit, "dirty": dirty}
    except (subprocess.SubprocessError, OSError):
        return {"git_commit": "unknown", "dirty": True}


def export_release(
    out_dir: str | Path = "artifacts/release",
    data_dir: str = "Dataset/Elliptic",
    seed: int = 42,
) -> dict[str, Any]:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)

    split_cfg_path = Path("configs/splits/elliptic_splits.json")
    policy_cfg_path = Path("configs/reliability/policy.json")
    manifest_cfg_path = Path("configs/data/dataset_manifest.json")

    cfg = load_split_config(str(split_cfg_path))
    policy_cfg = json.loads(policy_cfg_path.read_text(encoding="utf-8"))
    ds_manifest = json.loads(manifest_cfg_path.read_text(encoding="utf-8"))

    e_feat, e_cls, _ = load_elliptic(data_dir=data_dir)
    splits = prepare_elliptic_tabular_splits(e_feat, e_cls, cfg)

    X_tr, y_tr = splits["X_train"], splits["y_train"]
    X_va, y_va, steps_va = splits["X_val"], splits["y_val"], splits["steps_val"]
    X_te, y_te = splits["X_test"], splits["y_test"]

    spw = float((y_tr == 0).sum() / max((y_tr == 1).sum(), 1))
    xgb = XGBClassifier(
        n_estimators=100,
        max_depth=6,
        learning_rate=0.08,
        scale_pos_weight=spw,
        random_state=seed,
        n_jobs=-1,
        eval_metric="logloss",
    ).fit(X_tr, y_tr)

    cal = PlattCalibrator().fit(xgb.predict_proba(X_va)[:, 1], y_va)
    drift = FeatureDriftDetector(alert_multiplier=policy_cfg["drift"]["alert_multiplier"]).fit(
        X_tr, X_va, steps_va
    )

    val_cal = cal.predict(xgb.predict_proba(X_va)[:, 1])
    score_drift = ScoreDriftDetector(psi_threshold=0.25).fit(val_cal)
    te_cal = cal.predict(xgb.predict_proba(X_te)[:, 1])

    xgb_path = out / "champion_xgb.json"
    xgb.save_model(str(xgb_path))

    prep = splits["preprocessor"]
    cfg_hash = hashlib.sha256(
        (split_cfg_path.read_text() + policy_cfg_path.read_text()).encode("utf-8")
    ).hexdigest()

    metadata = {
        "schema_version": "1.0.0",
        "model_id": "elliptic_xgb_platt_champion",
        "version": f"seed-{seed}",
        "data_source": "elliptic",
        "evaluation_state": "evaluated",
        "calibration_status": "fitted",
        "validation_period": f"steps_{cfg.val_steps[0]}_{cfg.val_steps[1]}",
        "split_id": cfg.name,
        "seed": seed,
        "feature_cols": splits["feature_cols"],
        "preprocessor": {
            "mean": prep.mean_.tolist(),
            "std": prep.std_.tolist(),
        },
        "platt_calibrator": {
            "coef": float(cal._lr.coef_[0][0]),
            "intercept": float(cal._lr.intercept_[0]),
        },
        "drift_detector": {
            "alert_multiplier": float(drift.alert_multiplier),
            "threshold": float(drift.threshold_ or 1.0),
            "train_mean": drift.train_mean_.tolist() if drift.train_mean_ is not None else [],
            "train_std": drift.train_std_.tolist() if drift.train_std_ is not None else [],
        },
        "score_drift_detector": {
            "psi_threshold": float(score_drift.psi_threshold),
            "bin_edges": score_drift.bin_edges_.tolist() if score_drift.bin_edges_ is not None else [],
            "ref_dist": score_drift.ref_dist_.tolist() if score_drift.ref_dist_ is not None else [],
        },
        "policy": policy_cfg,
        "metrics": {
            "validation": compute_full_metrics(y_va, val_cal),
            "test": compute_full_metrics(y_te, te_cal),
        },
        "manifest": {
            **_git_info(),
            "config_hash": cfg_hash,
            "dataset_hashes": {
                item["path"]: item["sha256"] for item in ds_manifest.get("elliptic", [])
            },
        },
    }
    meta_path = out / "champion_metadata.json"
    meta_path.write_text(json.dumps(metadata, indent=2), encoding="utf-8")

    # Export compact NPZ feature index for fast txId lookup in API
    feat_cols = splits["feature_cols"]
    index_path = out / "elliptic_feature_index.npz"
    np.savez_compressed(
        index_path,
        tx_ids=e_feat["txId"].to_numpy(dtype=np.int64),
        time_steps=e_feat["time_step"].to_numpy(dtype=np.int16),
        X_raw=e_feat[feat_cols].to_numpy(dtype=np.float32),
    )

    allowlist = {
        "schema_version": "1.0.0",
        "sha256_allowlist": {
            "champion_xgb": sha256_file(str(xgb_path)),
            "champion_metadata": sha256_file(str(meta_path)),
        },
        "files": {
            "champion_xgb": str(xgb_path),
            "champion_metadata": str(meta_path),
            "feature_index": str(index_path),
        },
    }
    allowlist_path = out / "allowlist.json"
    allowlist_path.write_text(json.dumps(allowlist, indent=2), encoding="utf-8")
    print(f"[export_release] Exported champion artifact & allowlist to {out}")
    return allowlist


if __name__ == "__main__":
    export_release()
