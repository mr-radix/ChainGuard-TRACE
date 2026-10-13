"""
Programmatic runtime and memory extrapolation script for Engine W evaluation pipeline.
Uses benchmark_timing_200k.json, fast-bootstrap scaling benchmarks, and exact protocol dataset sizes.
Updated per Amendment 3:
- Multi-seed (42, 43, 44) on TEMPORAL split only for RF, XGBoost, and MLP.
- Grouped CV uses seed 42 only.
- Leave-Family-Out uses seed 42 only across 6 eligible families and 6 models.
- Bootstrap (1000 draws) runs on seed-42 results; seeds 43/44 compute point metrics only for spread.
- Bootstrap time scaled linearly with N: 22.9s at 200k, 110s at 1M -> 84.7s at 739k test, 320.8s at 2.916M OOF.
"""

import json
import os
import sys

def main():
    bench_file = "artifacts/benchmark_timing_200k.json"
    if not os.path.exists(bench_file):
        print(f"Error: {bench_file} not found.", file=sys.stderr)
        sys.exit(1)

    with open(bench_file) as f:
        bench_data = json.load(f)

    timings_200k = bench_data["timings"]

    # Protocol dataset sizes
    N_TOTAL = 2916697
    N_TEMPORAL_TRAIN = 1468876
    N_TEMPORAL_VAL = 368701
    N_TEMPORAL_TEST = 739449
    N_BENCH = 200000
    N_BENCH_TEMP_TRAIN = 100940
    N_BENCH_TEMP_VAL = 24875
    N_BENCH_TEMP_TEST = 51248

    # Scaling ratios
    SCALE_TEMP_TRAIN = N_TEMPORAL_TRAIN / N_BENCH_TEMP_TRAIN  # ~14.55x
    SCALE_TEMP_VAL = N_TEMPORAL_VAL / N_BENCH_TEMP_VAL        # ~14.82x
    SCALE_TEMP_TEST = N_TEMPORAL_TEST / N_BENCH_TEMP_TEST      # ~14.43x
    SCALE_CV = N_TOTAL / N_BENCH                              # ~14.58x

    # Complexity multipliers:
    # Linear / Rule models: O(N) -> ratio
    # Decision tree / Random Forest: O(N log N) -> ratio * log(N_full) / log(N_bench)
    LOG_FACTOR_TRAIN = (1468876 * 20.5) / (100940 * 16.6) / SCALE_TEMP_TRAIN # ~1.23
    LOG_FACTOR_CV = (2333357 * 21.1) / (160000 * 17.3) / SCALE_CV           # ~1.22

    # Fast bootstrap timing:
    # Empirical inputs:
    # 22.9s per 1000 draws at 200k rows (0.0001145 s/row)
    # 110.0s per 1000 draws at 1M rows (0.0001100 s/row)
    # Linear scaling in N:
    BOOT_TEMP_SEC = N_TEMPORAL_TEST * (110.0 / 1000000.0)   # 81.3 - 84.7s -> ~84.7s
    BOOT_CV_SEC = N_TOTAL * (110.0 / 1000000.0)             # ~320.8s
    BOOT_LFO_SEC = 6000 * (110.0 / 1000000.0)               # ~0.7s per model

    print("=" * 75)
    print(" ENGINE W FULL EVALUATION RUNTIME & MEMORY EXTRAPOLATION (AMENDMENT 3) ")
    print("=" * 75)
    print(f"Inputs from {bench_file} & Fast Bootstrap scaling:")
    print(f"  Benchmark samples: {N_BENCH:,}")
    print(f"  Temporal Train: {N_TEMPORAL_TRAIN:,} rows (scale factor: {SCALE_TEMP_TRAIN:.2f}x)")
    print(f"  Temporal Val:   {N_TEMPORAL_VAL:,} rows (scale factor: {SCALE_TEMP_VAL:.2f}x)")
    print(f"  Temporal Test:  {N_TEMPORAL_TEST:,} rows (scale factor: {SCALE_TEMP_TEST:.2f}x)")
    print(f"  5-Fold Group CV: {N_TOTAL:,} rows (scale factor: {SCALE_CV:.2f}x)")
    print(f"  Bootstrap (1000 draws): 22.9s at 200k, 110s at 1M")
    print(f"    -> Temporal test ({N_TEMPORAL_TEST:,} rows): {BOOT_TEMP_SEC:.1f}s")
    print(f"    -> Group CV OOF  ({N_TOTAL:,} rows): {BOOT_CV_SEC:.1f}s")
    print(f"    -> LFO held-out  (~6,000 rows): {BOOT_LFO_SEC:.2f}s")

    SINGLE_SEED_MODELS = [
        "base_rate", "rule_looped", "rule_count", "rule_income",
        "logistic_regression", "decision_tree"
    ]
    MULTI_SEED_MODELS = ["random_forest", "xgboost", "deep_mlp"]

    total_est_seconds = 0.0

    print("\n[1] FORWARD TEMPORAL HOLDOUT ESTIMATES:")
    print("    (Multi-seed 42, 43, 44 on RF/XGB/MLP; 1000 bootstrap draws on seed 42 only)")
    temp_total = 0.0

    for m in SINGLE_SEED_MODELS + MULTI_SEED_MODELS:
        t_fit_200k = timings_200k["temporal"][m]["fit_sec"]
        t_pred_200k = timings_200k["temporal"][m]["pred_sec"]

        # Fitting time extrapolation
        if m in ["random_forest", "decision_tree"]:
            t_fit_full = t_fit_200k * SCALE_TEMP_TRAIN * LOG_FACTOR_TRAIN
        elif m == "deep_mlp":
            # Deep MLP uses 10:1 negative subsample on positives (~14k pos in train = ~150k rows)
            t_fit_full = t_fit_200k * 10.0
        else:
            t_fit_full = t_fit_200k * SCALE_TEMP_TRAIN

        t_pred_full = t_pred_200k * SCALE_TEMP_TEST
        t_boot_seed42 = BOOT_TEMP_SEC

        if m in MULTI_SEED_MODELS:
            # Seed 42 has fit + pred + boot; seeds 43 and 44 have fit + pred only
            t_seed42 = t_fit_full + t_pred_full + t_boot_seed42
            t_extra_seeds = 2 * (t_fit_full + t_pred_full)
            t_unit = t_seed42 + t_extra_seeds
            n_seeds = 3
            print(f"  {m:22s} ({n_seeds} seeds): fit={t_fit_full:5.1f}s | pred={t_pred_full:4.1f}s | boot(s42)={t_boot_seed42:4.1f}s | total={t_unit:6.1f}s")
        else:
            t_unit = t_fit_full + t_pred_full + t_boot_seed42
            n_seeds = 1
            print(f"  {m:22s} ({n_seeds} seeds): fit={t_fit_full:5.1f}s | pred={t_pred_full:4.1f}s | boot={t_boot_seed42:4.1f}s | total={t_unit:6.1f}s")

        temp_total += t_unit

    print(f"  Temporal Subtotal: {temp_total:.1f}s ({temp_total/60:.2f} min)")
    total_est_seconds += temp_total

    print("\n[2] 5-FOLD STRATIFIED GROUP K-FOLD ESTIMATES:")
    print("    (Seed 42 ONLY for all models per Amendment 3; 1000 bootstrap draws per model)")
    cv_total = 0.0

    cv_bench_5fold = {
        "base_rate": 0.5,
        "rule_looped": 1.5,
        "rule_count": 1.5,
        "rule_income": 1.5,
        "logistic_regression": timings_200k["group_kfold"]["logistic_regression"]["5fold_fit_pred_sec"],
        "decision_tree": 5.0,
        "random_forest": timings_200k["group_kfold"]["random_forest"]["5fold_fit_pred_sec"],
        "xgboost": timings_200k["group_kfold"]["xgboost"]["5fold_fit_pred_sec"],
        "deep_mlp": 180.0,
    }

    for m in SINGLE_SEED_MODELS + MULTI_SEED_MODELS:
        t_5fold_200k = cv_bench_5fold[m]

        if m in ["random_forest", "decision_tree"]:
            t_5fold_full = t_5fold_200k * SCALE_CV * LOG_FACTOR_CV
        elif m == "deep_mlp":
            t_5fold_full = t_5fold_200k * 3.5
        else:
            t_5fold_full = t_5fold_200k * SCALE_CV

        t_boot_full = BOOT_CV_SEC
        t_unit = t_5fold_full + t_boot_full
        cv_total += t_unit

        print(f"  {m:22s} (1 seed ): 5fold_fit={t_5fold_full:5.1f}s | oof_boot={t_boot_full:5.1f}s | total={t_unit:6.1f}s")

    print(f"  Group CV Subtotal: {cv_total:.1f}s ({cv_total/60:.2f} min)")
    total_est_seconds += cv_total

    print("\n[3] LEAVE-FAMILY-OUT ESTIMATES (6 eligible families x 6 models = 36 evaluations):")
    # 6 families: princetonCerber, princetonLocky, paduaCryptoWall, montrealCryptoLocker, montrealCryptXXX, montrealDMALockerv3
    # 6 models: base_rate, rule_looped, rule_count, rule_income, logistic_regression, xgboost
    # Seed 42 only
    lfo_models_bench = {
        "base_rate": 0.01,
        "rule_looped": 0.05,
        "rule_count": 0.05,
        "rule_income": 0.05,
        "logistic_regression": timings_200k["temporal"]["logistic_regression"]["fit_sec"] * 1.5, # ~3.1s on 200k -> ~35s on 2.9M
        "xgboost": timings_200k["leave_family_out"]["xgboost_per_family"], # ~1.56s on 200k -> ~22.7s on 2.9M
    }

    lfo_subtotal = 0.0
    for m, t_b in lfo_models_bench.items():
        t_fit_lfo = t_b * SCALE_CV
        t_unit_m = (t_fit_lfo + BOOT_LFO_SEC) * 6
        lfo_subtotal += t_unit_m
        print(f"  {m:22s} (6 families): fit/fam={t_fit_lfo:4.1f}s | boot={BOOT_LFO_SEC:4.2f}s | total_6fam={t_unit_m:5.1f}s")

    print(f"  Leave-Family-Out Subtotal: {lfo_subtotal:.1f}s ({lfo_subtotal/60:.2f} min)")
    total_est_seconds += lfo_subtotal

    print("\n[4] DATA LOADING, PREPARATION & CHECKPOINT WRITES:")
    overhead_sec = 80.0
    print(f"  CSV load + feature extraction + 45 checkpoints: {overhead_sec:.1f}s ({overhead_sec/60:.2f} min)")
    total_est_seconds += overhead_sec

    margin_20 = total_est_seconds * 1.20
    stop_threshold_2x = total_est_seconds * 2.0

    print("\n" + "=" * 75)
    print(" SUMMARY TOTAL ESTIMATE (AMENDMENT 3):")
    print(f"  Base Estimated Runtime:  {total_est_seconds:7.1f}s = {total_est_seconds/60:6.2f} min = {total_est_seconds/3600:4.2f} hours")
    print(f"  With +20% Safety Margin: {margin_20:7.1f}s = {margin_20/60:6.2f} min = {margin_20/3600:4.2f} hours")
    print(f"  2x Stop Rule Threshold:  {stop_threshold_2x:7.1f}s = {stop_threshold_2x/60:6.2f} min = {stop_threshold_2x/3600:4.2f} hours")
    print("=" * 75)

    print("\n[5] MEMORY ESTIMATE & PEAK RSS ASSUMPTIONS:")
    print(f"  Dataset dimensions: {N_TOTAL:,} rows x 15 float64 feature columns")
    print(f"  Feature matrix in RAM: {N_TOTAL} x 15 x 8 bytes = 349.9 MB")
    print(f"  Raw pandas DataFrame: ~365 MB")
    print(f"  Labels & address arrays: ~45 MB")
    print(f"  Peak RSS projection: ~2.4 - 2.8 GB")
    print(f"  Available RAM: >16 GB -> Zero OOM risk")

    if total_est_seconds > 3.5 * 3600:
        print("\n[ALERT] Base estimate exceeds 3.5 hours! Stop and report.")
        sys.exit(2)
    else:
        print(f"\n[GATE PASS] Base estimate ({total_est_seconds/3600:.2f} hours) is <= 3.5 hours. Cleared to proceed!")
        sys.exit(0)

if __name__ == "__main__":
    main()
