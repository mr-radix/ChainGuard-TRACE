"""Phase 8 (v2): Early-warning drift, temporal calibration diagnostics, shift abstention, and 93-local vs 165-full check."""

from __future__ import annotations

import json
from pathlib import Path
import sys

import numpy as np
import pandas as pd
from scipy.stats import ks_2samp, wasserstein_distance
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, brier_score_loss
import xgboost as xgb

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.data_loading import load_elliptic
from src.chainguard_trace.calibration.calibrators import (
    IsotonicCalibrator,
    PlattCalibrator,
    TemperatureScaler,
)
from src.chainguard_trace.evaluation.metrics import expected_calibration_error
from src.chainguard_trace.ingestion.elliptic import (
    load_split_config,
    prepare_elliptic_tabular_splits,
)
from src.chainguard_trace.uncertainty.abstention import (
    AbstentionPolicy,
    FeatureDriftDetector,
    ScoreDriftDetector,
)


def _calibration_slope_intercept(probs: np.ndarray, labels: np.ndarray) -> dict[str, float]:
    """Fit logistic recalibration logit(y) ~ intercept + slope * logit(p)."""
    p = np.clip(np.asarray(probs, dtype=float), 1e-6, 1.0 - 1e-6)
    logits = np.log(p / (1.0 - p)).reshape(-1, 1)
    y = np.asarray(labels, dtype=int)
    if len(np.unique(y)) < 2:
        return {"intercept": float("nan"), "slope": float("nan")}
    lr = LogisticRegression(C=1e6, solver="lbfgs", max_iter=1000)
    lr.fit(logits, y)
    return {"intercept": float(lr.intercept_[0]), "slope": float(lr.coef_[0][0])}


def _reliability_bins(probs: np.ndarray, labels: np.ndarray, n_bins: int = 10) -> list[dict[str, float | int]]:
    """Compute 10-bin reliability diagram statistics."""
    p = np.clip(np.asarray(probs, dtype=float), 0.0, 1.0)
    y = np.asarray(labels, dtype=float)
    edges = np.linspace(0.0, 1.0, n_bins + 1)
    bins = []
    for i in range(n_bins):
        lo, hi = float(edges[i]), float(edges[i + 1])
        if i == n_bins - 1:
            mask = (p >= lo) & (p <= hi)
        else:
            mask = (p >= lo) & (p < hi)
        cnt = int(np.sum(mask))
        bins.append({
            "bin_low": lo,
            "bin_high": hi,
            "count": cnt,
            "mean_pred": float(np.mean(p[mask])) if cnt > 0 else float("nan"),
            "frac_pos": float(np.mean(y[mask])) if cnt > 0 else float("nan"),
        })
    return bins


def _eval_calibration_block(probs: np.ndarray, labels: np.ndarray) -> dict[str, object]:
    si = _calibration_slope_intercept(probs, labels)
    return {
        "ece": float(expected_calibration_error(labels, probs, n_bins=10)),
        "brier": float(brier_score_loss(labels, np.clip(probs, 0.0, 1.0))),
        "intercept": si["intercept"],
        "slope": si["slope"],
        "bins": _reliability_bins(probs, labels, n_bins=10),
    }


def _eval_abstention_slice(
    probs: np.ndarray,
    labels: np.ndarray,
    policy: AbstentionPolicy,
    drift_flags: np.ndarray | None = None,
) -> dict[str, float | int]:
    preds = (probs >= 0.5).astype(int)
    n = len(labels)
    keep = np.zeros(n, dtype=bool)
    for i in range(n):
        is_drift = bool(drift_flags[i]) if drift_flags is not None else False
        decision = policy.decide_one(float(probs[i]), missing_fraction=0.0, drift_alert=is_drift)
        keep[i] = decision in ("flag_for_review", "low_risk_no_flag")
    cov = float(np.mean(keep))
    always_risk = float(np.mean(preds != labels))
    sel_risk = float(np.mean(preds[keep] != labels[keep])) if np.any(keep) else 0.0
    return {
        "sample_count": int(n),
        "predicted_count": int(np.sum(keep)),
        "coverage": cov,
        "selective_risk": sel_risk,
        "always_predict_risk": always_risk,
    }


