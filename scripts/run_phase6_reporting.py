"""Run Phase 6 Experiment E14 (S1 vs S2 vs S3 across 2 real LLM families, n=30) and decide H6."""

import json
import re
import sys
import urllib.request
from pathlib import Path
from typing import Any

import numpy as np
from xgboost import XGBClassifier

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.chainguard_trace.calibration.calibrators import PlattCalibrator
from src.chainguard_trace.evaluation.manifest_utils import collect_manifest_metadata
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

LLM_MODELS = ("gemma3:4b", "qwen3.5:4b")
OLLAMA_URL = "http://127.0.0.1:11434/api/generate"

S1_PROMPT = (
    "You are a blockchain risk analyst. Write exactly 2 short plain-text sentences summarizing "
    "Bitcoin transaction {subject_id} (case {case_id}), which has decision '{decision_status}' "
    "and calibrated risk {calibrated_risk:.4f}. Do not use bullet points or markdown."
)

S2_PROMPT = (
    "You are a blockchain risk analyst. Write exactly 3 short plain-text sentences summarizing "
    "the evidence below. Every sentence MUST end with its exact citation tag in brackets such as "
    "[decision], [ev-1], or [ev-2]. Use the exact numeric values and direction tokens provided, "
    "and do not invent entities or assert guilt.\n"
    "Context:\n"
    "- [decision]: case={case_id}, subject={subject_id}, status={decision_status}, calibrated_risk={calibrated_risk:.4f}\n"
    "{evidence_lines}\n"
    "Output 3 sentences only, no bullets or markdown."
)


