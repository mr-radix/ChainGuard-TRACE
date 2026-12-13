"""Generate web/src/generated/claimsData.json directly from clean-HEAD experiment manifests."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def _round(val: Any, digits: int = 4) -> float | None:
    if val is None:
        return None
    return round(float(val), digits)


def build_claims_data() -> dict[str, Any]:
    p2 = json.loads(Path("experiments/phase2_baselines/manifest.json").read_text(encoding="utf-8"))
    p3 = json.loads(Path("experiments/phase3_graph_temporal/manifest.json").read_text(encoding="utf-8"))
    p4 = json.loads(Path("experiments/phase4_reliability/manifest.json").read_text(encoding="utf-8"))
    p5 = json.loads(Path("experiments/phase5_explain_actors/manifest.json").read_text(encoding="utf-8"))
    p6 = json.loads(Path("experiments/phase6_reporting/manifest.json").read_text(encoding="utf-8"))
    p7 = json.loads(Path("experiments/phase7_robustness/manifest.json").read_text(encoding="utf-8"))

    per_step_xgb = p2["e5_shift_analysis"]["xgboost"]["per_step"]
    per_step_series = [
        {
            "step": int(step),
            "ap": _round(vals.get("average_precision")),
            "f1": _round(vals.get("f1")),
            "base_rate": _round(vals.get("base_rate")),
            "sample_count": int(vals.get("sample_count", 0)),
            "drift_score": _round(p4["e8_abstention_drift"]["per_step"].get(str(step), {}).get("drift_score")),
            "score_psi": _round(p4["e8_abstention_drift"]["per_step"].get(str(step), {}).get("score_psi")),
        }
        for step, vals in sorted(per_step_xgb.items(), key=lambda kv: int(kv[0]))
    ]

    xgb_ci = p2["e5_shift_analysis"]["xgboost"]["bootstrap_ci"]["average_precision"]

    cards = [
        {
            "id": "xgb_engineered_e2",
            "title": "XGBoost (Engineered Features)",
            "role": "Primary Tabular Benchmark",
            "metric_name": "Average Precision (AP)",
            "value": _round(p2["e2_engineered"]["xgboost"]["ap_mean"]),
            "f1": _round(p2["e2_engineered"]["xgboost"]["f1_mean"]),
            "ci_95": [_round(xgb_ci["ci_low"]), _round(xgb_ci["ci_high"])],
            "base_rate": 0.0569,
            "seeds": 5,
            "evaluation_period": "Elliptic Test Steps 40..49 (2016-01 to 2017-10)",
            "split": "Fixed chronological split with feature-level leakage caveats (Train 1..34, Val 35..39, Test 40..49)",
            "operating_point": "Validation-tuned F1 threshold",
            "what_it_does_not_mean": "Does not generalize past step-43 shift (AP 0.0387 on 43..49) or to live 2026 Bitcoin transactions.",
        },
        {
            "id": "rf_engineered_e2",
            "title": "Random Forest (Engineered Features)",
            "role": "Tabular Baseline",
            "metric_name": "Average Precision (AP)",
            "value": _round(p2["e2_engineered"]["random_forest"]["ap_mean"]),
            "std": _round(p2["e2_engineered"]["random_forest"]["ap_std"]),
            "f1": _round(p2["e2_engineered"]["random_forest"]["f1_mean"]),
            "ci_95": None,
            "base_rate": 0.0569,
            "seeds": 5,
            "evaluation_period": "Elliptic Test Steps 40..49",
            "split": "Fixed chronological split with feature-level leakage caveats",
            "operating_point": "Validation-tuned F1 threshold",
            "what_it_does_not_mean": "Historical benchmark only; collapses after step 43 (AP 0.0488).",
        },
        {
            "id": "graphsage_e3",
            "title": "GraphSAGE (2-Layer Both Directions)",
            "role": "Lower-Performing Graph Comparison (H1 Negative)",
            "metric_name": "Average Precision (AP)",
            "value": _round(p3["e3_static_gnn"]["graphsage_2layer_both"]["ap_mean"]),
            "std": _round(p3["e3_static_gnn"]["graphsage_2layer_both"]["ap_std"]),
            "f1": _round(p3["e3_static_gnn"]["graphsage_2layer_both"]["f1_mean"]),
            "ci_95": None,
            "base_rate": 0.0569,
            "seeds": 5,
            "evaluation_period": "Elliptic Test Steps 40..49",
            "split": "Fixed chronological split with feature-level leakage caveats",
            "operating_point": "Validation-tuned F1 threshold",
            "what_it_does_not_mean": "Did not beat tuned tabular XGBoost (H1 negative); not served for live or uploaded graphs.",
        },
        {
            "id": "hybrid_e6",
            "title": "Hybrid Gated Model (Graph + Temporal)",
            "role": "Lower-Performing Temporal Comparison (H2 Not Supported)",
            "metric_name": "Average Precision (AP)",
            "value": _round(p3["e6_hybrid_ablations"]["hybrid_full"]["ap_mean"]),
            "std": _round(p3["e6_hybrid_ablations"]["hybrid_full"]["ap_std"]),
            "f1": _round(p3["e6_hybrid_ablations"]["hybrid_full"]["f1_mean"]),
            "ci_95": None,
            "base_rate": 0.0569,
            "seeds": 5,
            "evaluation_period": "Elliptic Test Steps 40..49 + Rolling w1..w4",
            "split": "Chronological & rolling-origin with feature-level leakage caveats",
            "operating_point": "Validation-tuned F1 threshold",
            "what_it_does_not_mean": "Beat static-no-temporal ablation outside 1-std on 0/4 rolling windows (H2 not supported).",
        },
        {
            "id": "platt_cal_e7",
            "title": "Platt-Calibrated XGBoost + State-Aware Fusion",
            "role": "Served Reliability Layer (E7 / E9)",
            "metric_name": "Expected Calibration Error (ECE)",
            "value": _round(p4["e7_calibration"]["platt"]["pooled_ece"]),
            "f1": _round(p4["e9_fusion"]["fused"]["f1"]),
            "ci_95": None,
            "base_rate": 0.0569,
            "seeds": 5,
            "evaluation_period": "Elliptic Test Steps 40..49",
            "split": "Calibrator fit on Validation 35..39 only",
            "operating_point": "Abstention thresholds: high >= 0.65, low <= 0.25",
            "what_it_does_not_mean": "Calibration degrades under post-shift regime (ECE 0.0294 on 43..49).",
        },
        {
            "id": "e11_heuristics",
            "title": "Fan-Out >= 10 Heuristic Rule (E11)",
            "role": "Negative Benchmark Result (Heuristics)",
            "metric_name": "Precision / Recall",
            "value": _round(p5["e11_heuristics"]["fanout_ge_10"]["precision"]),
            "recall": _round(p5["e11_heuristics"]["fanout_ge_10"]["recall"]),
            "f1": _round(p5["e11_heuristics"]["fanout_ge_10"]["f1"]),
            "ci_95": None,
            "base_rate": _round(p5["e11_heuristics"]["fanout_ge_10"]["base_rate"]),
            "seeds": 1,
            "evaluation_period": "Elliptic++ Test Steps 40..49 (n=11,184)",
            "split": "Fixed chronological test window",
            "operating_point": "out_degree >= 10",
            "what_it_does_not_mean": "Achieved 0.0000 precision and 0.0000 recall; heuristic match is descriptive only, never proof or verdict.",
        },
    ]

    return {
        "schema_version": "1.0.0",
        "generated_from_manifests": True,
        "live_model_status": {
            "enabled": False,
            "label": "Experimental live model: not enabled: no validated model for current chain data",
            "decision": "D-25 (Track L Path B deferred)",
        },
        "evaluation_cards": cards,
        "pre_post_shift": {
            "pre_shift_40_42_ap": _round(p2["e5_shift_analysis"]["xgboost"]["pre_shift_40_42"]["average_precision"]),
            "post_shift_43_49_ap": _round(p2["e5_shift_analysis"]["xgboost"]["post_shift_43_49"]["average_precision"]),
            "first_feature_drift_alert_step": p4["e8_abstention_drift"]["first_alert_step"],
            "first_score_psi_alert_step": p4["e8_abstention_drift"]["first_score_alert_step"],
        },
        "per_step_series": per_step_series,
        "negative_results": [
            {
                "id": "H1",
                "title": "Graph Neural Networks vs Tabular Baseline",
                "summary": f"Best static GNN (GraphSAGE AP { _round(p3['e3_static_gnn']['graphsage_2layer_both']['ap_mean']) }) did not beat tuned tabular XGBoost (AP { _round(p2['e2_engineered']['xgboost']['ap_mean']) }).",
            },
            {
                "id": "H2",
                "title": "Temporal Hybrid vs Static Graph",
                "summary": "Hybrid gated model beat static-no-temporal ablation outside 1-std on 0/4 rolling windows.",
            },
            {
                "id": "H3",
                "title": "Unsupervised Feature-Mean Drift Lead Time",
                "summary": "Feature-mean drift detector did not fire before the step-43 collapse (first_alert_step = None).",
            },
            {
                "id": "Engine_W",
                "title": "Engine W (BitcoinHeist 2016-2017)",
                "summary": "PR-AUC 0.0318 vs 0.0256 base rate (>96% false alarms); retired from serving (Decision D-1).",
            },
            {
                "id": "E11",
                "title": "Standalone Structural Heuristics",
                "summary": "fanout_ge_10 and out_degree_ge_5 measured 0.0000 precision and 0.0000 recall on Elliptic++ test steps 40..49.",
            },
        ],
        "reporting_e14": {
            "n_cases": p6["n_cases"],
            "s1_unsupported": _round(p6["settings"]["S1_unconstrained"]["unsupported_claim_rate"]),
            "s2_unsupported": _round(p6["settings"]["S2_retrieved_no_verifier"]["unsupported_claim_rate"]),
            "s3_unsupported": _round(p6["settings"]["S3_retrieved_plus_verifier"]["unsupported_claim_rate"]),
        },
        "robustness_e15": {
            "inference_ms_per_tx": p7["efficiency"]["inference_ms_per_tx"],
            "clean_ap": _round(p7["robustness"]["clean"]["average_precision"]),
            "missing_50pct_ap": _round(p7["robustness"]["missing_attrs_50pct"]["average_precision"]),
        },
    }


if __name__ == "__main__":
    out = Path("web/src/generated/claimsData.json")
    out.parent.mkdir(parents=True, exist_ok=True)
    data = build_claims_data()
    out.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    print(f"[generate_web_claims] Wrote {out}")
