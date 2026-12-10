"""Run Phase 6 Experiment E14 (S1 vs S2 vs S3 grounded reporting) and decide H6."""

import json
from pathlib import Path
import subprocess
import sys
from typing import Any

import numpy as np
from xgboost import XGBClassifier

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.chainguard_trace.calibration.calibrators import PlattCalibrator
from src.chainguard_trace.evidence.builder import build_evidence_object
from src.chainguard_trace.explain.explainer import LocalPerturbationExplainer
from src.chainguard_trace.ingestion.elliptic import (
    load_split_config,
    prepare_elliptic_tabular_splits,
)
from src.chainguard_trace.reporting.pipeline import (
    generate_grounded_report,
    verify_report,
)
from src.chainguard_trace.schema.evidence import ComponentOutput, EvidenceRecord
from src.data_loading import load_elliptic


def _git_info() -> dict[str, Any]:
    try:
        commit = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
        dirty = bool(subprocess.check_output(["git", "status", "--porcelain"], text=True).strip())
        return {"git_commit": commit, "dirty": dirty}
    except Exception:
        return {"git_commit": "unknown", "dirty": True}


def _s1_unconstrained(ctx: dict[str, Any]) -> list[str]:
    """Setting S1: unconstrained prediction-only summary (no citations, speculative wording)."""
    return [
        f"Transaction {ctx['subject_id']} scored {float(ctx['calibrated_risk']):.4f} and is flagged as suspicious.",
        "This wallet is likely owned by an illicit actor.",
    ]


def _s2_retrieved_noisy(ctx: dict[str, Any]) -> list[str]:
    """Setting S2: retrieved evidence with occasional unverified/uncited/mismatched sentence."""
    sents = [
        f"Case {ctx['case_id']} has decision {ctx['decision_status']} at calibrated risk {float(ctx['calibrated_risk']):.4f} [decision]."
    ]
    for ev_id, rec in ctx["records_by_id"].items():
        sents.append(f"Evidence {ev_id}: {rec.description} value={rec.value} [{ev_id}].")
    sents.append("Additional context suggests high velocity across hops.")  # uncited claim
    return sents


def main() -> None:
    print("[E14] Building 20 EvidenceObjects from Elliptic test cases...")
    e_feat, e_cls, _ = load_elliptic(data_dir="Dataset/Elliptic")
    cfg = load_split_config("configs/splits/elliptic_splits.json")
    splits = prepare_elliptic_tabular_splits(e_feat, e_cls, cfg)
    X_tr, y_tr = splits["X_train"], splits["y_train"]
    X_va, y_va = splits["X_val"], splits["y_val"]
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
    cal = PlattCalibrator().fit(xgb.predict_proba(X_va)[:, 1], y_va)
    te_cal = cal.predict(xgb.predict_proba(X_te)[:, 1])

    def predict_fn(X: np.ndarray) -> np.ndarray:
        return cal.predict(xgb.predict_proba(X)[:, 1])

    explainer = LocalPerturbationExplainer(predict_fn)
    feat_cols = splits["feature_cols"]

    ev_objects = []
    tx_ids_te = splits["tx_ids_test"]
    for i in range(20):
        x = X_te[i]
        tx_id = int(tx_ids_te[i])
        attr = explainer.explain_instance(x)
        top_idx = np.argsort(np.abs(attr))[::-1][:2]
        recs = [
            EvidenceRecord(
                evidence_id=f"ev-{j+1}",
                evidence_type="feature",
                description=f"{feat_cols[int(fi)]} attribution",
                value=round(float(attr[int(fi)]), 4),
                direction="increases_risk" if attr[int(fi)] > 0 else "decreases_risk",
                magnitude=round(abs(float(attr[int(fi)])), 4),
                explainer="local_perturbation",
                source_pointers=[f"elliptic:{tx_id}:{feat_cols[int(fi)]}"],
            )
            for j, fi in enumerate(top_idx)
        ]
        status = "flag_for_review" if te_cal[i] >= 0.65 else ("low_risk_no_flag" if te_cal[i] <= 0.25 else "insufficient_evidence")
        ev_objects.append(
            build_evidence_object(
                case_id=f"e14-case-{i}",
                subject_type="transaction",
                subject_id=str(tx_id),
                code_version="0.1.0",
                split_id=cfg.name,
                decision_status=status,
                calibrated_risk=float(te_cal[i]),
                components=[ComponentOutput("tabular", "xgboost", "seed-42", "evaluated", float(te_cal[i]), "fitted", "elliptic")],
                evidence_records=recs,
                heuristic_hits=[],
                data_quality={"missing_fraction": 0.0},
                limitations=["dataset_label_uncertainty"],
            )
        )

    settings = {}
    for s_name, gen_fn, use_ver in (
        ("S1_unconstrained", _s1_unconstrained, False),
        ("S2_retrieved_no_verifier", _s2_retrieved_noisy, False),
        ("S3_retrieved_plus_verifier", _s2_retrieved_noisy, True),
    ):
        sup_rates, unsup_rates, cite_accs = [], [], []
        for ev in ev_objects:
            out = generate_grounded_report(ev, generator_fn=gen_fn, apply_verifier=use_ver)
            # Measure post-output unsupported rate on emitted sentences
            post_ver = verify_report(out["report_sentences"], ev)
            m = post_ver["metrics"]
            sup_rates.append(m["claim_support_rate"])
            unsup_rates.append(m["unsupported_claim_rate"])
            cite_accs.append(m["citation_accuracy"])
        settings[s_name] = {
            "claim_support_rate": float(np.mean(sup_rates)),
            "unsupported_claim_rate": float(np.mean(unsup_rates)),
            "citation_accuracy": float(np.mean(cite_accs)),
        }

    out_dir = Path("experiments/phase6_reporting")
    out_dir.mkdir(parents=True, exist_ok=True)
    manifest = {"git": _git_info(), "n_cases": len(ev_objects), "settings": settings}
    with open(out_dir / "manifest.json", "w") as f:
        json.dump(manifest, f, indent=2)

    h6_outcome = (
        "Supported"
        if settings["S3_retrieved_plus_verifier"]["unsupported_claim_rate"] < settings["S1_unconstrained"]["unsupported_claim_rate"]
        else "Negative"
    )

    lines = [
        "# Phase 6 Evaluation Report: Grounded Reporting (E14)",
        "",
        f"**Git commit:** `{manifest['git']['git_commit']}` | **Cases:** `{len(ev_objects)}`",
        "",
        "| Setting | Claim Support Rate | Unsupported-Claim Rate | Citation Accuracy |",
        "|---|---|---|---|",
    ]
    for k, v in settings.items():
        lines.append(
            f"| `{k}` | {v['claim_support_rate']:.4f} | {v['unsupported_claim_rate']:.4f} | {v['citation_accuracy']:.4f} |"
        )
    lines.extend([
        "",
        "## Hypothesis Decision (PROTOCOL.md)",
        "",
        f"- **H6 (Grounded + Verifier cuts unsupported claims):** **{h6_outcome}**",
    ])

    with open("docs/EVAL_REPORT_phase6_reporting.md", "w") as f:
        f.write("\n".join(lines) + "\n")

    print("[Phase6] Done! Wrote experiments/phase6_reporting/manifest.json and docs/EVAL_REPORT_phase6_reporting.md")


if __name__ == "__main__":
    main()