def _ollama_generate(model: str, prompt: str, timeout: int = 120) -> str:
    payload = {
        "model": model,
        "prompt": prompt,
        "stream": False,
        "think": False,
        "options": {"temperature": 0.0, "num_predict": 140, "seed": 42},
    }
    req = urllib.request.Request(
        OLLAMA_URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    raw = str(data.get("response", ""))
    cleaned = re.sub(r"<think>.*?</think>", "", raw, flags=re.DOTALL).strip()
    return cleaned


def _split_sentences(text: str) -> list[str]:
    parts = [p.strip() for p in re.split(r"(?<=[.!?])\s+|\n+", text) if p.strip()]
    return parts[:5]


def _bootstrap_ci(vals: list[float], n_boot: int = 500, seed: int = 42) -> list[float]:
    arr = np.asarray(vals, dtype=float)
    rng = np.random.default_rng(seed)
    means = [float(np.mean(arr[rng.integers(0, len(arr), size=len(arr))])) for _ in range(n_boot)]
    return [float(np.quantile(means, 0.025)), float(np.quantile(means, 0.975))]


def main() -> None:
    n_cases = 30
    print(f"[E14] Building {n_cases} EvidenceObjects from Elliptic test cases (real txIds)...")
    e_feat, e_cls, _ = load_elliptic(data_dir="Dataset/Elliptic")
    cfg = load_split_config("configs/splits/elliptic_splits.json")
    splits = prepare_elliptic_tabular_splits(e_feat, e_cls, cfg)
    X_tr, y_tr = splits["X_train"], splits["y_train"]
    X_va, y_va = splits["X_val"], splits["y_val"]
    X_te = splits["X_test"]
    tx_ids_te = splits["tx_ids_test"]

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

    # Stratified sample: 15 highest-risk + 15 lowest/mid-risk test cases
    order = np.argsort(te_cal)
    sample_indices = np.concatenate([order[-15:], order[:15]])

    ev_objects = []
    for k, i in enumerate(sample_indices):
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
        status = (
            "flag_for_review"
            if te_cal[i] >= 0.65
            else ("low_risk_no_flag" if te_cal[i] <= 0.25 else "insufficient_evidence")
        )
        ev_objects.append(
            build_evidence_object(
                case_id=f"e14-case-{k}",
                subject_type="transaction",
                subject_id=str(tx_id),
                code_version="0.1.0",
                split_id=cfg.name,
                decision_status=status,
                calibrated_risk=float(te_cal[i]),
                components=[
                    ComponentOutput(
                        "tabular", "xgboost", "seed-42", "evaluated", float(te_cal[i]), "fitted", "elliptic"
                    )
                ],
                evidence_records=recs,
                heuristic_hits=[],
                data_quality={"missing_fraction": 0.0},
                limitations=["dataset_label_uncertainty"],
            )
        )

    by_model: dict[str, Any] = {}
    audit_samples: list[dict[str, Any]] = []

    for model_name in LLM_MODELS:
        print(f"[E14] Running {n_cases} cases on local LLM '{model_name}'...")
        s1_unsup, s1_sup, s1_cite = [], [], []
        s2_unsup, s2_sup, s2_cite = [], [], []
        s3_unsup, s3_sup, s3_cite, s3_surv = [], [], [], []

        for idx_c, ev in enumerate(ev_objects):
            ev_lines = "\n".join(
                f"- [{r.evidence_id}]: {r.description}, value={r.value}, direction={r.direction}"
                for r in ev.evidence_records
            )
            p1 = S1_PROMPT.format(
                subject_id=ev.subject_id,
                case_id=ev.case_id,
                decision_status=ev.decision["status"],
                calibrated_risk=float(ev.decision["calibrated_risk"]),
            )
            p2 = S2_PROMPT.format(
                case_id=ev.case_id,
                subject_id=ev.subject_id,
                decision_status=ev.decision["status"],
                calibrated_risk=float(ev.decision["calibrated_risk"]),
                evidence_lines=ev_lines,
            )
            s1_sents = _split_sentences(_ollama_generate(model_name, p1))
            s2_sents = _split_sentences(_ollama_generate(model_name, p2))

            out_s1 = generate_grounded_report(ev, generator_fn=lambda _c, s=s1_sents: s, apply_verifier=False)
            m1 = verify_report(out_s1["report_sentences"], ev)["metrics"]
            s1_unsup.append(m1["unsupported_claim_rate"])
            s1_sup.append(m1["claim_support_rate"])
            s1_cite.append(m1["citation_accuracy"])

            out_s2 = generate_grounded_report(ev, generator_fn=lambda _c, s=s2_sents: s, apply_verifier=False)
            m2 = verify_report(out_s2["report_sentences"], ev)["metrics"]
            s2_unsup.append(m2["unsupported_claim_rate"])
            s2_sup.append(m2["claim_support_rate"])
            s2_cite.append(m2["citation_accuracy"])

            out_s3 = generate_grounded_report(ev, generator_fn=lambda _c, s=s2_sents: s, apply_verifier=True)
            post_s3 = verify_report(out_s3["report_sentences"], ev)["metrics"]
            surv = (
                len(out_s3["report_sentences"]) / max(len(s2_sents), 1)
                if s2_sents
                else 0.0
            )
            # When verifier filters all S2 sentences, emitted report falls back to 0 unsupported claims
            s3_unsup.append(post_s3["unsupported_claim_rate"] if out_s3["report_sentences"] else 0.0)
            s3_sup.append(post_s3["claim_support_rate"] if out_s3["report_sentences"] else 1.0)
            s3_cite.append(post_s3["citation_accuracy"] if out_s3["report_sentences"] else 1.0)
            s3_surv.append(surv)

            if idx_c < 5:
                audit_samples.append({
                    "model": model_name,
                    "case_id": ev.case_id,
                    "subject_id": ev.subject_id,
                    "s1_output": s1_sents,
                    "s2_output": s2_sents,
                    "s3_accepted": out_s3["report_sentences"],
                    "s2_rejected": out_s3["verification"]["rejected_sentences"],
                })

        by_model[model_name] = {
            "S1_unconstrained": {
                "unsupported_claim_rate": float(np.mean(s1_unsup)),
                "unsupported_ci95": _bootstrap_ci(s1_unsup),
                "claim_support_rate": float(np.mean(s1_sup)),
                "citation_accuracy": float(np.mean(s1_cite)),
            },
            "S2_retrieved_no_verifier": {
                "unsupported_claim_rate": float(np.mean(s2_unsup)),
                "unsupported_ci95": _bootstrap_ci(s2_unsup),
                "claim_support_rate": float(np.mean(s2_sup)),
                "citation_accuracy": float(np.mean(s2_cite)),
            },
            "S3_retrieved_plus_verifier": {
                "unsupported_claim_rate": float(np.mean(s3_unsup)),
                "unsupported_ci95": _bootstrap_ci(s3_unsup),
                "claim_support_rate": float(np.mean(s3_sup)),
                "citation_accuracy": float(np.mean(s3_cite)),
                "s2_sentence_survival_rate": float(np.mean(s3_surv)),
            },
        }
        print(
            f"  {model_name}: S1 unsup={by_model[model_name]['S1_unconstrained']['unsupported_claim_rate']:.4f}, "
            f"S2 unsup={by_model[model_name]['S2_retrieved_no_verifier']['unsupported_claim_rate']:.4f}, "
            f"S3 unsup={by_model[model_name]['S3_retrieved_plus_verifier']['unsupported_claim_rate']:.4f} "
            f"(survival={by_model[model_name]['S3_retrieved_plus_verifier']['s2_sentence_survival_rate']:.4f})"
        )

    pooled_settings = {}
    for s_key in ("S1_unconstrained", "S2_retrieved_no_verifier", "S3_retrieved_plus_verifier"):
        pooled_settings[s_key] = {
            "unsupported_claim_rate": float(np.mean([by_model[m][s_key]["unsupported_claim_rate"] for m in LLM_MODELS])),
            "claim_support_rate": float(np.mean([by_model[m][s_key]["claim_support_rate"] for m in LLM_MODELS])),
            "citation_accuracy": float(np.mean([by_model[m][s_key]["citation_accuracy"] for m in LLM_MODELS])),
        }

    out_dir = Path("experiments/phase6_reporting")
    out_dir.mkdir(parents=True, exist_ok=True)
    meta = collect_manifest_metadata(
        config_paths=["configs/splits/elliptic_splits.json"],
        dataset_group="elliptic",
    )
    manifest = {
        **meta,
        "split_id": cfg.name,
        "n_cases": len(ev_objects),
        "llm_models": list(LLM_MODELS),
        "prompts": {"S1": S1_PROMPT, "S2": S2_PROMPT},
        "settings": pooled_settings,
        "by_model": by_model,
    }
    with open(out_dir / "manifest.json", "w") as f:
        json.dump(manifest, f, indent=2)
    with open(out_dir / "sample_audit.json", "w") as f:
        json.dump(audit_samples, f, indent=2)

    h6_outcome = (
        "Supported"
        if pooled_settings["S3_retrieved_plus_verifier"]["unsupported_claim_rate"]
        < pooled_settings["S1_unconstrained"]["unsupported_claim_rate"]
        else "Negative"
    )

    lines = [
        "# Phase 6 Evaluation Report: Grounded Reporting (E14 — Real LLMs, Amendment A5)",
        "",
        f"**Git commit:** `{manifest['git']['git_commit']}` | **Cases:** `{len(ev_objects)}` | **Models:** `{', '.join(LLM_MODELS)}`",
        "",
        "## 1. Pooled Results Across LLM Families",
        "",
        "| Setting | Claim Support Rate | Unsupported-Claim Rate | Citation Accuracy |",
        "|---|---|---|---|",
    ]
    for k, v in pooled_settings.items():
        lines.append(
            f"| `{k}` | {v['claim_support_rate']:.4f} | {v['unsupported_claim_rate']:.4f} | {v['citation_accuracy']:.4f} |"
        )
    lines.extend([
        "",
        "## 2. Per-Model Breakdown (with 95% Bootstrap CIs)",
        "",
        "| Model | Setting | Unsupported-Claim Rate | 95% CI | Citation Accuracy |",
        "|---|---|---|---|---|",
    ])
    for m_name, m_res in by_model.items():
        for s_key, sv in m_res.items():
            ci = [round(x, 4) for x in sv["unsupported_ci95"]]
            lines.append(
                f"| `{m_name}` | `{s_key}` | {sv['unsupported_claim_rate']:.4f} | `{ci}` | {sv['citation_accuracy']:.4f} |"
            )

    lines.extend([
        "",
        "## 3. Hypothesis Decision (PROTOCOL.md, Amendment A5)",
        "",
        f"- **H6 (Grounded + Verifier cuts unsupported claims):** **{h6_outcome}**",
        "- Prompts and 10 sample model transcripts archived in `experiments/phase6_reporting/manifest.json` and `sample_audit.json`.",
    ])

    with open("docs/EVAL_REPORT_phase6_reporting.md", "w") as f:
        f.write("\n".join(lines) + "\n")

    print("[Phase6] Done! Wrote experiments/phase6_reporting/manifest.json and docs/EVAL_REPORT_phase6_reporting.md")


if __name__ == "__main__":
    main()
