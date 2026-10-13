"""
Runtime and peak RSS measurement script for Engine W evaluation pipeline.
Evaluates on a 200k-row stratified-by-address subset to benchmark and extrapolate.
"""

import os
import sys
import time
import resource
from datetime import datetime
from typing import Dict, Any

import numpy as np
import pandas as pd
from sklearn.model_selection import StratifiedGroupKFold

from src.training.data import (
    verify_environment,
    load_data,
    get_group_kfold_splits,
    get_temporal_splits,
    get_leave_family_out_splits,
    DEFAULT_FEATURE_COLS,
    ELIGIBLE_FAMILIES,
)
from src.training.models import get_models
from src.training.evaluate import (
    compute_metrics,
    find_optimal_thresholds,
    address_cluster_bootstrap,
)


def get_peak_rss_mb() -> float:
    """Returns peak RSS in MB."""
    # On Linux, ru_maxrss is in kilobytes
    usage = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return usage / 1024.0


def main():
    print("=" * 70)
    print(" RUNTIME BENCHMARK ON 200K STRATIFIED-BY-ADDRESS SUBSET ")
    print("=" * 70)

    verify_environment()
    t_start_total = time.time()
    rss_start = get_peak_rss_mb()
    print(f"Initial Peak RSS: {rss_start:.2f} MB")

    data_path = "Dataset/Bitcoin Heist Ransomware Address/BitcoinHeistData.csv"
    bench_samples = 200000

    print(f"\n[1] Loading {bench_samples:,} rows from {data_path}...")
    t0 = time.time()
    df_raw, X_features = load_data(
        path_or_dir=data_path,
        sample_size=bench_samples,
        random_state=42
    )
    t_load = time.time() - t0
    y = df_raw['is_ransomware'].values
    addresses = df_raw['address'].values
    pos_count = int(y.sum())
    pos_addrs = df_raw[y == 1]['address'].nunique()

    print(f"Loaded {len(df_raw):,} rows in {t_load:.2f}s | Positives: {pos_count} ({pos_addrs} addrs, {y.mean()*100:.3f}%)")
    print(f"Peak RSS after loading: {get_peak_rss_mb():.2f} MB")

    timings: Dict[str, Dict[str, float]] = {
        "temporal": {},
        "group_kfold": {},
        "leave_family_out": {},
    }

    # =========================================================================
    # TEMPORAL SPLIT TIMINGS
    # =========================================================================
    print("\n[2] Benchmarking Forward Temporal Holdout...")
    t_split0 = time.time()
    temp_splits = get_temporal_splits(df_raw)
    t_split_prep = time.time() - t_split0

    tr_idx = temp_splits["train_indices"]
    va_idx = temp_splits["val_indices"]
    te_idx = temp_splits["test_indices"]
    te_addrs = addresses[te_idx]

    print(f"  Split sizes: Train={len(tr_idx):,}, Val={len(va_idx):,}, Test={len(te_idx):,} (prep: {t_split_prep:.3f}s)")

    X_tr, y_tr = X_features.loc[tr_idx], y[tr_idx]
    X_va, y_va = X_features.loc[va_idx], y[va_idx]
    X_te, y_te = X_features.loc[te_idx], y[te_idx]

    candidate_models = get_models(seed=42, y_train=y_tr)

    for m_name, model in candidate_models.items():
        t0 = time.time()
        model.fit(X_tr, y_tr)
        t_fit = time.time() - t0

        t0 = time.time()
        p_va = model.predict_proba(X_va)[:, 1]
        p_te = model.predict_proba(X_te)[:, 1]
        t_pred = time.time() - t0

        t0 = time.time()
        th_info = find_optimal_thresholds(y_va, p_va)
        m_test = compute_metrics(y_te, p_te, threshold=th_info["tau_star"])
        t_eval = time.time() - t0

        t0 = time.time()
        boot = address_cluster_bootstrap(y_te, p_te, te_addrs, tau_star=th_info["tau_star"], n_bootstraps=1000, seed=42)
        t_boot = time.time() - t0

        total_m = t_fit + t_pred + t_eval + t_boot
        timings["temporal"][m_name] = {
            "fit_sec": t_fit,
            "pred_sec": t_pred,
            "eval_sec": t_eval,
            "boot_1000_sec": t_boot,
            "total_sec": total_m,
        }
        print(f"  {m_name:22s}: fit={t_fit:6.2f}s | pred={t_pred:5.2f}s | boot1000={t_boot:5.2f}s | total={total_m:6.2f}s | PR-AUC={m_test['pr_auc']:.4f}")

    # =========================================================================
    # GROUP K-FOLD TIMINGS (Sample of 3 key models to benchmark scaling)
    # =========================================================================
    print("\n[3] Benchmarking 5-Fold Stratified Group K-Fold...")
    cv_models = ["logistic_regression", "random_forest", "xgboost"]
    for m_name in cv_models:
        t0 = time.time()
        oof_p = np.zeros(len(df_raw), dtype=float)
        for fold_tr, fold_va, stats in get_group_kfold_splits(df_raw, n_splits=5, seed=42):
            m = get_models(seed=42, y_train=y[fold_tr])[m_name]
            m.fit(X_features.iloc[fold_tr], y[fold_tr])
            oof_p[fold_va] = m.predict_proba(X_features.iloc[fold_va])[:, 1]
        t_cv_fit_pred = time.time() - t0

        t0 = time.time()
        boot = address_cluster_bootstrap(y, oof_p, addresses, tau_star=0.5, n_bootstraps=1000, seed=42)
        t_cv_boot = time.time() - t0

        total_cv = t_cv_fit_pred + t_cv_boot
        timings["group_kfold"][m_name] = {
            "5fold_fit_pred_sec": t_cv_fit_pred,
            "boot_1000_sec": t_cv_boot,
            "total_sec": total_cv,
        }
        print(f"  {m_name:22s}: 5-fold fit+pred={t_cv_fit_pred:6.2f}s | boot1000={t_cv_boot:5.2f}s | total={total_cv:6.2f}s")

    # =========================================================================
    # LEAVE-FAMILY-OUT TIMINGS (Top family benchmark)
    # =========================================================================
    print("\n[4] Benchmarking Leave-Family-Out (per family)...")
    lfo_gen = get_leave_family_out_splits(df_raw, seed=42)
    fam_name, tr_lfo, te_lfo, fam_stats = next(lfo_gen)
    t0 = time.time()
    m_xgb = get_models(seed=42, y_train=y[tr_lfo])["xgboost"]
    m_xgb.fit(X_features.loc[tr_lfo], y[tr_lfo])
    p_lfo = m_xgb.predict_proba(X_features.loc[te_lfo])[:, 1]
    m_res = compute_metrics(y[te_lfo], p_lfo)
    t_lfo_xgb = time.time() - t0
    timings["leave_family_out"]["xgboost_per_family"] = t_lfo_xgb
    print(f"  XGBoost on {fam_name}: {t_lfo_xgb:.2f}s")

    peak_rss = get_peak_rss_mb()
    total_wall = time.time() - t_start_total

    print("\n" + "=" * 70)
    print(f"BENCHMARK COMPLETED: Wall Time = {total_wall:.2f}s ({total_wall/60:.2f} min) | Peak RSS = {peak_rss:.2f} MB ({peak_rss/1024:.2f} GB)")
    print("=" * 70)

    # Print JSON summary
    import json
    with open("artifacts/benchmark_timing_200k.json", "w") as f:
        json.dump({
            "samples": bench_samples,
            "peak_rss_mb": peak_rss,
            "wall_sec": total_wall,
            "timings": timings,
        }, f, indent=2)


if __name__ == "__main__":
    main()
