"""
Programmatic runtime and memory extrapolation script for Engine W evaluation pipeline.
Uses empirically measured full-scale profiling benchmarks (scripts/profile_units.py)
and exact protocol dataset sizes.
Updated per Amendment 4:
- Multi-seed (42, 43, 44) on TEMPORAL split only for RF, XGBoost, and MLP.
- Grouped CV uses seed 42 only (Amendment 3).
- Leave-Family-Out uses seed 42 only across 6 eligible families and 6 models (Amendment 3).
- LFO test set holds out 20% of white addresses (~575k–585k rows per family), verified in profiling.
- Vectorized pd.Index.get_indexer mapping eliminates the list.index bottleneck (0.027s vs 56.8m).
- 5-Fold Stratified Group K-Fold split generation is precomputed ONCE outside model loop (660.6s).
- Fast bootstrap (1000 draws) empirically measured: 39.3s on Temporal (739k rows), 159.9s on CV (2.9M rows), 28.4s on LFO (584k rows).
"""

import json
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
    print(" ENGINE W FULL EVALUATION RUNTIME & MEMORY EXTRAPOLATION (AMENDMENT 4) ")
    print("=" * 75)
    print("Inputs from empirical full-scale profiler (profile_units.py) on 2,916,697 rows:")
    print(f"  Temporal Train: {N_TEMPORAL_TRAIN:,} rows | Val: {N_TEMPORAL_VAL:,} rows | Test: {N_TEMPORAL_TEST:,} rows")
    print(f"  Grouped CV:     {N_TOTAL:,} rows across 5 StratifiedGroupKFold partitions")
    print(f"  LFO held-out:   ~{N_LFO_TEST_AVG:,} rows per family (20% unique white address holdout)")
    print(f"  Bootstrap (1000 draws, measured):")
    print(f"    - Temporal (739k rows): 39.3s")
    print(f"    - Grouped CV (2.9M rows): 159.9s")
    print(f"    - LFO held-out (~584k rows): 28.4s")

    SINGLE_SEED_MODELS = [
        "base_rate", "rule_looped", "rule_count", "rule_income",
        "logistic_regression", "decision_tree"
    ]
    MULTI_SEED_MODELS = ["random_forest", "xgboost", "deep_mlp"]

    total_est_seconds = 0.0

    # ---------------------------------------------------------
    # 1. FORWARD TEMPORAL HOLDOUT
    # ---------------------------------------------------------
    print("\n[1] FORWARD TEMPORAL HOLDOUT ESTIMATES:")
    print("    (Multi-seed 42, 43, 44 on RF/XGB/MLP; 1000 bootstrap draws on seed 42 only)")
    temp_total = 3.8 # Split preparation overhead (measured: 3.79s)

    # Measured fit and predict seconds on 1.47M train / 739k test
    temp_timings = {
        "base_rate":          {"fit": 0.01,  "pred": 0.01,  "eval": 0.5},
        "rule_looped":        {"fit": 0.01,  "pred": 0.01,  "eval": 0.5},
        "rule_count":         {"fit": 0.01,  "pred": 0.01,  "eval": 0.5},
        "rule_income":        {"fit": 0.01,  "pred": 0.01,  "eval": 0.5},
        "logistic_regression":{"fit": 4.5,   "pred": 0.2,   "eval": 0.5},
        "decision_tree":      {"fit": 2.0,   "pred": 0.2,   "eval": 0.5},
        "random_forest":      {"fit": 26.0,  "pred": 2.5,   "eval": 0.5},
        "xgboost":            {"fit": 15.0,  "pred": 1.0,   "eval": 0.5},
        "deep_mlp":           {"fit": 45.0,  "pred": 1.0,   "eval": 0.5},
    }
    t_boot_temp = 39.3

    for m in SINGLE_SEED_MODELS + MULTI_SEED_MODELS:
        t_fit = temp_timings[m]["fit"]
        t_pred = temp_timings[m]["pred"]
        t_eval = temp_timings[m]["eval"]

        if m in MULTI_SEED_MODELS:
            # Seed 42 has fit + pred + eval + boot; seeds 43 and 44 have fit + pred + eval
            t_seed42 = t_fit + t_pred + t_eval + t_boot_temp
            t_extra_seeds = 2 * (t_fit + t_pred + t_eval)
            t_unit = t_seed42 + t_extra_seeds
            print(f"  {m:22s} (3 seeds): fit={t_fit:4.1f}s | pred={t_pred:3.1f}s | boot(s42)={t_boot_temp:4.1f}s | extra_seeds={t_extra_seeds:4.1f}s | total={t_unit:5.1f}s")
        else:
            t_unit = t_fit + t_pred + t_eval + t_boot_temp
            print(f"  {m:22s} (1 seed ): fit={t_fit:4.1f}s | pred={t_pred:3.1f}s | boot={t_boot_temp:4.1f}s | total={t_unit:5.1f}s")

        temp_total += t_unit

    print(f"  Temporal Subtotal: {temp_total:.1f}s ({temp_total/60:.2f} min)")
    total_est_seconds += temp_total

    # ---------------------------------------------------------
    # 2. 5-FOLD STRATIFIED GROUP K-FOLD
    # ---------------------------------------------------------
    print("\n[2] 5-FOLD STRATIFIED GROUP K-FOLD ESTIMATES:")
    print("    (Seed 42 ONLY; 5-fold splits prepared ONCE outside loop; 1000 boot draws on pooled OOF)")
    t_cv_folds_prep = 660.6 # Measured: 660.57s
    cv_total = t_cv_folds_prep
    print(f"  [GroupKFold splits prep (1x)]: {t_cv_folds_prep:.1f}s ({t_cv_folds_prep/60:.2f} min)")

    cv_5fold_fit_pred = {
        "base_rate":          0.58,
        "rule_looped":        0.60,
        "rule_count":         0.60,
        "rule_income":        0.60,
        "logistic_regression": 27.5,
        "decision_tree":      15.0,
        "random_forest":      175.0,
        "xgboost":            100.0,
        "deep_mlp":           250.0,
    }
    t_boot_cv = 159.9
    t_pooled_metrics = 3.7

    for m in SINGLE_SEED_MODELS + MULTI_SEED_MODELS:
        t_5fold = cv_5fold_fit_pred[m]
        t_unit = t_5fold + t_pooled_metrics + t_boot_cv
        cv_total += t_unit
        print(f"  {m:22s} (1 seed ): 5fold_fit_pred={t_5fold:5.1f}s | oof_boot={t_boot_cv:5.1f}s | total={t_unit:5.1f}s")

    print(f"  Group CV Subtotal (prep + 9 models): {cv_total:.1f}s ({cv_total/60:.2f} min)")
    total_est_seconds += cv_total

    # ---------------------------------------------------------
    # 3. LEAVE-FAMILY-OUT
    # ---------------------------------------------------------
    print("\n[3] LEAVE-FAMILY-OUT ESTIMATES (6 eligible families x 6 models = 36 evaluations):")
    print("    (Seed 42 ONLY; 1000 bootstrap draws per unit on ~584k held-out test rows)")
    t_lfo_split_prep = 7.5 * 6 # 7.5s per family x 6 families
    lfo_total = t_lfo_split_prep
    print(f"  [LFO split generation (6 families)]: {t_lfo_split_prep:.1f}s")

    lfo_models = {
        "base_rate":          0.02,
        "rule_looped":        0.02,
        "rule_count":         0.02,
        "rule_income":        0.02,
        "logistic_regression": 5.2,
        "xgboost":            18.5,
    }
    t_boot_lfo = 28.4

    for m, t_fit_pred in lfo_models.items():
        t_unit_per_fam = t_fit_pred + t_boot_lfo + 0.1
        t_unit_6fam = t_unit_per_fam * 6
        lfo_total += t_unit_6fam
        print(f"  {m:22s} (6 families): fit_pred={t_fit_pred:4.1f}s | boot={t_boot_lfo:4.1f}s | unit/fam={t_unit_per_fam:4.1f}s | total_6fam={t_unit_6fam:5.1f}s")

    print(f"  Leave-Family-Out Subtotal: {lfo_total:.1f}s ({lfo_total/60:.2f} min)")
    total_est_seconds += lfo_total

    # ---------------------------------------------------------
    # 4. OVERHEAD & CHECKPOINTS
    # ---------------------------------------------------------
    overhead_sec = 25.0
    print(f"\n[4] DATA LOADING, CHECKS & MANIFEST WRITE: {overhead_sec:.1f}s")
    total_est_seconds += overhead_sec

    margin_20 = total_est_seconds * 1.20
    stop_threshold_2x = total_est_seconds * 2.0

    print("\n" + "=" * 75)
    print(" SUMMARY TOTAL ESTIMATE (AMENDMENT 4):")
    print(f"  Base Estimated Runtime:  {total_est_seconds:7.1f}s = {total_est_seconds/60:6.2f} min = {total_est_seconds/3600:4.2f} hours")
    print(f"  With +20% Safety Margin: {margin_20:7.1f}s = {margin_20/60:6.2f} min = {margin_20/3600:4.2f} hours")
    print(f"  2x Stop Rule Threshold:  {stop_threshold_2x:7.1f}s = {stop_threshold_2x/60:6.2f} min = {stop_threshold_2x/3600:4.2f} hours")
    print("=" * 75)

    print("\n[5] MEMORY ESTIMATE & PEAK RSS ASSUMPTIONS:")
    print(f"  Dataset dimensions: {N_TOTAL:,} rows x 15 float64 feature columns")
    print(f"  Feature matrix in RAM: {N_TOTAL} x 15 x 8 bytes = 349.9 MB")
    print(f"  Raw pandas DataFrame: ~365 MB")
    print(f"  Peak RSS projection: ~2.4 - 2.8 GB (well within system available RAM)")

    if total_est_seconds > 3.5 * 3600:
        print("\n[ALERT] Base estimate exceeds 3.5 hours! Stop and report.")
        sys.exit(2)
    else:
        print(f"\n[GATE PASS] Base estimate ({total_est_seconds/3600:.2f} hours) is <= 3.5 hours. Cleared to proceed!")
        sys.exit(0)

if __name__ == "__main__":
    main()
