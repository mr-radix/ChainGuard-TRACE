import os
import sys
import time
import cProfile
import pstats
import io
import json
import numpy as np
import pandas as pd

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
    address_cluster_bootstrap,
    compute_calibration_curve,
)
from src.training.pipeline import save_checkpoint, NumpyEncoder

def profile_temporal_base_rate(df_raw, X_features, tmp_dir):
    print("=" * 60)
    print("PROFILING TEMPORAL BASE_RATE (FULL SIZE)")
    print("=" * 60)
    
    pr = cProfile.Profile()
    pr.enable()
    
    t0 = time.time()
    splits = get_temporal_splits(df_raw)
    t_split = time.time() - t0
    
    train_idx = splits["train_indices"]
    val_idx = splits["val_indices"]
    test_idx = splits["test_indices"]
    idx_2016 = splits["test_2016_indices"]
    idx_2017 = splits["test_2017_indices"]
    
    y_target = df_raw["is_ransomware"].values
    addresses = df_raw["address"].values
    
    t0 = time.time()
    X_train, y_train = X_features.iloc[train_idx], y_target[train_idx]
    X_val, y_val = X_features.iloc[val_idx], y_target[val_idx]
    X_test, y_test = X_features.iloc[test_idx], y_target[test_idx]
    test_addrs = addresses[test_idx]
    t_slice = time.time() - t0
    
    t0 = time.time()
    model = get_models(seed=42, y_train=y_train)["base_rate"]
    model.fit(X_train, y_train)
    t_fit = time.time() - t0
    
    t0 = time.time()
    p_val = model.predict_proba(X_val)[:, 1]
    t_pred_val = time.time() - t0
    
    t0 = time.time()
    thresh_info = find_optimal_thresholds(y_val, p_val)
    tau_star = thresh_info["tau_star"]
    tau_80 = thresh_info["tau_80"]
    t_thresh = time.time() - t0
    
    t0 = time.time()
    p_test = model.predict_proba(X_test)[:, 1]
    t_pred_test = time.time() - t0
    
    t0 = time.time()
    test_metrics_tau_star = compute_metrics(y_test, p_test, threshold=tau_star)
    test_metrics_tau_80 = compute_metrics(y_test, p_test, threshold=tau_80)
    oracle_thresh_info = find_optimal_thresholds(y_test, p_test)
    test_metrics_oracle = compute_metrics(y_test, p_test, threshold=oracle_thresh_info["tau_star"])
    t_metrics = time.time() - t0
    
    t0 = time.time()
    boot_res = address_cluster_bootstrap(
        y_true=y_test,
        y_prob=p_test,
        addresses=test_addrs,
        tau_star=tau_star,
        n_bootstraps=1000,
        seed=42
    )
    t_boot = time.time() - t0
    
    # Vectorized pd.Index.get_indexer mapping
    t0 = time.time()
    idxr_2016 = pd.Index(test_idx).get_indexer(idx_2016)
    pos_2016 = idxr_2016[idxr_2016 >= 0]
    idxr_2017 = pd.Index(test_idx).get_indexer(idx_2017)
    pos_2017 = idxr_2017[idxr_2017 >= 0]
    
    metrics_2016 = compute_metrics(y_test[pos_2016], p_test[pos_2016], threshold=tau_star)
    metrics_2017 = compute_metrics(y_test[pos_2017], p_test[pos_2017], threshold=tau_star)
    t_per_year = time.time() - t0
    
    t0 = time.time()
    calib_curve = compute_calibration_curve(y_test, p_test, n_bins=10)
    t_calib = time.time() - t0
    
    t0 = time.time()
    feat_imp = None
    if hasattr(model, "feature_importances_"):
        feat_imp = {col: float(imp) for col, imp in zip(DEFAULT_FEATURE_COLS, model.feature_importances_)}
    t_imp = time.time() - t0
    
    record = {
        "test_metrics_tau_star": test_metrics_tau_star,
        "test_metrics_tau_80": test_metrics_tau_80,
        "oracle_threshold_diagnostic": test_metrics_oracle,
        "address_cluster_bootstrap": boot_res,
        "metrics_2016": metrics_2016,
        "metrics_2017": metrics_2017,
        "calibration_curve": calib_curve,
        "feature_importance_diagnostic": feat_imp,
    }
    
    t0 = time.time()
    save_checkpoint(tmp_dir, "temporal_base_rate_profile", record)
    t_save = time.time() - t0
    
    pr.disable()
    
    print(f"Measured timings:")
    print(f"  Split preparation:       {t_split:.3f} s")
    print(f"  Feature slicing:         {t_slice:.3f} s")
    print(f"  Fit:                     {t_fit:.3f} s")
    print(f"  Predict val:             {t_pred_val:.3f} s")
    print(f"  Find thresholds:         {t_thresh:.3f} s")
    print(f"  Predict test:            {t_pred_test:.3f} s")
    print(f"  Compute metrics:         {t_metrics:.3f} s")
    print(f"  Address bootstrap (1000):{t_boot:.3f} s")
    print(f"  Per-year index+eval:     {t_per_year:.3f} s")
    print(f"  Calibration curve:       {t_calib:.3f} s")
    print(f"  Save checkpoint:         {t_save:.3f} s")
    print(f"  TOTAL UNIT TIME:         {t_slice + t_fit + t_pred_val + t_thresh + t_pred_test + t_metrics + t_boot + t_per_year + t_calib + t_save:.3f} s")
    
    s = io.StringIO()
    ps = pstats.Stats(pr, stream=s).sort_stats("cumulative")
    ps.print_stats(15)
    print("\nTop 15 cumulative-time entries (Temporal base_rate):")
    print(s.getvalue())

