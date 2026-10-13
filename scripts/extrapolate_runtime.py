"""
Programmatic runtime and memory extrapolation script for Engine W evaluation pipeline.
Uses empirically measured full-scale profiling benchmarks (scripts/profile_units.py),
measured isolated MLP training costs (scripts/measure_mlp_cost.py), and exact dataset dimensions.

Updated per Amendment 5:
- Split into Phase 1 (8 models across Temporal, Grouped CV, Leave-Family-Out)
  and Phase 2 (deep_mlp, Temporal seed 42 only, legacy hyperparameters).
- Stochastic multi-seed loop reuses seed 42 main fit (eliminates 1 redundant RF/XGB fit).
- Multi-seed (42, 43, 44) on TEMPORAL split only for RF and XGBoost.
- Grouped CV uses seed 42 only across 8 models (Amendment 3).
- Leave-Family-Out uses seed 42 only across 6 eligible families and 6 models (Amendment 3).
- LFO test set holds out 20% of white addresses (~575k–585k rows per family), verified in profiling.
- Vectorized pd.Index.get_indexer mapping eliminates the list.index bottleneck (0.027s vs 56.8m).
- 5-Fold Stratified Group K-Fold split generation is precomputed ONCE outside model loop (660.6s).
- Fast bootstrap (1000 draws) empirically measured: 39.3s on Temporal (739k rows), 159.9s on CV (2.9M rows), 28.4s on LFO (584k rows).
"""

import os
import sys

