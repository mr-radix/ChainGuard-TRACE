"""Run Phase 4 Experiments (E7, E8, E9) on Elliptic and decide H3/H4."""

import json
import subprocess
import sys
from pathlib import Path
from typing import Any

import numpy as np
import torch
from sklearn.ensemble import RandomForestClassifier
from xgboost import XGBClassifier

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.chainguard_trace.calibration.calibrators import (
    IsotonicCalibrator,
    PlattCalibrator,
    TemperatureScaler,
)
from src.chainguard_trace.evaluation.manifest_utils import collect_manifest_metadata
from src.chainguard_trace.evaluation.metrics import (
    brier_score,
    compute_full_metrics,
    expected_calibration_error,
    selective_risk_coverage,
)
from src.chainguard_trace.fusion.stacking import StateAwareFusion
from src.chainguard_trace.ingestion.elliptic import (
    load_split_config,
    prepare_elliptic_tabular_splits,
)
from src.chainguard_trace.uncertainty.abstention import (
    AbstentionPolicy,
    FeatureDriftDetector,
    ScoreDriftDetector,
)
from src.data_loading import load_elliptic
from src.models.elliptic_gnn import EllipticGNNPipeline


def _git_info() -> dict[str, Any]:
    try:
        commit = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
        dirty = bool(subprocess.check_output(["git", "status", "--porcelain"], text=True).strip())
        return {"git_commit": commit, "dirty": dirty}
    except (subprocess.SubprocessError, OSError):
        return {"git_commit": "unknown", "dirty": True}


