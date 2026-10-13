"""
Automated report and model card table generator for Engine W evaluation runs.
Renders markdown tables from manifest.json:
- Split dataset summaries (rows, addresses, positives, base rate)
- Model evaluation metrics (PR-AUC with 95% CI, ROC-AUC, Brier score)
- Operational metrics (val-selected tau*, tau_80, and test oracle diagnostic)
- Per-year test evaluations (2016 vs 2017)
- Multi-seed spread for stochastic models (RF, XGB, MLP)
- 5-Fold Stratified Group K-Fold per-fold variation
- Leave-Family-Out metrics per family with baselines
- Amendment 2 success criterion evaluation
"""

import os
import sys
import json
from typing import Dict, Any, List

def format_ci(ci_dict: Dict[str, Any]) -> str:
    if not ci_dict:
        return "N/A"
    low = ci_dict.get("ci_low", 0.0)
    high = ci_dict.get("ci_high", 0.0)
    return f"[{low:.4f}, {high:.4f}]"

def render_report(manifest_path: str) -> str:
    with open(manifest_path, "r") as f:
        m = json.load(f)

    meta = m.get("metadata", {})
    splits = m.get("splits", {})

    lines = []
    lines.append("# Engine W Evaluation Report (Generated from Manifest)")
    lines.append(f"**Run ID:** `{meta.get('run_id')}` | **Mode:** `{meta.get('mode')}` | **Git Commit:** `{meta.get('git_commit')}`")
    lines.append(f"**Protocol SHA-256:** `{meta.get('protocol_sha256')}` | **Dataset Rows:** {meta.get('total_rows', 0):,} ({meta.get('base_rate', 0.0)*100:.3f}% prevalence)\n")

    # 1. Forward Temporal Holdout
    if "temporal" in splits:
        temp = splits["temporal"]
        stats = temp.get("split_stats", {})
        lines.append("## 1. Forward Temporal Holdout (2011-2014 Train -> 2015 Val -> 2016-2017 Test)")
        lines.append("\n### Partition Summary")
        lines.append("| Partition | Rows | Unique Addresses | Pos Rows | Pos Addresses | Base Rate | Purged Addrs |")
        lines.append("|---|---|---|---|---|---|---|")
        tr = stats.get("train_stats", {})
        lines.append(f"| Train (2011-2014) | {tr.get('total_rows',0):,} | {tr.get('unique_addresses',0):,} | {tr.get('pos_rows',0):,} | {tr.get('pos_addresses',0):,} | {tr.get('base_rate',0.0)*100:.3f}% | N/A |")
        va = stats.get("val_stats_post", {})
        lines.append(f"| Val 2015 (Post-Purge) | {va.get('total_rows',0):,} | {va.get('unique_addresses',0):,} | {va.get('pos_rows',0):,} | {va.get('pos_addresses',0):,} | {va.get('base_rate',0.0)*100:.3f}% | {stats.get('val_purged_addrs_count',0)} |")
        te = stats.get("test_stats_post", {})
        lines.append(f"| Test 2016-2017 (Post-Purge) | {te.get('total_rows',0):,} | {te.get('unique_addresses',0):,} | {te.get('pos_rows',0):,} | {te.get('pos_addresses',0):,} | {te.get('base_rate',0.0)*100:.3f}% | {stats.get('test_purged_addrs_count',0)} |")

        lines.append("\n### Test Set Evaluation (Frozen Val-Derived Threshold tau*)")
        lines.append("| Model | PR-AUC (95% CI) | ROC-AUC | Brier* | tau* (Val F1) | F1 at tau* | Recall at tau* | Precision at tau* |")
        lines.append("|---|---|---|---|---|---|---|---|")

        for m_name, m_data in temp.get("models", {}).items():
            boot = m_data.get("address_cluster_bootstrap", {})
            pr_ci = format_ci(boot.get("pr_auc", {}))
            t_star = m_data.get("test_metrics_tau_star", {})
            tau = m_data.get("threshold_selection", {}).get("tau_star", 0.5)
            lines.append(f"| {m_name} | {t_star.get('pr_auc',0.0):.4f} {pr_ci} | {t_star.get('roc_auc',0.0):.4f} | {t_star.get('brier_score',0.0):.4f} | {tau:.2f} | {t_star.get('f1',0.0):.4f} | {t_star.get('recall',0.0):.4f} | {t_star.get('precision',0.0):.4f} |")

        lines.append("\n*Note on Brier Score: For class-weighted/subsampled models, output scores are uncalibrated; Brier reflects raw score uncalibrated error and is not comparable across weighting schemes.*")

        lines.append("\n### Operational Threshold Comparison: Val tau* vs tau_80 vs Test Oracle")
        lines.append("| Model | Val tau* (max F1) | Test F1 / Rec | Val tau_80 (>=80% Rec) | Test F1 / Rec | Test Oracle tau* | Test Oracle F1 / Rec |")
        lines.append("|---|---|---|---|---|---|---|")
        for m_name, m_data in temp.get("models", {}).items():
            t_star = m_data.get("test_metrics_tau_star", {})
            t_80 = m_data.get("test_metrics_tau_80", {})
            t_orc = m_data.get("oracle_threshold_diagnostic", {}).get("metrics", {})
            tau_star = m_data.get("threshold_selection", {}).get("tau_star", 0.5)
            tau_80 = m_data.get("threshold_selection", {}).get("tau_80", 0.5)
            tau_orc = m_data.get("oracle_threshold_diagnostic", {}).get("tau_oracle", 0.5)
            lines.append(f"| {m_name} | {tau_star:.2f} | {t_star.get('f1',0.0):.4f} / {t_star.get('recall',0.0)*100:.1f}% | {tau_80:.2f} | {t_80.get('f1',0.0):.4f} / {t_80.get('recall',0.0)*100:.1f}% | {tau_orc:.2f} | {t_orc.get('f1',0.0):.4f} / {t_orc.get('recall',0.0)*100:.1f}% |")

        # Stochastic spread
        lines.append("\n### Multi-Seed Spread for Stochastic Models (Seeds 42, 43, 44)")
        lines.append("| Model | Seed 42 PR-AUC | Seed 43 PR-AUC | Seed 44 PR-AUC | Mean PR-AUC | Min | Max | Spread (Max - Min) |")
        lines.append("|---|---|---|---|---|---|---|---|")
        for m_name, m_data in temp.get("models", {}).items():
            stoch = m_data.get("stochastic_seeds_summary")
            if stoch:
                praucs = stoch.get("pr_aucs", [])
                p42 = f"{praucs[0]:.4f}" if len(praucs) > 0 else "N/A"
                p43 = f"{praucs[1]:.4f}" if len(praucs) > 1 else "N/A"
                p44 = f"{praucs[2]:.4f}" if len(praucs) > 2 else "N/A"
                lines.append(f"| {m_name} | {p42} | {p43} | {p44} | {stoch.get('mean_pr_auc',0.0):.4f} | {stoch.get('min_pr_auc',0.0):.4f} | {stoch.get('max_pr_auc',0.0):.4f} | {stoch.get('spread',0.0):.4f} |")

        # Per-year test evaluations
        lines.append("\n### Per-Year Test Set Breakdown (2016 vs 2017 at Val tau*)")
        lines.append("| Model | 2016 PR-AUC | 2016 ROC-AUC | 2016 F1 | 2017 PR-AUC | 2017 ROC-AUC | 2017 F1 |")
        lines.append("|---|---|---|---|---|---|---|")
        for m_name, m_data in temp.get("models", {}).items():
            m16 = m_data.get("metrics_2016", {})
            m17 = m_data.get("metrics_2017", {})
            lines.append(f"| {m_name} | {m16.get('pr_auc',0.0):.4f} | {m16.get('roc_auc',0.0):.4f} | {m16.get('f1',0.0):.4f} | {m17.get('pr_auc',0.0):.4f} | {m17.get('roc_auc',0.0):.4f} | {m17.get('f1',0.0):.4f} |")

    # 2. 5-Fold Stratified Group K-Fold
    if "group_kfold" in splits:
        lines.append("\n## 2. 5-Fold Stratified Group K-Fold Cross-Validation (Pooled OOF)")
        lines.append("| Model | Pooled OOF PR-AUC (95% CI) | Pooled ROC-AUC | Pooled Brier* | Optimistic tau* | Optimistic F1 | Optimistic Recall |")
        lines.append("|---|---|---|---|---|---|---|")
        cv = splits["group_kfold"]
        for m_name, m_data in cv.get("models", {}).items():
            boot = m_data.get("address_cluster_bootstrap", {})
            pr_ci = format_ci(boot.get("pr_auc", {}))
            tf = m_data.get("threshold_free_pooled_metrics", {})
            opt = m_data.get("optimistic_tau_star_metrics", {})
            tau = opt.get("tau_star", 0.5)
            opt_m = opt.get("metrics", {})
            lines.append(f"| {m_name} | {tf.get('pr_auc',0.0):.4f} {pr_ci} | {tf.get('roc_auc',0.0):.4f} | {tf.get('brier_score',0.0):.4f} | {tau:.2f} | {opt_m.get('f1',0.0):.4f} | {opt_m.get('recall',0.0):.4f} |")

        lines.append("\n### Group CV Per-Fold Partition Consistency")
        lines.append("| Fold | Train Rows | Val Rows | Val Unique Addrs | Val Pos Rows | Val Pos Addrs | Val Base Rate |")
        lines.append("|---|---|---|---|---|---|---|")
        first_m = next(iter(cv.get("models", {}).values())) if cv.get("models") else {}
        for idx, f_stat in enumerate(first_m.get("folds", [])):
            tr_r = f_stat.get("train", {}).get("total_rows", 0)
            va_r = f_stat.get("val", {}).get("total_rows", 0)
            va_a = f_stat.get("val", {}).get("unique_addresses", 0)
            va_pr = f_stat.get("val", {}).get("pos_rows", 0)
            va_pa = f_stat.get("val", {}).get("pos_addresses", 0)
            va_br = f_stat.get("val", {}).get("base_rate", 0.0)
            lines.append(f"| Fold {idx+1} | {tr_r:,} | {va_r:,} | {va_a:,} | {va_pr:,} | {va_pa:,} | {va_br*100:.3f}% |")

    # 3. Leave-Family-Out
    if "leave_family_out" in splits:
        lines.append("\n## 3. Leave-Family-Out Generalization Evaluation")
        lfo = splits["leave_family_out"]
        for fam, fam_data in lfo.get("families", {}).items():
            sp_stat = fam_data.get("split_stats", {}).get("test", {})
            lines.append(f"\n### Held-Out Family: `{fam}`")
            lines.append(f"Test Partition: {sp_stat.get('total_rows',0):,} rows ({sp_stat.get('pos_rows',0):,} pos rows, {sp_stat.get('pos_addresses',0):,} pos addrs, prevalence {sp_stat.get('base_rate',0.0)*100:.3f}%)")
            lines.append("| Model | PR-AUC (95% CI) | ROC-AUC | Brier* |")
            lines.append("|---|---|---|---|")
            for m_name, m_data in fam_data.get("models", {}).items():
                boot = m_data.get("address_cluster_bootstrap", {})
                pr_ci = format_ci(boot.get("pr_auc", {}))
                lines.append(f"| {m_name} | {m_data.get('pr_auc',0.0):.4f} {pr_ci} | {m_data.get('roc_auc',0.0):.4f} | {m_data.get('brier_score',0.0):.4f} |")

    # 4. Success Criterion Verdict (Amendment 2 §A2.2)
    lines.append("\n## 4. Evaluation of Pre-Registered Success Criterion (§A2.2)")
    lines.append("> **Criterion**: Model lower 95% CI bound must strictly exceed best baseline upper 95% CI bound on BOTH splits to achieve overall superiority.")

    if "temporal" in splits and "group_kfold" in splits:
        temp_models = splits["temporal"].get("models", {})
        cv_models = splits["group_kfold"].get("models", {})

        baselines = ["base_rate", "rule_looped", "rule_count", "rule_income", "logistic_regression"]
        candidates = ["decision_tree", "random_forest", "xgboost", "deep_mlp"]

        # Find best baseline upper bound on temporal
        best_base_temp_high = -1.0
        best_base_temp_name = ""
        for b in baselines:
            if b in temp_models:
                ci_high = temp_models[b].get("address_cluster_bootstrap", {}).get("pr_auc", {}).get("ci_high", 0.0)
                if ci_high > best_base_temp_high:
                    best_base_temp_high = ci_high
                    best_base_temp_name = b

        best_base_cv_high = -1.0
        best_base_cv_name = ""
        for b in baselines:
            if b in cv_models:
                ci_high = cv_models[b].get("address_cluster_bootstrap", {}).get("pr_auc", {}).get("ci_high", 0.0)
                if ci_high > best_base_cv_high:
                    best_base_cv_high = ci_high
                    best_base_cv_name = b

        lines.append(f"- **Best Baseline on Temporal**: `{best_base_temp_name}` (CI Upper: {best_base_temp_high:.4f})")
        lines.append(f"- **Best Baseline on Group CV**: `{best_base_cv_name}` (CI Upper: {best_base_cv_high:.4f})\n")

        for c in candidates:
            if c in temp_models and c in cv_models:
                c_temp_low = temp_models[c].get("address_cluster_bootstrap", {}).get("pr_auc", {}).get("ci_low", 0.0)
                c_cv_low = cv_models[c].get("address_cluster_bootstrap", {}).get("pr_auc", {}).get("ci_low", 0.0)

                temp_win = c_temp_low > best_base_temp_high
                cv_win = c_cv_low > best_base_cv_high

                if temp_win and cv_win:
                    verdict = "**SUPERIORITY ESTABLISHED**: Convincingly outperforms all baselines on BOTH splits."
                elif temp_win or cv_win:
                    verdict = "**SPLIT-SPECIFIC IMPROVEMENT**: Fails cross-regime superiority criterion. Generalization not established."
                else:
                    verdict = "**NO SIGNIFICANT OUTPERFORMANCE**: Lower CI bound does not exceed baseline upper CI bound."

                lines.append(f"### Candidate: `{c}`")
                lines.append(f"- Temporal Holdout: CI Low = {c_temp_low:.4f} vs Best Baseline Upper = {best_base_temp_high:.4f} -> **{'PASS' if temp_win else 'FAIL'}**")
                lines.append(f"- Grouped Cross-Validation: CI Low = {c_cv_low:.4f} vs Best Baseline Upper = {best_base_cv_high:.4f} -> **{'PASS' if cv_win else 'FAIL'}**")
                lines.append(f"- **Verdict**: {verdict}\n")

    return "\n".join(lines)

if __name__ == "__main__":
    p = sys.argv[1] if len(sys.argv) > 1 else "artifacts/smoke_interruption_test/manifest.json"
    print(render_report(p))
