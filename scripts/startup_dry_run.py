import time
import numpy as np
import pandas as pd
from datetime import datetime

from src.training.data import (
    load_data,
    get_temporal_splits,
    get_group_kfold_splits,
    get_leave_family_out_splits,
    DEFAULT_FEATURE_COLS
)
from src.training.models import get_models
from src.training.evaluate import (
    compute_metrics,
    find_optimal_thresholds,
    compute_calibration_curve
)
from src.training.pipeline import map_subset_positions

def main():
    print("=" * 70)
    print("STARTUP FULL-SIZE DRY RUN: VERIFYING INDEX PREPARATION & FIRST UNIT SPEED")
    print(f"Timestamp: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 70)

    # 1. Dataset loading
    t0 = time.time()
    df_raw, X_features = load_data("Dataset/Bitcoin Heist Ransomware Address/BitcoinHeistData.csv")
    t_load = time.time() - t0
    print(f"[dry_run] Loaded full dataset: {len(df_raw):,} rows in {t_load:.2f}s")
    y_target = df_raw["is_ransomware"].values

    # 2. Temporal split & base_rate evaluation
    print("\n--- 1. Testing Full-Size Temporal Split (2.916M total, 739k test) ---")
    t0 = time.time()
    temp_splits = get_temporal_splits(df_raw)
    t_temp_prep = time.time() - t0
    print(f"  Temporal splits prepared in {t_temp_prep:.2f}s")

    train_idx = temp_splits["train_indices"]
    val_idx = temp_splits["val_indices"]
    test_idx = temp_splits["test_indices"]
    idx_2016 = temp_splits["test_2016_indices"]
    idx_2017 = temp_splits["test_2017_indices"]

    t0_unit = time.time()
    X_train, y_train = X_features.iloc[train_idx], y_target[train_idx]
    X_val, y_val = X_features.iloc[val_idx], y_target[val_idx]
    X_test, y_test = X_features.iloc[test_idx], y_target[test_idx]

    model = get_models(seed=42, y_train=y_train)["base_rate"]
    model.fit(X_train, y_train)
    p_val = model.predict_proba(X_val)[:, 1]
    thresh_info = find_optimal_thresholds(y_val, p_val)
    tau_star = thresh_info["tau_star"]

    p_test = model.predict_proba(X_test)[:, 1]
    test_metrics = compute_metrics(y_test, p_test, threshold=tau_star)

    # Vectorized subset index mapping
    t0_map = time.time()
    pos_2016 = map_subset_positions(test_idx, idx_2016)
    pos_2017 = map_subset_positions(test_idx, idx_2017)
    t_map = time.time() - t0_map

    metrics_2016 = compute_metrics(y_test[pos_2016], p_test[pos_2016], threshold=tau_star)
    metrics_2017 = compute_metrics(y_test[pos_2017], p_test[pos_2017], threshold=tau_star)
    calib = compute_calibration_curve(y_test, p_test)
    t_temp_unit_no_boot = time.time() - t0_unit

    print(f"  Vectorized mapping (739k elements): {t_map:.4f}s (2016: {len(pos_2016):,}, 2017: {len(pos_2017):,})")
    print(f"  Temporal first unit (fit+pred+thresh+eval+calib, without bootstrap): {t_temp_unit_no_boot:.3f}s")

    # 3. Grouped CV 5-fold split preparation
    print("\n--- 2. Testing Full-Size Grouped CV Split (2.916M total, 5 folds) ---")
    t0 = time.time()
    # Test our optimized one-time fold preparation
    folds = list(get_group_kfold_splits(df_raw, n_splits=5, seed=42))
    t_cv_prep = time.time() - t0
    print(f"  5-Fold Stratified Group K-Fold prepared in {t_cv_prep:.2f}s ({t_cv_prep/60:.2f} min)")

    t0_cv_unit = time.time()
    oof_probs = np.zeros(len(df_raw), dtype=float)
    for f_idx, (tr_idx, va_idx, stats) in enumerate(folds):
        m = get_models(seed=42, y_train=y_target[tr_idx])["base_rate"]
        m.fit(X_features.iloc[tr_idx], y_target[tr_idx])
        oof_probs[va_idx] = m.predict_proba(X_features.iloc[va_idx])[:, 1]
    cv_metrics = compute_metrics(y_target, oof_probs, threshold=0.5)
    t_cv_unit_no_boot = time.time() - t0_cv_unit
    print(f"  Grouped CV first unit (5-fold fit+pred on 2.9M, without bootstrap): {t_cv_unit_no_boot:.3f}s")

    # 4. Leave-Family-Out split preparation
    print("\n--- 3. Testing Full-Size Leave-Family-Out Split ---")
    t0 = time.time()
    lfo_gen = get_leave_family_out_splits(df_raw, seed=42)
    family, tr_idx, te_idx, stats = next(lfo_gen)
    t_lfo_prep = time.time() - t0
    print(f"  LFO family {family} prepared in {t_lfo_prep:.2f}s (Test: {len(te_idx):,} rows, Train: {len(tr_idx):,} rows)")

    t0_lfo_unit = time.time()
    m = get_models(seed=42, y_train=y_target[tr_idx])["base_rate"]
    m.fit(X_features.iloc[tr_idx], y_target[tr_idx])
    p_te = m.predict_proba(X_features.iloc[te_idx])[:, 1]
    lfo_metrics = compute_metrics(y_target[te_idx], p_te, threshold=0.5)
    t_lfo_unit_no_boot = time.time() - t0_lfo_unit
    print(f"  LFO first unit (fit+pred on ~584k, without bootstrap): {t_lfo_unit_no_boot:.3f}s")

    print("\n" + "=" * 70)
    print("STARTUP DRY RUN PASSED: ALL INDEX PREPARATION & FIRST UNITS VERIFIED")
    print("=" * 70)

if __name__ == "__main__":
    main()