def main() -> None:
    features_df, classes_df, _ = load_elliptic(
        str(ROOT / "Dataset/Elliptic"), allow_synthetic=False
    )

    split_cfg = load_split_config(str(ROOT / "configs/splits/elliptic_splits.json"))
    splits = prepare_elliptic_tabular_splits(
        features_df, classes_df, split_cfg, allow_demo_data=False, preserve_nan=True
    )

    X_train, y_train, s_train = splits["X_train"], splits["y_train"], splits["steps_train"]
    X_val, y_val, s_val = splits["X_val"], splits["y_val"], splits["steps_val"]
    X_test, y_test, s_test = splits["X_test"], splits["y_test"], splits["steps_test"]

    # Base XGBoost matching phase4_reliability
    model = xgb.XGBClassifier(
        n_estimators=100,
        max_depth=6,
        learning_rate=0.08,
        eval_metric="logloss",
        random_state=42,
        n_jobs=4,
    )
    model.fit(X_train, y_train)

    val_raw = model.predict_proba(X_val)[:, 1]
    test_raw = model.predict_proba(X_test)[:, 1]

    # 1. Early-Warning Drift Indicators (35..49)
    feat_det = FeatureDriftDetector(alert_multiplier=1.25).fit(X_train, X_val, s_val)
    score_det = ScoreDriftDetector(n_bins=10, psi_threshold=0.25).fit(val_raw)

    val_ks_max = []
    val_wass_mean = []
    for s in np.unique(s_val):
        Xs = X_val[s_val == s]
        ks_vals = [float(ks_2samp(X_train[:, j], Xs[:, j]).statistic) for j in range(X_train.shape[1])]
        w_vals = [float(wasserstein_distance(X_train[:, j], Xs[:, j])) for j in range(X_train.shape[1])]
        val_ks_max.append(max(ks_vals))
        val_wass_mean.append(float(np.mean(w_vals)))

    ks_thresh = float(max(val_ks_max) * 1.25)
    wass_thresh = float(max(val_wass_mean) * 1.25)

    drift_per_step: dict[str, dict[str, float | bool]] = {}
    for s in sorted(int(x) for x in np.unique(s_test)):
        mask = s_test == s
        Xs = X_test[mask]
        ps = test_raw[mask]
        l2_score = feat_det.score_step(Xs)
        psi_score = score_det.psi(ps)
        ks_max = max(float(ks_2samp(X_train[:, j], Xs[:, j]).statistic) for j in range(X_train.shape[1]))
        wass_mean = float(np.mean([wasserstein_distance(X_train[:, j], Xs[:, j]) for j in range(X_train.shape[1])]))
        drift_per_step[str(s)] = {
            "l2_mean_drift": l2_score,
            "l2_alert": bool(l2_score > feat_det.threshold_),
            "score_psi": psi_score,
            "psi_alert": bool(psi_score > 0.25),
            "ks_max": ks_max,
            "ks_alert": bool(ks_max > ks_thresh),
            "wasserstein_mean": wass_mean,
            "wasserstein_alert": bool(wass_mean > wass_thresh),
        }

    def _first_alert(key: str) -> int | None:
        for s in sorted(int(k) for k in drift_per_step):
            if drift_per_step[str(s)][key]:
                return s
        return None

    early_warning_drift = {
        "thresholds": {
            "l2_mean_drift": float(feat_det.threshold_),
            "score_psi": 0.25,
            "ks_max": ks_thresh,
            "wasserstein_mean": wass_thresh,
        },
        "first_alerts": {
            "l2_mean_drift": _first_alert("l2_alert"),
            "score_psi": _first_alert("psi_alert"),
            "ks_max": _first_alert("ks_alert"),
            "wasserstein_mean": _first_alert("wasserstein_alert"),
        },
        "per_step": drift_per_step,
    }

    # 2. Temporal Calibration Diagnostics
    temp_cal = TemperatureScaler().fit(val_raw, y_val)
    platt_cal = PlattCalibrator().fit(val_raw, y_val)
    iso_cal = IsotonicCalibrator().fit(val_raw, y_val)

    cal_preds = {
        "uncalibrated": test_raw,
        "temperature": temp_cal.predict(test_raw),
        "platt": platt_cal.predict(test_raw),
        "isotonic": iso_cal.predict(test_raw),
    }
    pre_mask = s_test <= 42
    post_mask = s_test >= 43

    temporal_calibration: dict[str, dict[str, object]] = {}
    for name, p in cal_preds.items():
        temporal_calibration[name] = {
            "pooled_40_49": _eval_calibration_block(p, y_test),
            "pre_shift_40_42": _eval_calibration_block(p[pre_mask], y_test[pre_mask]),
            "post_shift_43_49": _eval_calibration_block(p[post_mask], y_test[post_mask]),
        }

    # 3. Abstention Under Distribution Shift (using Platt-calibrated probabilities)
    platt_test = cal_preds["platt"]
    policy = AbstentionPolicy(
        high_risk_threshold=0.65,
        low_risk_threshold=0.25,
        max_missing_fraction=0.20,
    )
    psi_step_alerts = np.array([bool(drift_per_step[str(int(st))]["psi_alert"]) for st in s_test])

    abstention_under_shift = {
        "confidence_only": {
            "pooled_40_49": _eval_abstention_slice(platt_test, y_test, policy, drift_flags=None),
            "pre_shift_40_42": _eval_abstention_slice(platt_test[pre_mask], y_test[pre_mask], policy, drift_flags=None),
            "post_shift_43_49": _eval_abstention_slice(platt_test[post_mask], y_test[post_mask], policy, drift_flags=None),
        },
        "confidence_plus_psi_drift": {
            "pooled_40_49": _eval_abstention_slice(platt_test, y_test, policy, drift_flags=psi_step_alerts),
            "pre_shift_40_42": _eval_abstention_slice(platt_test[pre_mask], y_test[pre_mask], policy, drift_flags=psi_step_alerts[pre_mask]),
            "post_shift_43_49": _eval_abstention_slice(platt_test[post_mask], y_test[post_mask], policy, drift_flags=psi_step_alerts[post_mask]),
        },
    }

    # 4. Local-Only (first 93 features) vs Full (165 features) Comparison
    # Note: Even the 93 local features retain upstream block-575,059 address aggregates per Safar et al.
    xgb_local = xgb.XGBClassifier(
        n_estimators=100,
        max_depth=6,
        learning_rate=0.08,
        eval_metric="logloss",
        random_state=42,
        n_jobs=4,
    )
    xgb_local.fit(X_train[:, :93], y_train)
    local_raw = xgb_local.predict_proba(X_test[:, :93])[:, 1]

    lr_full = LogisticRegression(max_iter=1000, random_state=42).fit(X_train, y_train)
    lr_local = LogisticRegression(max_iter=1000, random_state=42).fit(X_train[:, :93], y_train)

    local_only_comparison = {
        "caveat": "Elliptic local 93 features still retain upstream block-575,059 address aggregates; this isolates 1-hop neighborhood aggregation (72 features) only.",
        "xgboost_full_165": {
            "pooled_ap": float(average_precision_score(y_test, test_raw)),
            "pre_shift_ap": float(average_precision_score(y_test[pre_mask], test_raw[pre_mask])),
            "post_shift_ap": float(average_precision_score(y_test[post_mask], test_raw[post_mask])),
        },
        "xgboost_local_93": {
            "pooled_ap": float(average_precision_score(y_test, local_raw)),
            "pre_shift_ap": float(average_precision_score(y_test[pre_mask], local_raw[pre_mask])),
            "post_shift_ap": float(average_precision_score(y_test[post_mask], local_raw[post_mask])),
        },
        "logreg_full_165": {
            "pooled_ap": float(average_precision_score(y_test, lr_full.predict_proba(X_test)[:, 1])),
        },
        "logreg_local_93": {
            "pooled_ap": float(average_precision_score(y_test, lr_local.predict_proba(X_test[:, :93])[:, 1])),
        },
    }

    out = {
        "experiment": "phase8_v2_experiments",
        "early_warning_drift": early_warning_drift,
        "temporal_calibration": temporal_calibration,
        "abstention_under_shift": abstention_under_shift,
        "local_only_comparison": local_only_comparison,
    }

    out_path = ROOT / "experiments/phase8_v2_experiments/manifest.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with out_path.open("w", encoding="utf-8") as f:
        json.dump(out, f, indent=2)
    print(f"Wrote {out_path}")


if __name__ == "__main__":
    main()
