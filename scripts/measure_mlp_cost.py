"""
Isolated timing measurement script for BalancedMLPClassifier.
Prints ONLY wall-clock timing, iterations, and threadpool configurations.
Zero metric reporting. Zero prediction saving.
"""

import time
import os
import threadpoolctl
import numpy as np
import pandas as pd
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.neural_network import MLPClassifier

from src.training.data import (
    load_data,
    get_temporal_splits,
    get_group_kfold_splits,
    DEFAULT_FEATURE_COLS
)
from src.training.models import BalancedMLPClassifier

def print_thread_info():
    info = threadpoolctl.threadpool_info()
    print("  Threadpool configuration:")
    for entry in info:
        print(f"    - api={entry.get('user_api')}, lib={entry.get('prefix')}, threads={entry.get('num_threads')}")
    print(f"  Env vars: OMP_NUM_THREADS={os.environ.get('OMP_NUM_THREADS')}, OPENBLAS_NUM_THREADS={os.environ.get('OPENBLAS_NUM_THREADS')}, MKL_NUM_THREADS={os.environ.get('MKL_NUM_THREADS')}")

def run_temporal_mlp(X_train, y_train, thread_limit=None):
    print("=" * 70)
    tag = f"TEMPORAL-TRAIN MLP (limit={thread_limit})" if thread_limit else "TEMPORAL-TRAIN MLP (default threads)"
    print(tag)
    print("=" * 70)
    
    if thread_limit:
        with threadpoolctl.threadpool_limits(limits=thread_limit):
            print_thread_info()
            clf = BalancedMLPClassifier(random_state=42, neg_pos_ratio=10)
            t0 = time.time()
            clf.fit(X_train, y_train)
            t_fit = time.time() - t0
    else:
        print_thread_info()
        clf = BalancedMLPClassifier(random_state=42, neg_pos_ratio=10)
        t0 = time.time()
        clf.fit(X_train, y_train)
        t_fit = time.time() - t0
        
    n_iter = clf.pipeline_.named_steps['clf'].n_iter_
    loss = clf.pipeline_.named_steps['clf'].loss_
    print(f"  Fit completed in: {t_fit:.2f} s ({t_fit/60:.2f} min)")
    print(f"  Iterations run:   {n_iter}")
    print(f"  Seconds per iter: {t_fit/max(1, n_iter):.3f} s/epoch")
    return t_fit, n_iter

def run_cv_mlp(X_train_fold, y_train_fold, thread_limit=None):
    print("=" * 70)
    tag = f"GROUPED-CV FOLD 1 MLP (limit={thread_limit})" if thread_limit else "GROUPED-CV FOLD 1 MLP (default threads)"
    print(tag)
    print("=" * 70)
    
    if thread_limit:
        with threadpoolctl.threadpool_limits(limits=thread_limit):
            print_thread_info()
            clf = BalancedMLPClassifier(random_state=42, neg_pos_ratio=10)
            t0 = time.time()
            clf.fit(X_train_fold, y_train_fold)
            t_fit = time.time() - t0
    else:
        print_thread_info()
        clf = BalancedMLPClassifier(random_state=42, neg_pos_ratio=10)
        t0 = time.time()
        clf.fit(X_train_fold, y_train_fold)
        t_fit = time.time() - t0
        
    n_iter = clf.pipeline_.named_steps['clf'].n_iter_
    print(f"  Fit completed in: {t_fit:.2f} s ({t_fit/60:.2f} min)")
    print(f"  Iterations run:   {n_iter}")
    print(f"  Seconds per iter: {t_fit/max(1, n_iter):.3f} s/epoch")
    return t_fit, n_iter

def main():
    print("Loading dataset for isolated timing probe...")
    t0 = time.time()
    df_raw, X_features = load_data("Dataset/Bitcoin Heist Ransomware Address/BitcoinHeistData.csv")
    y_target = df_raw["is_ransomware"].values
    print(f"Dataset loaded in {time.time()-t0:.2f}s ({len(df_raw):,} rows)")
    
    # 1. Temporal slice
    temp_splits = get_temporal_splits(df_raw)
    train_idx = temp_splits["train_indices"]
    X_train_temp = X_features.iloc[train_idx]
    y_train_temp = y_target[train_idx]
    
    n_pos_temp = int(np.sum(y_train_temp == 1))
    n_neg_sample_temp = n_pos_temp * 10
    print(f"\nTemporal train: total={len(train_idx):,}, pos={n_pos_temp:,}, 10:1 subsample size={n_pos_temp + n_neg_sample_temp:,}")
    
    # Run 1: Default threads
    t_temp_def, iter_temp_def = run_temporal_mlp(X_train_temp, y_train_temp, thread_limit=None)
    
    # Run 2: Thread limit = 4
    t_temp_lim, iter_temp_lim = run_temporal_mlp(X_train_temp, y_train_temp, thread_limit=4)
    
    # 2. CV fold 1 slice
    print("\nPreparing CV Fold 1...")
    cv_gen = get_group_kfold_splits(df_raw, n_splits=5, seed=42)
    cv_tr_idx, cv_val_idx, cv_stats = next(cv_gen)
    X_train_cv = X_features.iloc[cv_tr_idx]
    y_train_cv = y_target[cv_tr_idx]
    
    n_pos_cv = int(np.sum(y_train_cv == 1))
    n_neg_sample_cv = n_pos_cv * 10
    print(f"CV Fold 1 train: total={len(cv_tr_idx):,}, pos={n_pos_cv:,}, 10:1 subsample size={n_pos_cv + n_neg_sample_cv:,}")
    
    # Run 3: CV Fold with the faster thread setting
    best_limit = 4 if t_temp_lim < t_temp_def else None
    t_cv, iter_cv = run_cv_mlp(X_train_cv, y_train_cv, thread_limit=best_limit)
    
    print("\n" + "=" * 70)
    print("FINAL SUMMARY OF ISOLATED MLP TIMING PROBE")
    print("=" * 70)
    print(f"1. Temporal-Train (default threads, 12): {t_temp_def:.2f} s ({t_temp_def/60:.2f} min) | {iter_temp_def} iters")
    print(f"2. Temporal-Train (thread limit 4):     {t_temp_lim:.2f} s ({t_temp_lim/60:.2f} min) | {iter_temp_lim} iters")
    print(f"3. Grouped-CV Fold 1 (threads={best_limit}):   {t_cv:.2f} s ({t_cv/60:.2f} min) | {iter_cv} iters")

if __name__ == "__main__":
    main()
