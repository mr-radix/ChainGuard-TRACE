"""
Master evaluation and training pipeline CLI for Engine W.
Protocol specification: docs/EVAL_PROTOCOL_engine_w.md
"""

import os
import sys
import json
import time
import hashlib
import argparse
import subprocess
from datetime import datetime
from typing import Dict, Any, List, Optional, Tuple

import numpy as np
import pandas as pd
import joblib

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
    compute_calibration_curve,
    fit_platt_calibrator,
)

PROTOCOL_PATH = "docs/EVAL_PROTOCOL_engine_w.md"
PROTOCOL_COMMITS = ["18bab73", "961f7c1"]
EXPORTED_MODELS_DIR = "exported_models"


class NumpyEncoder(json.JSONEncoder):
    """Custom JSON encoder for NumPy scalars and arrays."""
    def default(self, obj):
        if isinstance(obj, np.ndarray):
            return obj.tolist()
        if isinstance(obj, (np.integer, np.int64, np.int32)):
            return int(obj)
        if isinstance(obj, (np.floating, np.float64, np.float32)):
            return float(obj)
        if isinstance(obj, np.bool_):
            return bool(obj)
        return super().default(obj)


def compute_file_sha256(filepath: str) -> str:
    """Computes SHA-256 hash of a file."""
    if not os.path.isfile(filepath):
        return ""
    h = hashlib.sha256()
    with open(filepath, "rb") as f:
        while chunk := f.read(8192 * 1024):
            h.update(chunk)
    return h.hexdigest()


def snapshot_exported_models() -> Dict[str, str]:
    """Snapshots file hashes in exported_models/ to verify immutability."""
    if not os.path.isdir(EXPORTED_MODELS_DIR):
        return {}
    hashes = {}
    for fname in sorted(os.listdir(EXPORTED_MODELS_DIR)):
        fpath = os.path.join(EXPORTED_MODELS_DIR, fname)
        if os.path.isfile(fpath):
            hashes[fname] = compute_file_sha256(fpath)
    return hashes


def verify_exported_models_unchanged(initial_hashes: Dict[str, str]):
    """Verifies exported_models/ was not touched or overwritten."""
    current_hashes = snapshot_exported_models()
    for fname, init_h in initial_hashes.items():
        curr_h = current_hashes.get(fname)
        if curr_h != init_h:
            raise RuntimeError(f"FATAL: {fname} in {EXPORTED_MODELS_DIR} was modified! ({init_h} -> {curr_h})")
    for fname in current_hashes:
        if fname not in initial_hashes:
            raise RuntimeError(f"FATAL: New file {fname} created in {EXPORTED_MODELS_DIR}!")


def get_git_commit_hash() -> str:
    """Gets current HEAD commit hash."""
    try:
        res = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True, check=True)
        return res.stdout.strip()
    except Exception:
        return "UNKNOWN"