def main():
    # Full dataset protocol dimensions
    N_TOTAL = 2916697
    N_TEMPORAL_TRAIN = 1468876
    N_TEMPORAL_VAL = 360648
    N_TEMPORAL_TEST = 739449
    N_LFO_TEST_AVG = 584000

    print("=" * 75)
    print(" ENGINE W FULL EVALUATION RUNTIME & MEMORY EXTRAPOLATION (AMENDMENT 5) ")
    print("=" * 75)
    print("Empirical profiling benchmarks on 2,916,697 rows:")
    print(f"  Temporal Train: {N_TEMPORAL_TRAIN:,} rows | Val: {N_TEMPORAL_VAL:,} rows | Test: {N_TEMPORAL_TEST:,} rows")
    print(f"  Grouped CV:     {N_TOTAL:,} rows across 5 StratifiedGroupKFold partitions")
    print(f"  LFO held-out:   ~{N_LFO_TEST_AVG:,} rows per family (20% unique white address holdout)")
    print(f"  Bootstrap (1000 draws, measured):")
    print(f"    - Temporal (739k rows): 39.3s")
    print(f"    - Grouped CV (2.9M rows): 159.9s")
    print(f"    - LFO held-out (~584k rows): 28.4s")

    # =========================================================================
    # PHASE 1 ESTIMATE (All 8 models except deep_mlp)
    # =========================================================================
    print("\n" + "#" * 75)
    print(" PHASE 1: ALL 8 MODELS EXCEPT DEEP_MLP (TEMPORAL + GROUPED CV + LFO)")
    print("#" * 75)

    SINGLE_SEED_MODELS_P1 = [
        "base_rate", "rule_looped", "rule_count", "rule_income",
        "logistic_regression", "decision_tree"
    ]
    MULTI_SEED_MODELS_P1 = ["random_forest", "xgboost"]

    p1_total_sec = 0.0

    # 1. Temporal Holdout (Phase 1)
    print("\n[1.1] FORWARD TEMPORAL HOLDOUT (Phase 1):")
    print("      (Seeds 42, 43, 44 on RF & XGB with s=42 reused; 1000 boot draws on seed 42 only)")
    temp_p1_total = 3.8 # Split preparation overhead (measured: 3.79s)

    temp_timings_p1 = {
        "base_rate":          {"fit": 0.01,  "pred": 0.01,  "eval": 0.5},
        "rule_looped":        {"fit": 0.01,  "pred": 0.01,  "eval": 0.5},
        "rule_count":         {"fit": 0.01,  "pred": 0.01,  "eval": 0.5},
        "rule_income":        {"fit": 0.01,  "pred": 0.01,  "eval": 0.5},
        "logistic_regression":{"fit": 4.5,   "pred": 0.2,   "eval": 0.5},
        "decision_tree":      {"fit": 2.0,   "pred": 0.2,   "eval": 0.5},
        "random_forest":      {"fit": 73.0,  "pred": 2.5,   "eval": 0.5},
        "xgboost":            {"fit": 16.5,  "pred": 1.0,   "eval": 0.5},
    }
    t_boot_temp = 39.3

    for m in SINGLE_SEED_MODELS_P1 + MULTI_SEED_MODELS_P1:
        t_fit = temp_timings_p1[m]["fit"]
        t_pred = temp_timings_p1[m]["pred"]
        t_eval = temp_timings_p1[m]["eval"]

        if m in MULTI_SEED_MODELS_P1:
            # Seed 42 has fit + pred + eval + boot; seeds 43 and 44 have extra fit + pred + eval
            t_seed42 = t_fit + t_pred + t_eval + t_boot_temp
            t_extra_seeds = 2 * (t_fit + t_pred + t_eval) # s=42 reused
            t_unit = t_seed42 + t_extra_seeds
            print(f"  {m:22s} (3 seeds): fit={t_fit:4.1f}s | pred={t_pred:3.1f}s | boot(s42)={t_boot_temp:4.1f}s | extra_seeds={t_extra_seeds:4.1f}s | total={t_unit:5.1f}s")
        else:
            t_unit = t_fit + t_pred + t_eval + t_boot_temp
            print(f"  {m:22s} (1 seed ): fit={t_fit:4.1f}s | pred={t_pred:3.1f}s | boot={t_boot_temp:4.1f}s | total={t_unit:5.1f}s")

        temp_p1_total += t_unit

    print(f"  Temporal Subtotal (Phase 1): {temp_p1_total:.1f}s ({temp_p1_total/60:.2f} min)")
    p1_total_sec += temp_p1_total

    # 2. Grouped CV (Phase 1: 8 models)
    print("\n[1.2] 5-FOLD STRATIFIED GROUP K-FOLD (Phase 1, 8 models):")
    print("      (Seed 42 ONLY; 5-fold splits prepared ONCE outside loop; 1000 boot draws on pooled OOF)")
    t_cv_folds_prep = 660.6 # Measured: 660.57s
    cv_p1_total = t_cv_folds_prep
    print(f"  [GroupKFold splits prep (1x)]: {t_cv_folds_prep:.1f}s ({t_cv_folds_prep/60:.2f} min)")

    cv_5fold_fit_pred_p1 = {
        "base_rate":          0.58,
        "rule_looped":        0.60,
        "rule_count":         0.60,
        "rule_income":        0.60,
        "logistic_regression": 27.5,
        "decision_tree":      15.0,
        "random_forest":      175.0,
        "xgboost":            100.0,
    }
    t_boot_cv = 159.9
    t_pooled_metrics = 3.7

    for m in SINGLE_SEED_MODELS_P1 + MULTI_SEED_MODELS_P1:
        t_5fold = cv_5fold_fit_pred_p1[m]
        t_unit = t_5fold + t_pooled_metrics + t_boot_cv
        cv_p1_total += t_unit
        print(f"  {m:22s} (1 seed ): 5fold_fit_pred={t_5fold:5.1f}s | oof_boot={t_boot_cv:5.1f}s | total={t_unit:5.1f}s")

    print(f"  Group CV Subtotal (Phase 1, prep + 8 models): {cv_p1_total:.1f}s ({cv_p1_total/60:.2f} min)")
    p1_total_sec += cv_p1_total

    # 3. Leave-Family-Out (Phase 1: 6 models x 6 families = 36 units)
    print("\n[1.3] LEAVE-FAMILY-OUT (Phase 1, 6 eligible families x 6 models = 36 evaluations):")
    print("      (Seed 42 ONLY; 1000 bootstrap draws per unit on ~584k held-out test rows)")
    t_lfo_split_prep = 7.5 * 6
    lfo_p1_total = t_lfo_split_prep
    print(f"  [LFO split generation (6 families)]: {t_lfo_split_prep:.1f}s")

    lfo_models_p1 = {
        "base_rate":          0.02,
        "rule_looped":        0.02,
        "rule_count":         0.02,
        "rule_income":        0.02,
        "logistic_regression": 5.2,
        "xgboost":            18.5,
    }
    t_boot_lfo = 28.4

    for m, t_fit_pred in lfo_models_p1.items():
        t_unit_per_fam = t_fit_pred + t_boot_lfo + 0.1
        t_unit_6fam = t_unit_per_fam * 6
        lfo_p1_total += t_unit_6fam
        print(f"  {m:22s} (6 families): fit_pred={t_fit_pred:4.1f}s | boot={t_boot_lfo:4.1f}s | unit/fam={t_unit_per_fam:4.1f}s | total_6fam={t_unit_6fam:5.1f}s")

    print(f"  Leave-Family-Out Subtotal (Phase 1): {lfo_p1_total:.1f}s ({lfo_p1_total/60:.2f} min)")
    p1_total_sec += lfo_p1_total

    # 4. Overhead Phase 1
    overhead_p1 = 25.0
    p1_total_sec += overhead_p1

    p1_margin_20 = p1_total_sec * 1.20
    p1_stop_threshold_2x = p1_total_sec * 2.0

    print("\n" + "=" * 75)
    print(" PHASE 1 RUNTIME SUMMARY TOTALS:")
    print(f"  Base Estimated Runtime:  {p1_total_sec:7.1f}s = {p1_total_sec/60:6.2f} min = {p1_total_sec/3600:4.2f} hours")
    print(f"  With +20% Safety Margin: {p1_margin_20:7.1f}s = {p1_margin_20/60:6.2f} min = {p1_margin_20/3600:4.2f} hours")
    print(f"  2x Stop Rule Threshold:  {p1_stop_threshold_2x:7.1f}s = {p1_stop_threshold_2x/60:6.2f} min = {p1_stop_threshold_2x/3600:4.2f} hours")
    print("=" * 75)

    # =========================================================================
    # PHASE 2 ESTIMATE (deep_mlp, Temporal Seed 42 Only)
    # =========================================================================
    print("\n" + "#" * 75)
    print(" PHASE 2: DEEP_MLP (TEMPORAL SEED 42 ONLY, EXACT HYPERPARAMETERS)")
    print("#" * 75)

    t_mlp_fit_measured = 2864.5 # Measured in scripts/measure_mlp_cost.py (47.74 min, 250 iters)
    t_mlp_pred_measured = 1.0
    t_mlp_boot = 39.3
    t_mlp_overhead = 30.0 # Data loading & temporal split prep

    p2_total_sec = t_mlp_fit_measured + t_mlp_pred_measured + t_mlp_boot + t_mlp_overhead
    p2_margin_20 = p2_total_sec * 1.20
    p2_stop_threshold_2x = p2_total_sec * 2.0

    print(f"  Data Loading & Split Prep: {t_mlp_overhead:.1f}s")
    print(f"  MLP Fit Time (measured 250 iters): {t_mlp_fit_measured:.1f}s ({t_mlp_fit_measured/60:.2f} min)")
    print(f"  MLP Predict & Val/Test Eval:       {t_mlp_pred_measured:.1f}s")
    print(f"  Temporal Bootstrap (1000 draws):   {t_mlp_boot:.1f}s")
    print("\n" + "=" * 75)
    print(" PHASE 2 RUNTIME SUMMARY TOTALS:")
    print(f"  Base Estimated Runtime:  {p2_total_sec:7.1f}s = {p2_total_sec/60:6.2f} min = {p2_total_sec/3600:4.2f} hours")
    print(f"  With +20% Safety Margin: {p2_margin_20:7.1f}s = {p2_margin_20/60:6.2f} min = {p2_margin_20/3600:4.2f} hours")
    print(f"  2x Stop Rule Threshold:  {p2_stop_threshold_2x:7.1f}s = {p2_stop_threshold_2x/60:6.2f} min = {p2_stop_threshold_2x/3600:4.2f} hours")
    print("=" * 75)

    print("\n[GATE CHECK]")
    if p1_total_sec > 3.5 * 3600:
        print(f"[FAIL] Phase 1 base estimate ({p1_total_sec/3600:.2f} h) exceeds 3.5 hours.")
        sys.exit(2)
    elif p2_total_sec > 3.5 * 3600:
        print(f"[FAIL] Phase 2 base estimate ({p2_total_sec/3600:.2f} h) exceeds 3.5 hours.")
        sys.exit(2)
    else:
        print(f"[GATE PASS] Phase 1 ({p1_total_sec/3600:.2f} h) and Phase 2 ({p2_total_sec/3600:.2f} h) both <= 3.5 hours. Cleared to proceed!")
        sys.exit(0)

if __name__ == "__main__":
    main()