def profile_cv_base_rate(df_raw, X_features, tmp_dir):
    print("=" * 60)
    print("PROFILING GROUPED CV BASE_RATE (FULL SIZE, 5 FOLDS)")
    print("=" * 60)
    
    pr = cProfile.Profile()
    pr.enable()
    
    y_target = df_raw["is_ransomware"].values
    addresses = df_raw["address"].values
    
    t_start = time.time()
    oof_probs = np.zeros(len(df_raw), dtype=float)
    fold_summaries = []
    
    t0_folds = time.time()
    fold_i = 0
    for train_idx, val_idx, stats in get_group_kfold_splits(df_raw, n_splits=5, seed=42):
        fold_i += 1
        t0 = time.time()
        X_tr, y_tr = X_features.iloc[train_idx], y_target[train_idx]
        X_va = X_features.iloc[val_idx]
        t_slice = time.time() - t0
        
        t0 = time.time()
        m = get_models(seed=42, y_train=y_tr)["base_rate"]
        m.fit(X_tr, y_tr)
        t_fit = time.time() - t0
        
        t0 = time.time()
        oof_probs[val_idx] = m.predict_proba(X_va)[:, 1]
        t_pred = time.time() - t0
        
        fold_summaries.append(stats)
        print(f"  Fold {fold_i}: slice={t_slice:.3f}s, fit={t_fit:.3f}s, pred={t_pred:.3f}s")
    t_all_folds = time.time() - t0_folds
    
    t0 = time.time()
    pooled_metrics = compute_metrics(y_target, oof_probs, threshold=0.5)
    thresh_info = find_optimal_thresholds(y_target, oof_probs)
    tau_star = thresh_info["tau_star"]
    pooled_metrics_tau_star = compute_metrics(y_target, oof_probs, threshold=tau_star)
    t_metrics = time.time() - t0
    
    t0 = time.time()
    boot_res = address_cluster_bootstrap(
        y_true=y_target,
        y_prob=oof_probs,
        addresses=addresses,
        tau_star=tau_star,
        n_bootstraps=1000,
        seed=42
    )
    t_boot = time.time() - t0
    
    record = {
        "pooled_metrics": pooled_metrics,
        "pooled_metrics_tau_star": pooled_metrics_tau_star,
        "address_cluster_bootstrap": boot_res,
        "folds": fold_summaries
    }
    
    t0 = time.time()
    save_checkpoint(tmp_dir, "cv_base_rate_profile", record)
    t_save = time.time() - t0
    
    pr.disable()
    
    print(f"Measured timings:")
    print(f"  5 Folds total:           {t_all_folds:.3f} s")
    print(f"  Pooled metrics:          {t_metrics:.3f} s")
    print(f"  Bootstrap (1000, 2.9M):  {t_boot:.3f} s")
    print(f"  Save checkpoint:         {t_save:.3f} s")
    print(f"  TOTAL UNIT TIME:         {t_all_folds + t_metrics + t_boot + t_save:.3f} s")
    
    s = io.StringIO()
    ps = pstats.Stats(pr, stream=s).sort_stats("cumulative")
    ps.print_stats(15)
    print("\nTop 15 cumulative-time entries (Grouped CV base_rate):")
    print(s.getvalue())