def run_pipeline(
    mode: str = "smoke",
    splits: str = "all",
    models_to_run: str = "all",
    data_path: Optional[str] = None,
    output_dir: Optional[str] = None,
    seed: int = 42,
    smoke_samples: int = 5000,
    bootstrap_samples: int = 1000,
    allow_synthetic: bool = False
) -> Dict[str, Any]:
    """
    Main evaluation pipeline execution.
    """
    print("\n" + "=" * 70)
    print(" ENGINE W REPRODUCIBLE EVALUATION PIPELINE (docs/EVAL_PROTOCOL_engine_w.md) ")
    print("=" * 70)

    # 1. Environment & Protocol Check
    env_info = verify_environment()
    print("[pipeline] Environment verified:")
    for k, v in env_info.items():
        print(f"  - {k}: {v}")

    protocol_sha256 = compute_file_sha256(PROTOCOL_PATH)
    git_commit = get_git_commit_hash()
    print(f"[pipeline] Protocol SHA-256: {protocol_sha256}")
    print(f"[pipeline] Protocol Commits: {PROTOCOL_COMMITS}")
    print(f"[pipeline] Current Git Commit: {git_commit}")

    # Snapshot exported_models to verify immutability
    initial_exported_hashes = snapshot_exported_models()
    print(f"[pipeline] Snapshotted {len(initial_exported_hashes)} files in {EXPORTED_MODELS_DIR} for immutability check.")

    run_id = f"eval_{mode}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    if not output_dir:
        output_dir = os.path.join("artifacts", run_id)
    os.makedirs(output_dir, exist_ok=True)
    print(f"[pipeline] Output directory: {output_dir}")

    # 2. Data Loading
    sample_size = smoke_samples if mode == "smoke" else None
    print(f"[pipeline] Loading dataset (mode={mode}, sample_size={sample_size})...")
    t0 = time.time()
    df_raw, X_features = load_data(
        path_or_dir=data_path,
        sample_size=sample_size,
        random_state=seed,
        allow_synthetic=allow_synthetic
    )
    y_target = df_raw['is_ransomware'].values
    addresses = df_raw['address'].values
    print(f"[pipeline] Loaded {len(df_raw):,} rows ({time.time() - t0:.2f}s). Prevalence: {y_target.mean() * 100:.3f}%")

    # Select splits
    requested_splits = [s.strip().lower() for s in splits.split(",")] if splits != "all" else ["temporal", "cv", "family"]
    requested_models = [m.strip().lower() for m in models_to_run.split(",")] if models_to_run != "all" else None

    results: Dict[str, Any] = {
        "metadata": {
            "run_id": run_id,
            "timestamp": datetime.now().isoformat(),
            "mode": mode,
            "seed": seed,
            "git_commit": git_commit,
            "protocol_sha256": protocol_sha256,
            "protocol_commits": PROTOCOL_COMMITS,
            "environment": env_info,
            "total_rows": len(df_raw),
            "unique_addresses": int(df_raw['address'].nunique()),
            "total_positives": int(y_target.sum()),
            "base_rate": float(y_target.mean()),
        },
        "splits": {}
    }

    # =========================================================================
    # SPLIT 1: FORWARD TEMPORAL HOLDOUT (Protocol §3.2 & A1.1)
    # =========================================================================
    if "temporal" in requested_splits:
        print("\n" + "-" * 70)
        print(" RUNNING SPLIT: FORWARD TEMPORAL HOLDOUT (2011-2014 Train, 2015 Val, 2016-2017 Test)")
        print("-" * 70)
        temp_splits = get_temporal_splits(df_raw)

        train_idx = temp_splits["train_indices"]
        val_idx = temp_splits["val_indices"]
        test_idx = temp_splits["test_indices"]

        print(f"  Train (2011-2014): {len(train_idx):,} rows, {temp_splits['train_stats']['pos_rows']:,} pos addrs")
        print(f"  Val 2015 (pre-purge): {temp_splits['val_stats_pre']['total_rows']:,} rows -> (post-purge): {len(val_idx):,} rows ({temp_splits['val_purged_addrs_count']} purged)")
        print(f"  Test 2016-2017 (pre-purge): {temp_splits['test_stats_pre']['total_rows']:,} rows -> (post-purge): {len(test_idx):,} rows ({temp_splits['test_purged_addrs_count']} purged)")

        X_train, y_train = X_features.loc[train_idx], y_target[train_idx]
        X_val, y_val = X_features.loc[val_idx], y_target[val_idx]
        X_test, y_test = X_features.loc[test_idx], y_target[test_idx]
        test_addrs = addresses[test_idx]

        temporal_results: Dict[str, Any] = {
            "split_stats": {
                k: v for k, v in temp_splits.items() if not k.endswith("_indices")
            },
            "models": {}
        }

        candidate_models = get_models(seed=seed, y_train=y_train)
        if requested_models:
            candidate_models = {k: v for k, v in candidate_models.items() if k in requested_models}

        for model_name, model in candidate_models.items():
            print(f"\n  [Temporal] Training {model_name}...")
            t_start = time.time()
            model.fit(X_train, y_train)
            t_train = time.time() - t_start

            # Predictions
            p_val = model.predict_proba(X_val)[:, 1]
            p_test = model.predict_proba(X_test)[:, 1]

            # Threshold selection on 2015 validation set ONLY (A1.1)
            thresh_info = find_optimal_thresholds(y_val, p_val)
            tau_star = thresh_info["tau_star"]
            tau_80 = thresh_info["tau_80"]

            # Test evaluation at frozen thresholds
            test_metrics_tau_star = compute_metrics(y_test, p_test, threshold=tau_star)
            test_metrics_tau_80 = compute_metrics(y_test, p_test, threshold=tau_80)

            # Address Cluster Bootstrap (A1.4)
            boot_res = address_cluster_bootstrap(
                y_true=y_test,
                y_prob=p_test,
                addresses=test_addrs,
                tau_star=tau_star,
                n_bootstraps=bootstrap_samples,
                seed=seed
            )

            # Per-year test evaluations (2016 vs 2017)
            idx_2016 = temp_splits["test_2016_indices"]
            idx_2017 = temp_splits["test_2017_indices"]

            # Locate relative positions in test_idx
            test_idx_list = list(test_idx)
            pos_2016 = [test_idx_list.index(i) for i in idx_2016 if i in test_idx_list]
            pos_2017 = [test_idx_list.index(i) for i in idx_2017 if i in test_idx_list]

            metrics_2016 = compute_metrics(y_test[pos_2016], p_test[pos_2016], threshold=tau_star) if pos_2016 else {}
            metrics_2017 = compute_metrics(y_test[pos_2017], p_test[pos_2017], threshold=tau_star) if pos_2017 else {}

            # Calibration curve on test set
            calib_curve = compute_calibration_curve(y_test, p_test, n_bins=10)

            # Multi-seed check on stochastic models (A1.4)
            stochastic_seeds_summary = None
            if model_name in ["random_forest", "xgboost", "deep_mlp"] and mode != "smoke":
                multi_seed_praucs = []
                for s in [42, 43, 44]:
                    m_s = get_models(seed=s, y_train=y_train)[model_name]
                    m_s.fit(X_train, y_train)
                    p_test_s = m_s.predict_proba(X_test)[:, 1]
                    m_eval = compute_metrics(y_test, p_test_s)
                    multi_seed_praucs.append(m_eval["pr_auc"])

                stochastic_seeds_summary = {
                    "seeds": [42, 43, 44],
                    "pr_aucs": multi_seed_praucs,
                    "mean_pr_auc": float(np.mean(multi_seed_praucs)),
                    "min_pr_auc": float(np.min(multi_seed_praucs)),
                    "max_pr_auc": float(np.max(multi_seed_praucs)),
                    "spread": float(np.max(multi_seed_praucs) - np.min(multi_seed_praucs)),
                }

            # Feature importances for trees
            feat_imp = None
            if hasattr(model, "feature_importances_"):
                feat_imp = {
                    col: float(imp)
                    for col, imp in zip(DEFAULT_FEATURE_COLS, model.feature_importances_)
                }

            model_record = {
                "training_time_sec": float(t_train),
                "threshold_selection": {
                    "tau_star": tau_star,
                    "tau_80": tau_80,
                    "val_metrics_at_tau_star": thresh_info["val_metrics_at_tau_star"],
                    "val_metrics_at_tau_80": thresh_info["val_metrics_at_tau_80"],
                },
                "test_metrics_tau_star": test_metrics_tau_star,
                "test_metrics_tau_80": test_metrics_tau_80,
                "address_cluster_bootstrap": boot_res,
                "metrics_2016": metrics_2016,
                "metrics_2017": metrics_2017,
                "calibration_curve": calib_curve,
                "stochastic_seeds_summary": stochastic_seeds_summary,
                "feature_importance_diagnostic": feat_imp,
            }
            temporal_results["models"][model_name] = model_record

            print(f"    Test PR-AUC: {test_metrics_tau_star['pr_auc']:.4f} "
                  f"(95% CI: [{boot_res['pr_auc']['ci_low']:.4f}, {boot_res['pr_auc']['ci_high']:.4f}]) "
                  f"| ROC-AUC: {test_metrics_tau_star['roc_auc']:.4f} | Brier: {test_metrics_tau_star['brier_score']:.4f}")

        results["splits"]["temporal"] = temporal_results

    # =========================================================================
    # SPLIT 2: 5-FOLD STRATIFIED GROUP K-FOLD (Protocol §3.1 & A1.1)
    # =========================================================================
    if "cv" in requested_splits:
        print("\n" + "-" * 70)
        print(" RUNNING SPLIT: 5-FOLD STRATIFIED GROUP K-FOLD (Grouped by Address)")
        print("-" * 70)

        cv_results: Dict[str, Any] = {
            "models": {}
        }

        candidate_models = get_models(seed=seed, y_train=y_target)
        if requested_models:
            candidate_models = {k: v for k, v in candidate_models.items() if k in requested_models}

        for model_name in candidate_models:
            print(f"\n  [GroupKFold] Evaluating {model_name}...")
            oof_probs = np.zeros(len(df_raw), dtype=float)
            fold_summaries = []

            for train_idx, val_idx, stats in get_group_kfold_splits(df_raw, n_splits=5, seed=seed):
                X_tr, y_tr = X_features.iloc[train_idx], y_target[train_idx]
                X_va = X_features.iloc[val_idx]

                m = get_models(seed=seed, y_train=y_tr)[model_name]
                m.fit(X_tr, y_tr)
                oof_probs[val_idx] = m.predict_proba(X_va)[:, 1]
                fold_summaries.append(stats)

            # Pooled OOF threshold-free metrics (Primary specification A1.1)
            pooled_metrics = compute_metrics(y_target, oof_probs, threshold=0.5)

            # Optimal threshold on pooled OOF (labeled optimistic per A1.1)
            thresh_info = find_optimal_thresholds(y_target, oof_probs)
            tau_star = thresh_info["tau_star"]
            pooled_metrics_tau_star = compute_metrics(y_target, oof_probs, threshold=tau_star)

            # Address Cluster Bootstrap
            boot_res = address_cluster_bootstrap(
                y_true=y_target,
                y_prob=oof_probs,
                addresses=addresses,
                tau_star=tau_star,
                n_bootstraps=bootstrap_samples,
                seed=seed
            )

            cv_results["models"][model_name] = {
                "threshold_free_pooled_metrics": pooled_metrics,
                "optimistic_tau_star_metrics": {
                    "note": "Threshold chosen on the same out-of-fold predictions; optimistic estimate per EVAL_PROTOCOL §A1.1",
                    "tau_star": tau_star,
                    "metrics": pooled_metrics_tau_star,
                },
                "address_cluster_bootstrap": boot_res,
                "folds": fold_summaries,
            }

            print(f"    Pooled OOF PR-AUC: {pooled_metrics['pr_auc']:.4f} "
                  f"(95% CI: [{boot_res['pr_auc']['ci_low']:.4f}, {boot_res['pr_auc']['ci_high']:.4f}]) "
                  f"| ROC-AUC: {pooled_metrics['roc_auc']:.4f} | Brier: {pooled_metrics['brier_score']:.4f}")

        results["splits"]["group_kfold"] = cv_results

    # =========================================================================
    # SPLIT 3: LEAVE-FAMILY-OUT (Protocol §3.3 & A1.5)
    # =========================================================================
    if "family" in requested_splits:
        print("\n" + "-" * 70)
        print(" RUNNING SPLIT: LEAVE-FAMILY-OUT (Top 6 Families >= 100 positive addresses)")
        print("-" * 70)

        family_results: Dict[str, Any] = {
            "eligible_families": ELIGIBLE_FAMILIES,
            "families": {}
        }

        # For Leave-Family-Out, evaluate baselines, linear model, and XGBoost
        lfo_model_names = ["base_rate", "logistic_regression", "xgboost"]
        if requested_models:
            lfo_model_names = [m for m in lfo_model_names if m in requested_models]

        for family, tr_idx, te_idx, stats in get_leave_family_out_splits(df_raw, seed=seed):
            print(f"\n  [Leave-Family-Out] Family: {family}")
            print(f"    Test: {stats['test']['total_rows']:,} rows ({stats['test']['pos_addresses']:,} pos addrs, prevalence {stats['test']['base_rate']*100:.3f}%)")
            print(f"    Note: Test base rate is an artifact of the experimental design (EVAL_PROTOCOL §A1.5)")

            X_tr, y_tr = X_features.loc[tr_idx], y_target[tr_idx]
            X_te, y_te = X_features.loc[te_idx], y_target[te_idx]

            fam_model_records = {}
            for m_name in lfo_model_names:
                m = get_models(seed=seed, y_train=y_tr)[m_name]
                m.fit(X_tr, y_tr)
                p_te = m.predict_proba(X_te)[:, 1]
                m_eval = compute_metrics(y_te, p_te, threshold=0.5)
                fam_model_records[m_name] = m_eval
                print(f"      {m_name}: PR-AUC = {m_eval['pr_auc']:.4f} | ROC-AUC = {m_eval['roc_auc']:.4f}")

            family_results["families"][family] = {
                "split_stats": stats,
                "models": fam_model_records,
            }

        results["splits"]["leave_family_out"] = family_results

    # 4. Save Artifacts & Manifest
    manifest_path = os.path.join(output_dir, "manifest.json")
    with open(manifest_path, "w") as f:
        json.dump(results, f, indent=2, cls=NumpyEncoder)
    print(f"\n[pipeline] Manifest saved to {manifest_path}")

    # 5. Verify exported_models was completely untouched
    verify_exported_models_unchanged(initial_exported_hashes)
    print(f"[pipeline] Immutability check PASSED: all files in {EXPORTED_MODELS_DIR} remain strictly identical.")

    print("\n" + "=" * 70)
    print(" EVALUATION PIPELINE COMPLETED SUCCESSFULLY ")
    print("=" * 70 + "\n")

    return results


