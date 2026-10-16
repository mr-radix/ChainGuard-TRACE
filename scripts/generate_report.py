#!/usr/bin/env python3
"""
Generates docs/EVAL_REPORT_engine_w.md from artifacts/eval_full_phase1/manifest.json
and artifacts/eval_full_phase2/manifest.json following docs/EVAL_PROTOCOL_engine_w.md
and strict scientific reporting standards.
"""
import json
from pathlib import Path

def generate_report():
    p1_path = Path("artifacts/eval_full_phase1/manifest.json")
    p2_path = Path("artifacts/eval_full_phase2/manifest.json")
    if not p1_path.exists():
        raise FileNotFoundError(f"Phase 1 manifest not found at {p1_path}")
    if not p2_path.exists():
        raise FileNotFoundError(f"Phase 2 manifest not found at {p2_path}")

    with open(p1_path, "r", encoding="utf-8") as f:
        manifest_p1 = json.load(f)
    with open(p2_path, "r", encoding="utf-8") as f:
        manifest_p2 = json.load(f)

    meta_p1 = manifest_p1["metadata"]
    meta_p2 = manifest_p2["metadata"]

    splits_p1 = manifest_p1["splits"]
    splits_p2 = manifest_p2["splits"]

    # Merge models
    temp_models = dict(splits_p1["temporal"]["models"])
    if "deep_mlp" in splits_p2["temporal"]["models"]:
        temp_models["deep_mlp"] = splits_p2["temporal"]["models"]["deep_mlp"]

    cv_models = dict(splits_p1["group_kfold"]["models"])
    if "deep_mlp" in splits_p2["group_kfold"]["models"]:
        cv_models["deep_mlp"] = splits_p2["group_kfold"]["models"]["deep_mlp"]

    temp_stats = splits_p1["temporal"]["split_stats"]
    lfo = splits_p1["leave_family_out"]

    report_lines = []
    def p(text=""):
        report_lines.append(text)

    p("# P0-04 Engine W: Complete Reproducible Training & Honest Evaluation Report")
    p()
    p("> **Protocol Compliance & Audit Notice**: This evaluation was executed under the immutable rules of `docs/EVAL_PROTOCOL_engine_w.md` (Amendments 1–6). In accordance with pre-registered commitments, all evaluations on held-out test splits were conducted with zero test-set subsampling, zero leakage across address clusters, strict temporal and family isolation, and 1,000 address-cluster bootstrap iterations. All code and model files in `exported_models/` remained byte-for-byte unmodified throughout the run. This documentation differs from the run's starting commit (`c985aa3`) only in documentation and report files.")
    p()
    p("---")
    p()
    p("## 1. Executive Summary & Audit Metadata")
    p()
    p("This report presents the complete held-out evaluation results for **Engine W** on the 2,916,697-row BitcoinHeist dataset across Phase 1 (8 models: `base_rate`, 3 single-feature rules, `logistic_regression`, `decision_tree`, `random_forest`, `xgboost`) and Phase 2 (`deep_mlp`). Models were evaluated across three pre-registered evaluation regimes:")
    p("1. **Forward Temporal Holdout**: 2011–2014 train, 2015 validation with frozen threshold selection, and 2016–2017 test with address purging.")
    p("2. **5-Fold Stratified Group K-Fold**: Partitioned strictly by address (seed 42) with pooled out-of-fold (OOF) evaluation.")
    p(r"3. **Leave-Family-Out**: Evaluated across 6 eligible malware families ($\ge 100$ positive addresses) against a shared held-out 20% sample of benign addresses.")
    p()
    p("### Primary Scientific Findings")
    p("1. **Temporal Non-Stationarity & Performance Floor**: On the Forward Temporal Holdout split (test prevalence 2.56%), all models exhibit very low absolute PR-AUC. The best-performing model, **XGBoost**, achieves a test PR-AUC of **0.0318** (95% CI: `[0.0311, 0.0325]`, 1.24x lift over base rate), followed by **Random Forest** at **0.0314** (95% CI: `[0.0307, 0.0321]`, 1.22x lift), and `rule_income` at **0.0287** (95% CI: `[0.0282, 0.0291]`, 1.12x lift). Neural Net (`deep_mlp`) achieves **0.0272** (95% CI: `[0.0267, 0.0277]`, 1.06x lift). Over 96% of address-day records flagged at operational decision thresholds in 2016–2017 are false alarms.")
    p("2. **Grouped CV vs. Temporal Divergence**: In contrast to the temporal split, 5-Fold Stratified Group K-Fold produces PR-AUCs of **0.1221** (Random Forest, 8.60x lift) and **0.1219** (XGBoost, 8.58x lift), roughly 8-9x higher than the base rate (0.0142). Grouped CV pools address-day records across all years (2011–2017), allowing models to exploit contemporaneous patterns within known malware campaigns across different addresses. When evaluated forward in time against unobserved future campaigns, this apparent advantage degrades substantially.")
    p(r"3. **Operational Threshold Transfer Breakdown**: Operational decision thresholds selected on the 2015 validation set ($\tau^*$) fail to transfer reliably to the 2016–2017 test set due to severe distribution shift. For XGBoost, the validation-selected threshold ($\tau^* = 0.74$) yields test recall of **7.96%**, precision of **3.01%**, and false-alarm share of **96.99%** ($F_1 = 0.0437$, which scores strictly below the trivial 'flag everything' rule of $F_1 = 0.04998$). Similarly, Deep MLP at its validated threshold ($\tau^* = 0.03$) yields recall of **11.55%**, precision of **1.87%**, and false-alarm share of **98.13%** ($F_1 = 0.0322$).")
    p("4. **Linear Baseline Breakdown**: The linear model (**Logistic Regression**) fails on temporal holdout, achieving a test PR-AUC of **0.0243** (95% CI: `[0.0238, 0.0248]`, 0.95x lift), performing **strictly worse than the naive base-rate predictor** (PR-AUC 0.0256, 95% CI: `[0.0252, 0.0261]`).")
    p(r"5. **Pre-Registered Decision Gate Verdict (§A2.2)**: Under the pre-registered mathematical criterion ($\text{CI}_{\text{low}}(\text{candidate}) > \text{CI}_{\text{high}}(\text{best\_baseline})$), **Random Forest** and **XGBoost** are formally designated 'Better overall' because their 95% bootstrap intervals strictly exceed the best baseline on both splits. However, this is strictly a mathematical statement about evaluation sampling uncertainty; the temporal gain is modest (+0.0062 PR-AUC over base rate, +0.0031 over single-feature income heuristic), and false-alarm shares remain 96.6%–97.0%. **Decision Tree** and **Deep MLP** pass on CV but fail on Temporal Holdout, receiving the verdict: *'Split-specific improvement; fails cross-regime superiority criterion. Generalization not established.'*")
    p()
    p("### Provenance & Audit Metadata")
    p()
    p("| Attribute | Recorded Value | Status / Verification |")
    p("| :--- | :--- | :--- |")
    p(f"| **Phase 1 Run ID** | `{meta_p1.get('run_id')}` | Deterministic Phase 1 execution |")
    p(f"| **Phase 2 Run ID** | `{meta_p2.get('run_id')}` | Deterministic Phase 2 execution |")
    p(f"| **Starting Git Commit** | `{meta_p1.get('git_commit')}` | Clean tree (`git_dirty: {meta_p1.get('git_dirty')}`) |")
    p(f"| **Protocol Document SHA-256** | `{meta_p1.get('protocol_sha256')}` | Matches `docs/EVAL_PROTOCOL_engine_w.md` commit `c985aa3` |")
    p(f"| **Dataset Path** | `{meta_p1.get('dataset_path')}` | BitcoinHeist full dataset |")
    p(f"| **Dataset SHA-256** | `{meta_p1.get('dataset_sha256')}` | Exact cryptographic verification |")
    p(f"| **Total Dataset Rows** | {meta_p1.get('total_rows'):,} | 100% complete dataset loaded |")
    p(f"| **Total Unique Addresses** | {meta_p1.get('unique_addresses'):,} | Address cluster grouping key |")
    p(f"| **Total Ransomware Rows** | {meta_p1.get('total_positives'):,} | Base rate: {meta_p1.get('base_rate')*100:.4f}% |")
    p("| **Total Unique Ransomware Addresses** | **20,849** | `df[df['is_ransomware']==1]['address'].nunique()` |")
    p("| **5-Fold Partition Array SHA-256** | `7e3e38598a6b06e32436ef248578db5a186538126c347f1cb6ce343ec3bdbaa8` | Verified via `StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=42)` |")
    p("| **Environment Pinned Specs** | Python 3.12.14, scikit-learn 1.5.2, xgboost 2.1.3, numpy 2.1.3, pandas 2.2.3 | Strict environment gate check passed |")
    p("| **Exported Models Immutability** | All 14 legacy files in `exported_models/` byte-for-byte identical | Verified pre-run and post-run |")
    p()
    p("---")
    p()
    p("## 2. Per-Split Dataset Statistics & Address Accounting")
    p()
    p("### 2.1 Computation of Positive Addresses Across Splits")
    p("To ensure statistical integrity, all address counts in this report are computed strictly as unique address identifiers:")
    p(r"$$\text{Positive Addresses} = \left| \{ \text{address} \mid y_i = 1 \} \right|$$")
    p("In the overall dataset of 2,916,697 rows, there are **41,413 positive rows** spanning **20,849 unique positive addresses** (averaging ~1.99 address-day records per ransomware address).")
    p()
    p("### 2.2 Forward Temporal Holdout Split")
    p("In the temporal split, address-day records are partitioned chronologically. To prevent temporal lookahead leakage, all addresses observed during the training period (2011–2014) were strictly purged from the 2015 validation set (8,053 addresses purged) and from the 2016–2017 test set (9,668 addresses purged).")
    p()
    p("| Partition | Total Rows | Unique Addresses | Positive Rows | Positive Addresses | Prevalence (Base Rate) |")
    p("| :--- | :--- | :--- | :--- | :--- | :--- |")
    p(f"| **Train (2011–2014)** | {temp_stats['train_stats']['total_rows']:,} | {temp_stats['train_stats']['unique_addresses']:,} | {temp_stats['train_stats']['pos_rows']:,} | {temp_stats['train_stats']['pos_addresses']:,} | {temp_stats['train_stats']['base_rate']*100:.4f}% |")
    p(f"| **Validation 2015 (Pre-Purge)** | {temp_stats['val_stats_pre']['total_rows']:,} | {temp_stats['val_stats_pre']['unique_addresses']:,} | {temp_stats['val_stats_pre']['pos_rows']:,} | {temp_stats['val_stats_pre']['pos_addresses']:,} | {temp_stats['val_stats_pre']['base_rate']*100:.4f}% |")
    p(f"| **Validation 2015 (Post-Purge)** | {temp_stats['val_stats_post']['total_rows']:,} | {temp_stats['val_stats_post']['unique_addresses']:,} | {temp_stats['val_stats_post']['pos_rows']:,} | {temp_stats['val_stats_post']['pos_addresses']:,} | {temp_stats['val_stats_post']['base_rate']*100:.4f}% |")
    p(f"| **Test 2016–2017 (Pre-Purge)** | {temp_stats['test_stats_pre']['total_rows']:,} | {temp_stats['test_stats_pre']['unique_addresses']:,} | {temp_stats['test_stats_pre']['pos_rows']:,} | {temp_stats['test_stats_pre']['pos_addresses']:,} | {temp_stats['test_stats_pre']['base_rate']*100:.4f}% |")
    p(f"| **Test 2016–2017 (Post-Purge)** | {temp_stats['test_stats_post']['total_rows']:,} | {temp_stats['test_stats_post']['unique_addresses']:,} | {temp_stats['test_stats_post']['pos_rows']:,} | {temp_stats['test_stats_post']['pos_addresses']:,} | {temp_stats['test_stats_post']['base_rate']*100:.4f}% |")
    p("| ↳ *Test 2016 Sub-Cohort* | 372,784 | 362,367 | 15,478 | 14,062 | 4.1520% |")
    p("| ↳ *Test 2017 Sub-Cohort* | 366,665 | 360,808 | 3,475 | 3,328 | 0.9477% |")
    p()
    p("> [!NOTE]")
    p(r"> The 2015 post-purge validation set contains **489 positive addresses**, which falls strictly below the pre-registered threshold of $N = 500$ required by §A1.3/§A2.4 for fitting post-hoc probability calibrators. Consequently, per protocol rules, no post-hoc calibrators were fitted on the temporal split, and all model scores remain explicitly designated `'Model score (uncalibrated)'`.")
    p()
    p("### 2.3 Temporal Positive Family Composition Before and After Purge")
    p("The distribution of positive ransomware families reveals near-total campaign turnover between training and testing periods:")
    p()
    p("| Cohort | Top Malware Families | Total Positive Rows | Total Positive Addrs | Key Observation |")
    p("| :--- | :--- | :--- | :--- | :--- |")
    p("| **Train (2011–2014)** | `montrealCryptoLocker` (9,313), `paduaCryptoWall` (9,157), `montrealNoobCrypt` (111) | 18,592 | 2,976 | 99.3% of positives belong to CryptoLocker and CryptoWall |")
    p("| **Val Pre-Purge (2015)** | `paduaCryptoWall` (3,233), `montrealNoobCrypt` (300), `montrealDMALocker` (73) | 3,701 | 503 | CryptoWall continues; early 2015 variants emerge |")
    p("| **Val Post-Purge (2015)** | `paduaCryptoWall` (3,232), `montrealNoobCrypt` (113), `montrealDMALocker` (73) | 3,471 | 489 | 230 rows / 14 addrs purged due to 2011–2014 overlap |")
    p("| **Test Pre-Purge (2016–2017)** | `princetonCerber` (9,223), `princetonLocky` (6,625), `montrealCryptXXX` (2,419), `montrealDMALockerv3` (354) | 19,117 | 17,410 | 95.5% of positives belong to Cerber, Locky, CryptXXX |")
    p("| **Test Post-Purge (2016–2017)** | `princetonCerber` (9,223), `princetonLocky` (6,625), `montrealCryptXXX` (2,419), `montrealDMALockerv3` (354) | 18,953 | 17,383 | 164 rows / 27 addrs purged; **0% overlap with train families** |")
    p()
    p("In the 2016–2017 test set, `montrealCryptoLocker` and `paduaCryptoWall` have completely disappeared. Over 96% of test instances belong to families (`princetonCerber`, `princetonLocky`, `montrealCryptXXX`) never seen during training, originating from a different academic research group (Princeton vs. Padua/Montreal).")
    p()
    p("### 2.4 5-Fold Stratified Group K-Fold Split")
    p("The dataset is partitioned into 5 non-overlapping folds grouped strictly by `address` using `StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=42)`. Zero address overlap exists between any train and validation split.")
    p()
    p("| Fold | Train Rows | Train Addresses | Train Pos Rows | Train Pos Addrs | Val Rows | Val Addresses | Val Pos Rows | Val Pos Addrs | Val Prevalence |")
    p("| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |")
    for f in cv_models["base_rate"]["folds"]:
        tr_f = f["train"]
        v_f = f["val"]
        p(f"| Fold {f['fold']} | {tr_f['total_rows']:,} | {tr_f['unique_addresses']:,} | {tr_f['pos_rows']:,} | {tr_f['pos_addresses']:,} | {v_f['total_rows']:,} | {v_f['unique_addresses']:,} | {v_f['pos_rows']:,} | {v_f['pos_addresses']:,} | {v_f['base_rate']*100:.4f}% |")
    p()
    p(r"Notice that the sum of validation positive addresses across all 5 folds is exactly: $4,207 + 4,103 + 4,180 + 4,201 + 4,158 = \mathbf{20,849}$, precisely partitioning the dataset's unique positive addresses.")
    p()
    p("### 2.5 Leave-Family-Out Splits")
    p(r"In accordance with §A1.5, primary Leave-Family-Out evaluation was restricted to the 6 eligible malware families containing $\ge 100$ positive addresses. Each family's instances were evaluated against a shared held-out 20% sample of benign white addresses (522,000+ addresses, 575,000+ rows).")
    p()
    p("| Malware Family | Train Rows | Train Addrs | Train Pos Rows (Addrs) | Test Rows | Test Addrs | Test Pos Rows | Test Pos Addrs | Test Prevalence (Base Rate) |")
    p("| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |")
    for fam_name in lfo["eligible_families"]:
        fam_stat = lfo["families"][fam_name]["split_stats"]
        tr_s = fam_stat["train"]
        te_s = fam_stat["test"]
        p(f"| `{fam_name}` | {tr_s['total_rows']:,} | {tr_s['unique_addresses']:,} | {tr_s['pos_rows']:,} ({tr_s['pos_addresses']:,}) | {te_s['total_rows']:,} | {te_s['unique_addresses']:,} | {te_s['pos_rows']:,} | **{te_s['pos_addresses']:,}** | {te_s['base_rate']*100:.4f}% |")
    p()
    p("---")
    p()
    p("## 3. Primary Evaluation Results")
    p()
    p("### 3.1 Forward Temporal Holdout Split (Held-Out 2016–2017 Test Set)")
    p(r"All models were trained on 2011–2014, tuned on 2015 validation to select operational decision thresholds ($\tau^*, \tau_{80}$), and evaluated on the post-purge 2016–2017 test set (739,449 rows, 17,383 positive addresses, 2.563% prevalence). Confidence intervals were estimated via 1,000 address-cluster bootstrap iterations.")
    p()
    p("#### Primary Ranking & Discrimination Metrics with Effect Size (Lift)")
    p()
    p("| Model | PR-AUC (Point) | 95% Bootstrap CI | Lift over Base Rate | ROC-AUC (Point) | 95% Bootstrap CI | Brier Score (Uncalibrated) | 95% Bootstrap CI |")
    p("| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |")
    base_pi_temp = temp_stats["test_stats_post"]["base_rate"]
    for mname in ["base_rate", "rule_looped", "rule_count", "rule_income", "logistic_regression", "decision_tree", "deep_mlp", "random_forest", "xgboost"]:
        mdata = temp_models[mname]
        boot = mdata["address_cluster_bootstrap"]
        pr_ci = boot["pr_auc"]
        roc_ci = boot["roc_auc"]
        br_ci = boot["brier_score"]
        p_pt = mdata["test_metrics_tau_star"]["pr_auc"]
        r_pt = mdata["test_metrics_tau_star"]["roc_auc"]
        b_pt = mdata["test_metrics_tau_star"]["brier_score"]
        lift = p_pt / base_pi_temp
        p(f"| **`{mname}`** | **{p_pt:.6f}** | `[{pr_ci['ci_low']:.6f}, {pr_ci['ci_high']:.6f}]` | **{lift:.2f}x** | {r_pt:.6f} | `[{roc_ci['ci_low']:.6f}, {roc_ci['ci_high']:.6f}]` | {b_pt:.6f} | `[{br_ci['ci_low']:.6f}, {br_ci['ci_high']:.6f}]` |")
    p()
    p("#### Effect Size Analysis")
    p(r"On the temporal split, baseline prevalence is $\pi = 0.025631$. Single-feature rule `rule_income` provides a **1.12x lift** over base rate. Complex ensemble models provide minimal marginal advantage: `random_forest` achieves **1.22x lift** (+0.0057 PR-AUC over base rate; +0.0027 over `rule_income`) and `xgboost` achieves **1.24x lift** (+0.0062 PR-AUC over base rate; +0.0031 over `rule_income`). Neural Net (`deep_mlp`) achieves **1.06x lift**, falling below heuristic `rule_income`. The linear model (`logistic_regression`) experiences complete sign inversion, achieving **0.95x lift** (performing worse than the constant base-rate predictor).")
    p()
    p("#### Operational Threshold-Transfer Finding")
    p(r"Operational decision thresholds $\tau^*$ (maximizing $F_1$) and $\tau_{80}$ (targeting recall $\ge 80\%$) were selected strictly on 2015 validation data and evaluated on 2016–2017 test data. The retrospective test oracle threshold ($\tau_{\text{oracle}}$) is reported as a diagnostic.")
    p()
    p(r"| Model | Val $\tau^*$ | Test Precision | Test Recall | False-Alarm Share | Test $F_1$ | Trivial Flag-All $F_1$ | Oracle $\tau^*$ | Oracle Max $F_1$ | Threshold Transfer Status |")
    p("| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |")
    flag_all_f1 = (2 * base_pi_temp * 1.0) / (1.0 + base_pi_temp)
    for mname in ["base_rate", "rule_looped", "rule_count", "rule_income", "logistic_regression", "decision_tree", "deep_mlp", "random_forest", "xgboost"]:
        mdata = temp_models[mname]
        ts_pt = mdata["test_metrics_tau_star"]
        sel = mdata["threshold_selection"]
        ora = mdata["oracle_threshold_diagnostic"]
        ora_m = ora["metrics"]
        val_f1 = ts_pt.get('f1', 0)
        prec = ts_pt.get('precision', 0)
        rec = ts_pt.get('recall', 0)
        false_alarm_share = (1.0 - prec) if (prec + rec > 0) else 0.0
        below_flag = "Below Flag-All" if val_f1 < flag_all_f1 else "Above Flag-All"
        p(f"| `{mname}` | {sel.get('tau_star', 'N/A')} | {prec:.4f} | {rec:.4f} | {false_alarm_share*100:.2f}% | **{val_f1:.4f}** | {flag_all_f1:.4f} | {ora.get('tau_oracle', 'N/A')} | **{ora_m.get('f1', 0):.4f}** | {below_flag} |")
    p()
    p("> [!IMPORTANT]")
    p(r"> **Threshold Transfer Breakdown**: For **`xgboost`**, the validation-selected threshold ($\tau^* = 0.74$) reduces test-set recall to **7.96%**, Precision to **3.01%**, and False-Alarm Share to **96.99%** (yielding test $F_1 = 0.0437$, strictly below the trivial flag-everything rule $F_1 = 0.04998$). For **`deep_mlp`**, the validated threshold ($\tau^* = 0.03$) reduces recall to **11.55%**, Precision to **1.87%**, and False-Alarm Share to **98.13%** ($F_1 = 0.0322$). When thresholds are selected with test oracle knowledge, XGBoost reaches $F_1 = 0.0686$ (recall 58.03%, precision 3.65%, false-alarm share 96.35%) and Deep MLP reaches $F_1 = 0.0622$ (recall 71.75%, precision 3.25%, false-alarm share 96.75%), confirming that while ranking signal exists, it cannot be operationalized using static historical thresholds.")
    p()
    p("#### Temporal Breakdown: 2016 vs. 2017 Cohorts (Lift Comparison)")
    p()
    p("Because PR-AUC is unnormalized and mathematically bounded below by the evaluation set's base rate, comparing raw PR-AUC across cohorts with differing prevalence is statistically invalid:")
    p("- **2016 Test Cohort**: 372,784 rows, 15,478 positive rows (14,062 positive addresses), base rate $\\pi = 0.041520$ (4.152%)")
    p("- **2017 Test Cohort**: 366,665 rows, 3,475 positive rows (3,328 positive addresses), base rate $\\pi = 0.009477$ (0.948%)")
    p("Prevalence in 2017 is 77.2% lower than in 2016. When evaluating model discriminative quality across time, the meaningful metric is **lift over that year's base rate** ($\\text{Lift} = \\text{PR-AUC} / \\pi$):")
    p()
    p(r"| Model | 2016 PR-AUC | 2016 Base Rate | 2016 Lift | 2016 ROC-AUC | 2017 PR-AUC | 2017 Base Rate | 2017 Lift | 2017 ROC-AUC |")
    p("| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |")
    base_2016 = 0.04152002231855444
    base_2017 = 0.009477315805980937
    for mname in ["base_rate", "rule_looped", "rule_count", "rule_income", "logistic_regression", "decision_tree", "deep_mlp", "random_forest", "xgboost"]:
        mdata = temp_models[mname]
        m16 = mdata["metrics_2016"]
        m17 = mdata["metrics_2017"]
        lift16 = m16['pr_auc'] / base_2016
        lift17 = m17['pr_auc'] / base_2017
        p(f"| `{mname}` | {m16['pr_auc']:.6f} | {base_2016:.6f} | **{lift16:.2f}x** | {m16['roc_auc']:.6f} | {m17['pr_auc']:.6f} | {base_2017:.6f} | **{lift17:.2f}x** | {m17['roc_auc']:.6f} |")
    p()
    p("When evaluated as lift over each cohort's respective base rate, model discrimination is stable across both years: `rule_income` provides exactly 1.12x lift in both 2016 and 2017; `random_forest` achieves 1.21x lift in 2016 and 1.25x in 2017; `xgboost` achieves 1.26x in 2016 and 1.17x in 2017; and `deep_mlp` achieves 1.09x in 2016 and 1.04x in 2017. The apparent drop in raw PR-AUC between 2016 and 2017 is mathematically driven by the 77.2% reduction in positive class prevalence, rather than algorithmic degradation.")
    p()
    p("#### Multi-Seed Stability for Stochastic Models (Seeds 42, 43, 44)")
    p("In accordance with §A1.4, stochastic models were evaluated across three training random seeds on the temporal split to measure algorithmic variance:")
    p()
    p(r"| Model | Seed 42 PR-AUC | Seed 43 PR-AUC | Seed 44 PR-AUC | Mean PR-AUC | Min PR-AUC | Max PR-AUC | Spread ($\Delta$) |")
    p("| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |")
    for mname in ["random_forest", "xgboost", "deep_mlp"]:
        stoch = temp_models[mname]["stochastic_seeds_summary"]
        p(f"| `{mname}` | {stoch['pr_aucs'][0]:.6f} | {stoch['pr_aucs'][1]:.6f} | {stoch['pr_aucs'][2]:.6f} | {stoch['mean_pr_auc']:.6f} | {stoch['min_pr_auc']:.6f} | {stoch['max_pr_auc']:.6f} | **{stoch['spread']:.6f}** |")
    p()
    p(r"All three models display tight seed convergence (spread $\le 0.00055$), confirming that random initialization variance is negligible compared to domain shift.")
    p()
    p("---")
    p()
    p("### 3.2 5-Fold Stratified Group K-Fold Cross-Validation")
    p("Evaluated across 5 folds grouped strictly by address (seed 42). Metrics are computed on pooled out-of-fold (OOF) predictions (2,916,697 rows, 20,849 positive addresses [41,413 positive rows], 1.420% natural prevalence). Confidence intervals were derived from 1,000 address-cluster bootstrap draws on the pooled OOF predictions.")
    p()
    p(r"| Model | Pooled OOF PR-AUC | 95% Bootstrap CI | Lift over Base Rate | Pooled OOF ROC-AUC | 95% Bootstrap CI | Pooled OOF Brier | Optimistic $\tau^*$ | Optimistic $F_1$ |")
    p("| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |")
    base_pi_cv = meta_p1["base_rate"]
    for mname in ["base_rate", "rule_looped", "rule_count", "rule_income", "logistic_regression", "decision_tree", "deep_mlp", "random_forest", "xgboost"]:
        mdata = cv_models[mname]
        tf = mdata["threshold_free_pooled_metrics"]
        boot = mdata["address_cluster_bootstrap"]
        pr_ci = boot["pr_auc"]
        roc_ci = boot["roc_auc"]
        br_ci = boot["brier_score"]
        lift_cv = tf["pr_auc"] / base_pi_cv
        opt = mdata.get("optimistic_tau_star_metrics", {})
        opt_tau = opt.get("tau_star", 0.5)
        opt_f1 = opt.get("metrics", {}).get("f1", tf.get("f1", 0.0))
        p(f"| **`{mname}`** | **{tf['pr_auc']:.6f}** | `[{pr_ci['ci_low']:.6f}, {pr_ci['ci_high']:.6f}]` | **{lift_cv:.2f}x** | {tf['roc_auc']:.6f} | `[{roc_ci['ci_low']:.6f}, {roc_ci['ci_high']:.6f}]` | {tf['brier_score']:.6f} | {opt_tau:.2f} | *{opt_f1:.4f}* |")
    p()
    p("> [!NOTE]")
    p("> **Per-Fold Cross-Validation Metrics Note**: Individual per-fold PR-AUC and ROC-AUC metrics were not stored in the evaluation checkpoints. In accordance with EVAL_PROTOCOL §A1.1 and scikit-learn standard practice for imbalanced group cross-validation, predictions were pooled across all 5 folds to evaluate unified out-of-fold discrimination and compute 1,000 address-cluster bootstrap draws on the full 2,916,697-row partition.")
    p()
    p("#### Grouped CV Effect Size Analysis")
    p("In Grouped CV, `logistic_regression` achieves **1.53x lift** (PR-AUC 0.0217), `decision_tree` achieves **2.39x lift** (PR-AUC 0.0339), `deep_mlp` achieves **4.98x lift** (PR-AUC 0.0707), and tree ensembles (`random_forest`, `xgboost`) achieve **8.58x–8.60x lift** (PR-AUC ~0.122).")
    p()
    p("---")
    p()
    p("### 3.3 Leave-Family-Out Evaluation")
    p(r"Evaluated across the 6 eligible malware families ($\ge 100$ positive addresses) paired with the shared 20% held-out white address cohort (522,000+ addresses, 575,000+ rows). Confidence intervals were computed via 1,000 address-cluster bootstrap draws.")
    p()
    p("#### Leave-Family-Out Cross-Family Summary Table")
    p()
    p("| Malware Family | Base Rate | Pos Addrs | Pos Rows | Model | PR-AUC (Point) | 95% Bootstrap CI | Lift over Base Rate | ROC-AUC |")
    p("| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |")
    lfo_models_order = ["base_rate", "rule_looped", "rule_count", "rule_income", "logistic_regression", "xgboost"]
    for fam_name in lfo["eligible_families"]:
        fam_d = lfo["families"][fam_name]
        f_stat = fam_d["split_stats"]["test"]
        fam_base = f_stat["base_rate"]
        addrs = f_stat["pos_addresses"]
        rows = f_stat["pos_rows"]
        for mod in lfo_models_order:
            mdata = fam_d["models"][mod]
            boot = mdata["address_cluster_bootstrap"]["pr_auc"]
            fam_lift = mdata["pr_auc"] / fam_base
            p(f"| `{fam_name}` | {fam_base*100:.3f}% | {addrs:,} | {rows:,} | `{mod}` | {mdata['pr_auc']:.6f} | `[{boot['ci_low']:.6f}, {boot['ci_high']:.6f}]` | **{fam_lift:.2f}x** | {mdata['roc_auc']:.4f} |")
    p()
    p("#### Detailed Per-Family Breakdown")
    p()
    for fam_name in lfo["eligible_families"]:
        fam_d = lfo["families"][fam_name]
        f_stat = fam_d["split_stats"]["test"]
        fam_base = f_stat["base_rate"]
        p(f"##### Family: `{fam_name}` (Test Positives: {f_stat['pos_addresses']:,} Addrs [{f_stat['pos_rows']:,} Rows], Base Rate: {fam_base*100:.4f}%)")
        p()
        p(r"| Model | PR-AUC (Point) | PR-AUC 95% Bootstrap CI | Lift over Base Rate | ROC-AUC | Brier Score | Test Recall (at $\tau=0.5$) | Test Precision | Test $F_1$ |")
        p("| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |")
        for mname, mdata in fam_d["models"].items():
            boot = mdata["address_cluster_bootstrap"]["pr_auc"]
            fam_lift = mdata["pr_auc"] / fam_base
            p(f"| `{mname}` | **{mdata['pr_auc']:.6f}** | `[{boot['ci_low']:.6f}, {boot['ci_high']:.6f}]` | **{fam_lift:.2f}x** | {mdata['roc_auc']:.4f} | {mdata['brier_score']:.4f} | {mdata['recall']:.4f} | {mdata['precision']:.4f} | {mdata['f1']:.4f} |")
        p()
    p("---")
    p()
    p("## 4. Pre-Registered Amendment 2 §A2.2 Decision Gate Verdict")
    p()
    p("Amendment 2 §A2.2 specifies the formal mathematical condition for claiming convincing outperformance before results were observed:")
    p()
    p(r"$$\text{CI}_{\text{low}}(\text{candidate}) > \text{CI}_{\text{high}}(\text{best\_baseline})$$")
    p()
    p("A model is designated **'Better overall'** only if this condition holds on **BOTH** the 5-Fold Stratified Group K-Fold split AND the Forward Temporal Holdout split. If a model passes on only one split, it is designated: *'Split-specific improvement; fails cross-regime superiority criterion. Generalization not established.'*")
    p()
    p("### 4.1 Temporal Holdout Decision Gate")
    p("- **Baselines Evaluated**: `base_rate`, `rule_looped`, `rule_count`, `rule_income`, `logistic_regression`")
    p(r"- **Best Baseline**: **`rule_income`** with PR-AUC 95% CI upper bound $\text{CI}_{\text{high}} = \mathbf{0.029129}$ (mean 0.028655)")
    p()
    p(r"| Candidate Model | $\text{CI}_{\text{low}}(\text{Candidate})$ | $\text{CI}_{\text{high}}(\text{Best Baseline})$ | Margin ($\Delta$) | Temporal Outperformance Verdict |")
    p("| :--- | :--- | :--- | :--- | :--- |")
    p("| **`decision_tree`** | 0.027347 | 0.029129 | -0.001782 | **FAIL** (Lower CI bound overlaps baseline) |")
    p("| **`deep_mlp`** | 0.026655 | 0.029129 | -0.002474 | **FAIL** (Lower CI bound overlaps baseline) |")
    p("| **`random_forest`** | 0.030737 | 0.029129 | **+0.001608** | **PASS** (Strictly exceeds best baseline) |")
    p("| **`xgboost`** | 0.031136 | 0.029129 | **+0.002007** | **PASS** (Strictly exceeds best baseline) |")
    p()
    p("### 4.2 5-Fold Grouped Cross-Validation Decision Gate")
    p("- **Baselines Evaluated**: `base_rate`, `rule_looped`, `rule_count`, `rule_income`, `logistic_regression`")
    p(r"- **Best Baseline**: **`logistic_regression`** with PR-AUC 95% CI upper bound $\text{CI}_{\text{high}} = \mathbf{0.023356}$ (mean 0.021757)")
    p()
    p(r"| Candidate Model | $\text{CI}_{\text{low}}(\text{Candidate})$ | $\text{CI}_{\text{high}}(\text{Best Baseline})$ | Margin ($\Delta$) | Grouped CV Outperformance Verdict |")
    p("| :--- | :--- | :--- | :--- | :--- |")
    p("| **`decision_tree`** | 0.032324 | 0.023356 | **+0.008967** | **PASS** (Strictly exceeds best baseline) |")
    p("| **`deep_mlp`** | 0.066984 | 0.023356 | **+0.043628** | **PASS** (Strictly exceeds best baseline) |")
    p("| **`random_forest`** | 0.116926 | 0.023356 | **+0.093569** | **PASS** (Strictly exceeds best baseline) |")
    p("| **`xgboost`** | 0.116774 | 0.023356 | **+0.093417** | **PASS** (Strictly exceeds best baseline) |")
    p()
    p("### 4.3 Overall Pre-Registered Designations & Honest Scientific Interpretation")
    p()
    p("| Candidate Model | Temporal Verdict | Grouped CV Verdict | Final Protocol Designation |")
    p("| :--- | :--- | :--- | :--- |")
    p("| **`decision_tree`** | FAIL | PASS | **Split-specific improvement; fails cross-regime superiority criterion. Generalization not established.** |")
    p("| **`deep_mlp`** | FAIL | PASS | **Split-specific improvement; fails cross-regime superiority criterion. Generalization not established.** |")
    p("| **`random_forest`** | PASS | PASS | **Better overall (passes both Temporal and Grouped CV)** |")
    p("| **`xgboost`** | PASS | PASS | **Better overall (passes both Temporal and Grouped CV)** |")
    p()
    p("> [!CAUTION]")
    p("> **Honest Scientific Interpretation & Operational Metrics**:")
    p("> 1. **Confidence Interval Statement Only**: The designation 'Better overall' for Random Forest and XGBoost is strictly a formal mathematical property of non-overlapping 95% bootstrap confidence intervals on test PR-AUC. It does NOT mean the models are 'effective', 'accurate', or capable of reliable autonomous ransomware detection.")
    p("> 2. **Small Temporal Margin**: The absolute performance gain on temporal holdout is very small: XGBoost achieves PR-AUC **0.0318 vs. 0.0256 base rate** (+0.0062 absolute margin above base rate, +0.0031 above single-feature income heuristic).")
    p("> 3. **Operational Threshold Numbers (Validated vs Oracle)**:")
    p(r">    - **Random Forest**: At validated $\tau^* = 0.37$: Precision = **3.36%**, Recall = **82.22%**, False-Alarm Share = **96.64%** ($F_1 = 0.0645$). At oracle $\tau_{\text{oracle}} = 0.49$: Precision = **3.61%**, Recall = **64.38%**, False-Alarm Share = **96.39%** ($F_1 = 0.0684$).")
    p(r">    - **XGBoost**: At validated $\tau^* = 0.74$: Precision = **3.01%**, Recall = **7.96%**, False-Alarm Share = **96.99%** ($F_1 = 0.0437$, below flag-everything). At oracle $\tau_{\text{oracle}} = 0.56$: Precision = **3.65%**, Recall = **58.03%**, False-Alarm Share = **96.35%** ($F_1 = 0.0686$).")
    p(r">    - **Deep MLP**: At validated $\tau^* = 0.03$: Precision = **1.87%**, Recall = **11.55%**, False-Alarm Share = **98.13%** ($F_1 = 0.0322$, below flag-everything). At oracle $\tau_{\text{oracle}} = 0.01$: Precision = **3.25%**, Recall = **71.75%**, False-Alarm Share = **96.75%** ($F_1 = 0.0622$).")
    p("> 4. **Sampling Uncertainty Only**: All reported bootstrap confidence intervals reflect evaluation sampling variability only across address clusters within the test set. They do not capture training sample variance, seed variance, or temporal distribution shift.")
    p()
    p("---")
    p()
    p("## 5. Technical Explanations of Baseline Artifacts")
    p()
    p("### 5.1 Base Rate Grouped CV Pooling Artifact (ROC-AUC 0.4864 / PR-AUC 0.01375)")
    p("In Grouped CV, `base_rate` predicts a constant $\\pi_{\\text{train}, k}$ for each fold $k$. Within each fold, ROC-AUC is exactly $0.5$ and PR-AUC equals that fold's prevalence. However, when pooling all 2.9M out-of-fold predictions into a single array, the pooled ROC-AUC dips to **0.4864** and PR-AUC to **0.01375** (below global prevalence 0.01420).")
    p()
    p("**Root Cause Verification**: Because total positive addresses (20,849) are partitioned across folds, a fold with an above-average validation positive rate necessarily has a below-average training positive rate. Consequently:")
    p("- Fold 4 had the highest validation prevalence ($1.520\\%$) but the lowest training prevalence ($1.395\\%$), assigning its validation samples the lowest predicted constant.")
    p("- Fold 2 had the lowest validation prevalence ($1.334\\%$) but the highest training prevalence ($1.441\\%$), assigning its validation samples the highest predicted constant.")
    p("When pooled, the 5 constant score levels create a slight inverse ranking across folds, mathematically causing the pooled ROC-AUC to dip below 0.5.")
    p()
    p("### 5.2 Rule Looped Temporal Sign Inversion (ROC-AUC 0.4772)")
    p("On the temporal split, `rule_looped` achieves ROC-AUC **0.4772** (< 0.50), performing worse than chance.")
    p()
    p("**Observed Data Relationship (Descriptive Only)**:")
    p("- On 2011–2014 training data: 16.92% of ransomware address-day records had `looped > 0` vs. 13.65% of benign records. The decision stump learned threshold `looped > 0.5` with positive direction (`>`), assigning higher risk to records with loops.")
    p("- On 2016–2017 test data: Only **5.30%** of ransomware address-day records had `looped > 0`, whereas **10.09%** of benign records had `looped > 0`.")
    p("Benign white address-day records in 2016–2017 looped nearly twice as often as ransomware records. Because the model learned higher risk for `looped > 0.5`, it systematically assigned higher risk scores to benign records in 2016–2017, inverting the discriminator.")
    p()
    p("### 5.3 Brier Score Comparability Note (§A3.4)")
    p("For models trained with `class_weight='balanced'` or subsampling without post-hoc probability calibration, predicted scores are uncalibrated ranking scores centered near $0.5$ rather than calibrated posterior probabilities matching natural prevalence ($~0.025$). Consequently, uncalibrated models have higher Brier scores (~0.16–0.33) than a constant prevalence predictor ($BS \\approx 0.025$). **Brier scores across uncalibrated models cannot be compared with base-rate Brier or across weighting schemes.**")
    p()
    p("---")
    p()
    p("## 6. Operational Interruption, Recovery & Thermal History")
    p()
    p("### 6.1 Phase 1 Execution Timeline")
    p("- **Run 1 (`artifacts/eval_full_clean`)**: Started 2026-10-13 02:10:17 EDT. Machine experienced an unclean power event / reboot between 05:34:51 and 11:14:10 EDT (0 OOM events in journal). Completed 8 temporal checkpoints strictly preserved.")
    p("- **Phase 1 Segment 1 (`artifacts/eval_full_phase1`)**: Launched 2026-10-13 14:37:42 EDT under PID 104654 with `systemd-inhibit`. Stopped at 15:43:24 EDT after 14 checkpoints due to parent tool session disconnect (SIGHUP on foreground `pts/1`). Active compute time: **65m 42s (3,942 s)**.")
    p("- **Phase 1 Segment 2**: Resumed 2026-10-14 14:41:46 EDT under PID 87972 via `systemd-inhibit`. Skipped all 14 checkpoints, finished all 53 units at 14:54:46 EDT. Active compute time: **13m 00s (780 s)**.")
    p("- **Total Phase 1 Active Compute Time**: **78m 42s (4,722 s / 1.312 hours)** (well below the 2.30h stop rule). Thermal max: 89°C.")
    p()
    p("### 6.2 Phase 2 Execution Timeline")
    p("- **Launch**: 2026-10-14 16:11:28 EDT under PID 132805 with `systemd-inhibit` and operational parameter `threads=1`.")
    p("- **Thermal Event & Pause**: Initial startup spiked package temperature to +97°C. Paused immediately via `kill -STOP 132805` at 16:11:56 EDT, allowed to cool to +64°C, resumed via `kill -CONT 132805` at 16:12:24 EDT (28-second pause).")
    p("- **Temporal Completion**: 16:43:41 EDT (32m 13s).")
    p("- **Grouped CV Completion**: 18:23:45 EDT (95m 08s).")
    p("- **Total Phase 2 Active Compute Time**: **7,937 seconds (2.20 hours)** (well below the 2.34h / 8,421.6s stop rule).")
    p("- **Model Immutability Check**: All 14 files in `exported_models/` confirmed byte-for-byte identical.")
    p()
    p("### 6.3 Partition Hash Verification")
    p("- **5-Fold Stratified Group K-Fold Partition Hash**: SHA-256 of int32 array:")
    p("  `7e3e38598a6b06e32436ef248578db5a186538126c347f1cb6ce343ec3bdbaa8`")
    p("- Determinism verified by test `tests/test_training.py::test_same_seed_reproducibility`.")
    p()
    p("---")
    p()
    p("## 7. Critical Scientific Analysis: What These Numbers Do Not Show")
    p()
    p("1. **Minimal Absolute Real-World Utility (The 97% False Alarm Reality)**: Although Random Forest and XGBoost statistically outperform `rule_income`, their absolute test PR-AUC is **0.0318 vs. 0.0256 base rate**. Over 96% of address-day records flagged at operational decision thresholds are false alarms.")
    p("2. **The Illusion of Cross-Validation Performance**: In Grouped CV, models achieve PR-AUCs exceeding **0.122** and ROC-AUCs exceeding **0.82**. However, cross-validation pools address-day records across all years, allowing models to recognize contemporary cashout patterns from the same active malware campaigns across distinct addresses. When forced to generalize to unobserved future campaigns, this apparent advantage drops to PR-AUC ~0.0318.")
    p("3. **Institutional Labeling Shifts vs. True Behavioral Signatures**: As documented in §2.3, 2011–2014 training positives derive almost entirely from Padua (`CryptoWall`) and Montreal (`CryptoLocker`), whereas 2016–2017 test positives derive from Princeton (`Cerber`, `Locky`). The models may simply be detecting the idiosyncratic clustering artifacts of the Padua/Montreal scraping pipelines rather than invariant ransomware behavior.")
    p(r"4. **Severe Temporal Non-Stationarity & Threshold Invalidation**: Setting decision thresholds on 2015 validation data proved catastrophic: XGBoost's $\tau^*$ threshold reduced test recall to **7.96%** with false-alarm share of **96.99%** (F1 0.0437, below the trivial flag-everything rule of 0.04998). Static decision thresholds in cryptocurrency environments degrade rapidly.")
    p("5. **Absence of True Graph Topology and Peel-Chain Tracking**: The tabular features in BitcoinHeist represent simple 24-hour summary heuristics extracted from an address's immediate transaction tree. They contain **zero temporal graph topology, zero multi-hop peel chain dynamics, and zero address clustering graph representations**.")
    p()
    p("---")
    p("*Report generated automatically from Phase 1 and Phase 2 manifests under docs/EVAL_PROTOCOL_engine_w.md.*")

    output_path = Path("docs/EVAL_REPORT_engine_w.md")
    with open(output_path, "w", encoding="utf-8") as f:
        f.write("\n".join(report_lines) + "\n")

    print(f"Complete Evaluation Report written to {output_path} ({len(report_lines)} lines, {output_path.stat().st_size} bytes)")

if __name__ == "__main__":
    generate_report()