def profile_lfo_base_rate(df_raw, X_features, tmp_dir):
    print("=" * 60)
    print("PROFILING LEAVE-FAMILY-OUT BASE_RATE (FULL SIZE, 1 FAMILY)")
    print("=" * 60)
    
    pr = cProfile.Profile()
    pr.enable()
    
    y_target = df_raw["is_ransomware"].values
    addresses = df_raw["address"].values
    
    t0 = time.time()
    gen = get_leave_family_out_splits(df_raw, seed=42)
    family, tr_idx, te_idx, stats = next(gen)
    t_split = time.time() - t0
    
    print(f"  Family: {family}, Test rows: {len(te_idx):,}, Train rows: {len(tr_idx):,}")
    
    t0 = time.time()
    X_tr, y_tr = X_features.iloc[tr_idx], y_target[tr_idx]
    X_te, y_te = X_features.iloc[te_idx], y_target[te_idx]
    test_addrs = addresses[te_idx]
    t_slice = time.time() - t0
    
    t0 = time.time()
    m = get_models(seed=42, y_train=y_tr)["base_rate"]
    m.fit(X_tr, y_tr)
    t_fit = time.time() - t0
    
    t0 = time.time()
    p_te = m.predict_proba(X_te)[:, 1]
    t_pred = time.time() - t0
    
    t0 = time.time()
    boot_res = address_cluster_bootstrap(
        y_true=y_te,
        y_prob=p_te,
        addresses=test_addrs,
        tau_star=0.5,
        n_bootstraps=1000,
        seed=42
    )
    t_boot = time.time() - t0
    
    t0 = time.time()
    m_eval = compute_metrics(y_te, p_te, threshold=0.5)
    m_eval["address_cluster_bootstrap"] = boot_res
    t_metrics = time.time() - t0
    
    t0 = time.time()
    save_checkpoint(tmp_dir, f"lfo_{family}_base_rate_profile", m_eval)
    t_save = time.time() - t0
    
    pr.disable()
    
    print(f"Measured timings:")
    print(f"  Split generation:        {t_split:.3f} s")
    print(f"  Feature slicing:         {t_slice:.3f} s")
    print(f"  Fit:                     {t_fit:.3f} s")
    print(f"  Predict:                 {t_pred:.3f} s")
    print(f"  Bootstrap (1000, ~580k): {t_boot:.3f} s")
    print(f"  Compute metrics:         {t_metrics:.3f} s")
    print(f"  Save checkpoint:         {t_save:.3f} s")
    print(f"  TOTAL UNIT TIME:         {t_slice + t_fit + t_pred + t_metrics + t_boot + t_save:.3f} s")
    
    s = io.StringIO()
    ps = pstats.Stats(pr, stream=s).sort_stats("cumulative")
    ps.print_stats(15)
    print(f"\nTop 15 cumulative-time entries (LFO base_rate for {family}):")
    print(s.getvalue())

def main():
    tmp_dir = "artifacts/profile_temp"
    os.makedirs(tmp_dir, exist_ok=True)
    
    print("[profile] Loading dataset...")
    t0 = time.time()
    df_raw, X_features = load_data("Dataset/Bitcoin Heist Ransomware Address/BitcoinHeistData.csv")
    print(f"[profile] Dataset loaded in {time.time() - t0:.2f}s ({len(df_raw):,} rows)")
    
    profile_temporal_base_rate(df_raw, X_features, tmp_dir)
    profile_cv_base_rate(df_raw, X_features, tmp_dir)
    profile_lfo_base_rate(df_raw, X_features, tmp_dir)

if __name__ == "__main__":
    main()