def main():
    parser = argparse.ArgumentParser(description="Engine W Evaluation & Training Pipeline")
    parser.add_argument("--mode", choices=["smoke", "full"], default="smoke", help="Execution mode (smoke or full)")
    parser.add_argument("--splits", default="all", help="Splits to evaluate (temporal, cv, family, all)")
    parser.add_argument("--models", default="all", help="Models to evaluate (comma-separated or all)")
    parser.add_argument("--data-path", default=None, help="Path to BitcoinHeistData.csv")
    parser.add_argument("--output-dir", default=None, help="Directory to save run manifest")
    parser.add_argument("--seed", type=int, default=42, help="Random seed (default: 42)")
    parser.add_argument("--smoke-samples", type=int, default=5000, help="Number of rows for smoke mode")
    parser.add_argument("--bootstrap-samples", type=int, default=1000, help="Number of bootstrap iterations")
    parser.add_argument("--allow-synthetic", action="store_true", help="Allow synthetic fallback if CSV missing")

    args = parser.parse_args()

    run_pipeline(
        mode=args.mode,
        splits=args.splits,
        models_to_run=args.models,
        data_path=args.data_path,
        output_dir=args.output_dir,
        seed=args.seed,
        smoke_samples=args.smoke_samples,
        bootstrap_samples=args.bootstrap_samples,
        allow_synthetic=args.allow_synthetic
    )


if __name__ == "__main__":
    main()