def main() -> None:
    with open("configs/reliability/policy.json", "r") as f:
        policy_cfg = json.load(f)

    print("[Phase4] Loading Elliptic dataset & fixed chronological split...")
    features_df, classes_df, edgelist_df = load_elliptic(data_dir="Dataset/Elliptic")
    cfg = load_split_config("configs/splits/elliptic_splits.json")
    splits = prepare_elliptic_tabular_splits(features_df, classes_df, cfg)

    X_tr, y_tr = splits["X_train"], splits["y_train"]
    X_va, y_va, steps_va = splits["X_val"], splits["y_val"], splits["steps_val"]
    X_te, y_te, steps_te = splits["X_test"], splits["y_test"], splits["steps_test"]

    neg, pos = int((y_tr == 0).sum()), int((y_tr == 1).sum())
    spw = float(neg / max(pos, 1))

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

    xgb_va, xgb_te = xgb.predict_proba(X_va)[:, 1], xgb.predict_proba(X_te)[:, 1]
    rf_va, rf_te = rf.predict_proba(X_va)[:, 1], rf.predict_proba(X_te)[:, 1]

    # Also train GraphSAGE component on GPU/CPU for multi-component fusion
    gnn_pipe = EllipticGNNPipeline(hidden_dim=64, lr=0.005, dropout=0.2, seed=42)
    gnn_data = gnn_pipe.prepare_data(features_df, classes_df, edgelist_df)
    gnn_pipe.train(gnn_data, epochs=30, verbose=False)
    assert gnn_pipe.model is not None
    gnn_pipe.model.eval()
    with torch.no_grad():
        logits = gnn_pipe.model(gnn_data["x"].to(gnn_pipe.device), gnn_data["edge_index"].to(gnn_pipe.device))
        all_gnn_probs = torch.sigmoid(logits).cpu().numpy()
    gnn_va = all_gnn_probs[gnn_data["val_mask"].numpy()]
    gnn_te = all_gnn_probs[gnn_data["test_mask"].numpy()]

    # E7: Calibration study on XGBoost
    print("[E7] Evaluating calibration methods...")
    calibrators = {
        "uncalibrated": None,
        "platt": PlattCalibrator().fit(xgb_va, y_va),
        "temperature": TemperatureScaler().fit(xgb_va, y_va),
        "isotonic": IsotonicCalibrator().fit(xgb_va, y_va),
    }
    e7_results: dict[str, Any] = {}
    pre_mask = steps_te <= 42
    post_mask = steps_te >= 43
    cal_te_probs: dict[str, np.ndarray] = {}
    for cname, cal in calibrators.items():
        probs = xgb_te if cal is None else cal.predict(xgb_te)
        cal_te_probs[cname] = probs
        e7_results[cname] = {
            "pooled_ece": expected_calibration_error(y_te, probs),
            "pooled_brier": brier_score(y_te, probs),
            "pre_shift_ece": expected_calibration_error(y_te[pre_mask], probs[pre_mask]),
            "pre_shift_brier": brier_score(y_te[pre_mask], probs[pre_mask]),
            "post_shift_ece": expected_calibration_error(y_te[post_mask], probs[post_mask]),
            "post_shift_brier": brier_score(y_te[post_mask], probs[post_mask]),
        }

    # E8: Drift detection & Abstention study
    print("[E8] Evaluating FeatureDriftDetector, ScoreDriftDetector (PSI), & AbstentionPolicy...")
    drift = FeatureDriftDetector(alert_multiplier=policy_cfg["drift"]["alert_multiplier"]).fit(X_tr, X_va, steps_va)
    score_drift = ScoreDriftDetector(psi_threshold=0.25).fit(calibrators["platt"].predict(xgb_va))
    per_step_drift: dict[int, dict[str, Any]] = {}
    first_alert_step: int | None = None
    first_score_alert_step: int | None = None
    for st in sorted(np.unique(steps_te)):
        sm = steps_te == st
        d_score = drift.score_step(X_te[sm])
        d_alert = drift.is_alert(X_te[sm])
        s_psi = score_drift.psi(cal_te_probs["platt"][sm])
        s_alert = score_drift.is_alert(cal_te_probs["platt"][sm])
        if d_alert and first_alert_step is None:
            first_alert_step = int(st)
        if s_alert and first_score_alert_step is None:
            first_score_alert_step = int(st)
        step_m = compute_full_metrics(y_te[sm], cal_te_probs["platt"][sm])
        per_step_drift[int(st)] = {
            "drift_score": d_score,
            "drift_alert": d_alert,
            "score_psi": s_psi,
            "score_drift_alert": s_alert,
            "ap": step_m["average_precision"],
            "f1": step_m["f1"],
        }

    val_false_alarms = sum(1 for st in np.unique(steps_va) if drift.is_alert(X_va[steps_va == st]))
    drift_alerts_per_sample = np.array([drift.is_alert(X_te[steps_te == st]) for st in steps_te], dtype=bool)

    policy = AbstentionPolicy(**policy_cfg["abstention"])
    # Compare selective risk with confidence+quality abstention (no drift mask) vs full policy (with drift mask)
    platt_te = cal_te_probs["platt"]
    conf_decisions = policy.decide_batch(platt_te)
    conf_abstain = np.array([d in ("insufficient_evidence", "unreliable_period") for d in conf_decisions], dtype=bool)
    full_decisions = policy.decide_batch(platt_te, drift_alerts=drift_alerts_per_sample)
    full_abstain = np.array([d in ("insufficient_evidence", "unreliable_period") for d in full_decisions], dtype=bool)

    # Risk-coverage curve over declared grid with time-block bootstrap 95% CIs (Amendment A3)
    def _rc_bootstrap(y_t: np.ndarray, y_p: np.ndarray, steps_arr: np.ndarray, abs_m: np.ndarray, n_boot: int = 500) -> dict[str, Any]:
        unique_s = np.unique(steps_arr)
        blocks = [np.where(steps_arr == s)[0] for s in unique_s]
        rng_b = np.random.default_rng(42)
        sel_vals, alw_vals = [], []
        for _ in range(n_boot):
            sampled = rng_b.integers(0, len(blocks), size=len(blocks))
            idx = np.concatenate([blocks[b] for b in sampled])
            res_b = selective_risk_coverage(y_t[idx], y_p[idx], abs_m[idx])
            if res_b["predicted_count"] > 0:
                sel_vals.append(res_b["selective_risk"])
            alw_vals.append(res_b["always_predict_risk"])
        base = selective_risk_coverage(y_t, y_p, abs_m)
        sel_arr = np.asarray(sel_vals or [base["selective_risk"]], dtype=float)
        alw_arr = np.asarray(alw_vals, dtype=float)
        return {
            **base,
            "selective_risk_ci95": [float(np.quantile(sel_arr, 0.025)), float(np.quantile(sel_arr, 0.975))],
            "always_risk_ci95": [float(np.quantile(alw_arr, 0.025)), float(np.quantile(alw_arr, 0.975))],
        }

    # Confidence ranking by |p - 0.5| over declared coverage grid
    conf_scores = np.abs(platt_te - 0.5)
    rc_grid = []
    for target_cov in (0.50, 0.60, 0.70, 0.80, 0.90, 0.95, 0.98):
        q_thresh = float(np.quantile(conf_scores, 1.0 - target_cov))
        abs_mask_g = conf_scores < q_thresh
        rc_entry = _rc_bootstrap(y_te, platt_te, steps_te, abs_mask_g)
        rc_entry["target_coverage"] = target_cov
        rc_grid.append(rc_entry)

    operating_rc = _rc_bootstrap(y_te, platt_te, steps_te, conf_abstain)

    e8_results = {
        "drift_threshold": drift.threshold_,
        "first_alert_step": first_alert_step,
        "first_score_alert_step": first_score_alert_step,
        "val_false_alarms": int(val_false_alarms),
        "per_step": per_step_drift,
        "confidence_only_abstention": operating_rc,
        "full_policy_abstention": _rc_bootstrap(y_te, platt_te, steps_te, full_abstain),
        "risk_coverage_curve": rc_grid,
    }

    # E9: State-aware Fusion with step-grouped out-of-fold validation calibration (prevents meta-overfitting)
    print("[E9] Evaluating StateAwareFusion...")
    def _oof_step_calibrate(probs_va: np.ndarray, y_v: np.ndarray, steps_v: np.ndarray) -> np.ndarray:
        oof = np.zeros_like(probs_va, dtype=float)
        for st in np.unique(steps_v):
            hold = steps_v == st
            fit_m = ~hold
            if len(np.unique(y_v[fit_m])) > 1:
                oof[hold] = PlattCalibrator().fit(probs_va[fit_m], y_v[fit_m]).predict(probs_va[hold])
            else:
                oof[hold] = probs_va[hold]
        return oof

    xgb_cal = PlattCalibrator().fit(xgb_va, y_va)
    rf_cal = PlattCalibrator().fit(rf_va, y_va)
    gnn_cal = PlattCalibrator().fit(gnn_va, y_va)

    val_comp = {
        "xgboost": _oof_step_calibrate(xgb_va, y_va, steps_va),
        "random_forest": _oof_step_calibrate(rf_va, y_va, steps_va),
        "graphsage": _oof_step_calibrate(gnn_va, y_va, steps_va),
    }
    te_comp = {"xgboost": xgb_cal.predict(xgb_te), "random_forest": rf_cal.predict(rf_te), "graphsage": gnn_cal.predict(gnn_te)}
    prov = {
        "xgboost": {"model_id": "xgboost", "version": "seed-42", "data_source": "elliptic", "evaluation_state": "evaluated"},
        "random_forest": {"model_id": "random_forest", "version": "seed-42", "data_source": "elliptic", "evaluation_state": "evaluated"},
        "graphsage": {"model_id": "graphsage", "version": "seed-42", "data_source": "elliptic", "evaluation_state": "evaluated"},
    }

    fusion = StateAwareFusion(max_disagreement=policy_cfg["abstention"]["max_component_disagreement"]).fit(val_comp, y_va)
    fused_out = fusion.predict(te_comp, provenance=prov)
    fused_probs = fused_out["fused_probs"]
    fused_metrics = compute_full_metrics(y_te, fused_probs)
    fused_metrics["conflict_rate"] = float(np.mean(fused_out["conflict_mask"]))
    fused_metrics["ece"] = expected_calibration_error(y_te, fused_probs)

    # Archive manifest & write report
    out_dir = Path("experiments/phase4_reliability")
    out_dir.mkdir(parents=True, exist_ok=True)
    meta = collect_manifest_metadata(
        config_paths=["configs/splits/elliptic_splits.json", "configs/reliability/policy.json"],
        dataset_group="elliptic",
    )
    manifest = {
        **meta,
        "split_id": cfg.name,
        "seeds": [42],
        "policy": policy_cfg,
        "e7_calibration": e7_results,
        "e8_abstention_drift": e8_results,
        "e9_fusion": {
            "fused": fused_metrics,
            "xgboost_cal": compute_full_metrics(y_te, te_comp["xgboost"]),
            "random_forest_cal": compute_full_metrics(y_te, te_comp["random_forest"]),
            "graphsage_cal": compute_full_metrics(y_te, te_comp["graphsage"]),
        },
    }
    with open(out_dir / "manifest.json", "w") as f:
        json.dump(manifest, f, indent=2)

    h3_outcome = (
        f"Supported (first drift alert at step {first_alert_step} <= collapse at step 43)"
        if first_alert_step is not None and first_alert_step <= 43
        else f"Negative / Lagged (first alert at step {first_alert_step})"
    )
    sr_full = e8_results["full_policy_abstention"]
    non_overlapping = sr_full["selective_risk_ci95"][1] < sr_full["always_risk_ci95"][0]
    h4_outcome = (
        f"Supported (non-overlapping 95% CIs: {sr_full['selective_risk_ci95']} < {sr_full['always_risk_ci95']})"
        if non_overlapping
        else f"Inconclusive (overlapping 95% CIs at operating coverage {sr_full['coverage']:.4f}: {sr_full['selective_risk_ci95']} vs {sr_full['always_risk_ci95']})"
    )

    lines = [
        "# Phase 4 Evaluation Report: Reliability Layer (E7, E8, E9)",
        "",
        f"**Git commit:** `{manifest['git']['git_commit']}`",
        "",
        "## 1. E7: Calibration Comparison (XGBoost on Elliptic Test `40..49`)",
        "",
        "| Method | Pooled ECE | Pooled Brier | Pre-Shift (`40..42`) ECE | Post-Shift (`43..49`) ECE |",
        "|---|---|---|---|---|",
    ]
    for cname, v in e7_results.items():
        lines.append(
            f"| `{cname}` | {v['pooled_ece']:.4f} | {v['pooled_brier']:.4f} | {v['pre_shift_ece']:.4f} | {v['post_shift_ece']:.4f} |"
        )

    lines.extend([
        "",
        "## 2. E8: Drift Detection & Selective Prediction",
        "",
        f"- **Drift Threshold (val max × {policy_cfg['drift']['alert_multiplier']}):** `{drift.threshold_:.4f}` (Val false alarms: `{val_false_alarms}`)",
        f"- **First Test Drift Alert Step:** `{first_alert_step}`",
        f"- **Confidence-Only Abstention:** coverage `{e8_results['confidence_only_abstention']['coverage']:.4f}`, selective risk `{e8_results['confidence_only_abstention']['selective_risk']:.4f}` vs always-predict risk `{e8_results['confidence_only_abstention']['always_predict_risk']:.4f}`",
        f"- **Full Policy (with Drift Alert) Abstention:** coverage `{sr_full['coverage']:.4f}`, selective risk `{sr_full['selective_risk']:.4f}` vs always-predict risk `{sr_full['always_predict_risk']:.4f}`",
        "",
        "| Step | Drift Score | Alert | Platt AP | Platt F1 |",
        "|---|---|---|---|---|",
    ])
    for st, sv in per_step_drift.items():
        lines.append(f"| {st} | {sv['drift_score']:.4f} | `{sv['drift_alert']}` | {sv['ap']:.4f} | {sv['f1']:.4f} |")

    lines.extend([
        "",
        "## 3. E9: State-Aware Fusion vs Single Calibrated Models",
        "",
        "| Model | AP | F1 | Brier | ECE |",
        "|---|---|---|---|---|",
        f"| `xgboost` (Platt) | {manifest['e9_fusion']['xgboost_cal']['average_precision']:.4f} | {manifest['e9_fusion']['xgboost_cal']['f1']:.4f} | {manifest['e9_fusion']['xgboost_cal']['brier_score']:.4f} | {manifest['e9_fusion']['xgboost_cal']['ece']:.4f} |",
        f"| `random_forest` (Platt) | {manifest['e9_fusion']['random_forest_cal']['average_precision']:.4f} | {manifest['e9_fusion']['random_forest_cal']['f1']:.4f} | {manifest['e9_fusion']['random_forest_cal']['brier_score']:.4f} | {manifest['e9_fusion']['random_forest_cal']['ece']:.4f} |",
        f"| `graphsage` (Platt) | {manifest['e9_fusion']['graphsage_cal']['average_precision']:.4f} | {manifest['e9_fusion']['graphsage_cal']['f1']:.4f} | {manifest['e9_fusion']['graphsage_cal']['brier_score']:.4f} | {manifest['e9_fusion']['graphsage_cal']['ece']:.4f} |",
        f"| `state_aware_fusion` | {fused_metrics['average_precision']:.4f} | {fused_metrics['f1']:.4f} | {fused_metrics['brier_score']:.4f} | {fused_metrics['ece']:.4f} |",
        "",
        f"- **Component Conflict Rate (`disagreement > {policy_cfg['abstention']['max_component_disagreement']}`):** `{fused_metrics['conflict_rate']:.4f}`",
        "",
        "## 4. Pre-Registered Hypothesis Decisions (PROTOCOL.md)",
        "",
        f"- **H3 (Drift precedes collapse):** **{h3_outcome}**",
        f"- **H4 (Abstention lowers selective risk):** **{h4_outcome}**",
    ])

    with open("docs/EVAL_REPORT_phase4_reliability.md", "w") as f:
        f.write("\n".join(lines) + "\n")

    print("[Phase4] Done! Wrote experiments/phase4_reliability/manifest.json and docs/EVAL_REPORT_phase4_reliability.md")


if __name__ == "__main__":
    main()
