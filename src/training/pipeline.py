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
EXPORTED_MODELS_DIR = "exported_models"


def get_protocol_commits() -> List[str]:
    """Derives protocol commit hashes dynamically from git log."""
    try:
        proc = subprocess.run(
            ["git", "log", "--format=%h", "--", PROTOCOL_PATH],
            capture_output=True, text=True, check=True
        )
        return [l.strip() for l in proc.stdout.splitlines() if l.strip()]
    except Exception:
        return []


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


def map_subset_positions(test_indices: np.ndarray, subset_indices: np.ndarray) -> np.ndarray:
    """
    Vectorized mapping of subset original row indices to their corresponding positions
    within the test_indices partition.

    Output matches identically:
        test_list = list(test_indices)
        [test_list.index(i) for i in subset_indices if i in test_list]
    """
    if len(test_indices) == 0 or len(subset_indices) == 0:
        return np.array([], dtype=int)
    idxr = pd.Index(test_indices).get_indexer(subset_indices)
    return idxr[idxr >= 0]


def check_git_status() -> Tuple[str, bool]:
    """Returns (commit_hash, is_dirty). Ignores untracked/ignored artifacts."""
    try:
        commit = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True, check=True).stdout.strip()
        status_proc = subprocess.run(["git", "status", "--porcelain"], capture_output=True, text=True, check=True)
        lines = [line.strip() for line in status_proc.stdout.splitlines() if line.strip()]
        dirty_lines = [l for l in lines if not ("artifacts/" in l or l.endswith("artifacts"))]
        return commit, len(dirty_lines) > 0
    except Exception:
        return "UNKNOWN", True


def verify_protocol_integrity() -> str:
    """Verifies that docs/EVAL_PROTOCOL_engine_w.md on disk matches HEAD git commit."""
    disk_hash = compute_file_sha256(PROTOCOL_PATH)
    try:
        res = subprocess.run(["git", "show", f"HEAD:{PROTOCOL_PATH}"], capture_output=True, check=True)
        head_hash = hashlib.sha256(res.stdout).hexdigest()
    except Exception as e:
        raise RuntimeError(f"Failed to inspect git object for {PROTOCOL_PATH}: {e}")

    if disk_hash != head_hash:
        raise RuntimeError(
            f"Run Guard Violation: {PROTOCOL_PATH} on disk (SHA-256: {disk_hash}) "
            f"differs from HEAD commit (SHA-256: {head_hash})! "
            f"Protocol modifications must be committed before running evaluation."
        )
    return disk_hash


# --- Checkpoint helpers ---
def get_checkpoint_path(checkpoints_dir: str, unit_id: str) -> str:
    return os.path.join(checkpoints_dir, f"{unit_id}.json")


def load_checkpoint(checkpoints_dir: str, unit_id: str) -> Optional[Dict[str, Any]]:
    path = get_checkpoint_path(checkpoints_dir, unit_id)
    if os.path.isfile(path):
        with open(path, "r") as f:
            return json.load(f)
    return None


def save_checkpoint(checkpoints_dir: str, unit_id: str, data: Dict[str, Any]):
    os.makedirs(checkpoints_dir, exist_ok=True)
    path = get_checkpoint_path(checkpoints_dir, unit_id)
    tmp_path = path + f".tmp_{os.getpid()}"
    with open(tmp_path, "w") as f:
        json.dump(data, f, indent=2, cls=NumpyEncoder)
    os.replace(tmp_path, path)


def run_pipeline(
    mode: str = "smoke",
    phase: str = "1",
    splits: str = "all",
    models_to_run: str = "all",
    data_path: Optional[str] = None,
    output_dir: Optional[str] = None,
    seed: int = 42,
    smoke_samples: int = 5000,
    bootstrap_samples: int = 1000,
    allow_synthetic: bool = False,
    bypass_guards: bool = False,
    resume: bool = False,
) -> Dict[str, Any]:
    """
    Main evaluation pipeline execution with run guards and checkpointing.
    """
    print("\n" + "=" * 70)
    print(" ENGINE W REPRODUCIBLE EVALUATION PIPELINE (docs/EVAL_PROTOCOL_engine_w.md) ")
    print("=" * 70)

    # 1. Environment & Protocol Check
    env_info = verify_environment()
    print("[pipeline] Environment verified:")
    for k, v in env_info.items():
        print(f"  - {k}: {v}")

    git_commit, is_dirty = check_git_status()
    protocol_sha256 = verify_protocol_integrity()
    print(f"[pipeline] Protocol SHA-256: {protocol_sha256}")
    protocol_commits = get_protocol_commits()
    print(f"[pipeline] Protocol Commits: {protocol_commits}")
    print(f"[pipeline] Current Git Commit: {git_commit} (dirty: {is_dirty})")

    # Run guards (A2.5)
    if mode == "full" and not bypass_guards:
        if is_dirty:
            raise RuntimeError(
                "Run Guard Violation: Working tree has uncommitted changes! "
                "Final full evaluation requires a clean git tree per EVAL_PROTOCOL_engine_w.md §A2.5."
            )

    # Snapshot exported_models to verify immutability
    initial_exported_hashes = snapshot_exported_models()
    print(f"[pipeline] Snapshotted {len(initial_exported_hashes)} files in {EXPORTED_MODELS_DIR} for immutability check.")

    run_id = f"eval_{mode}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    if not output_dir:
        output_dir = os.path.join("artifacts", run_id)
    os.makedirs(output_dir, exist_ok=True)
    checkpoints_dir = os.path.join(output_dir, "checkpoints")
    os.makedirs(checkpoints_dir, exist_ok=True)
    print(f"[pipeline] Output directory: {output_dir}")

    # Checkpoint meta check / resume validation
    checkpoint_meta_path = os.path.join(checkpoints_dir, "meta.json")
    if os.path.isfile(checkpoint_meta_path):
        with open(checkpoint_meta_path, "r") as f:
            prev_meta = json.load(f)
        if prev_meta.get("protocol_sha256") != protocol_sha256:
            raise RuntimeError(
                f"Checkpoint Error: Previous checkpoint has protocol_sha256={prev_meta.get('protocol_sha256')} "
                f"which differs from current {protocol_sha256}. Cannot resume across differing protocols."
            )
        if prev_meta.get("git_commit") != git_commit and not bypass_guards:
            raise RuntimeError(
                f"Checkpoint Error: Previous checkpoint has git_commit={prev_meta.get('git_commit')} "
                f"which differs from current {git_commit}. Cannot resume across differing commits."
            )
        print(f"[pipeline] Resuming from existing checkpoints in {checkpoints_dir}")
    else:
        with open(checkpoint_meta_path, "w") as f:
            json.dump({
                "run_id": run_id,
                "protocol_sha256": protocol_sha256,
                "git_commit": git_commit,
                "created_at": datetime.now().isoformat()
            }, f, indent=2)

    # 2. Data Loading
    sample_size = smoke_samples if mode == "smoke" else None
    resolved_data_path = data_path or "Dataset/Bitcoin Heist Ransomware Address/BitcoinHeistData.csv"
    print(f"[pipeline] Loading dataset (mode={mode}, sample_size={sample_size}, path={resolved_data_path})...")
    t0 = time.time()
    df_raw, X_features = load_data(
        path_or_dir=resolved_data_path,
        sample_size=sample_size,
        random_state=seed,
        allow_synthetic=allow_synthetic
    )
    y_target = df_raw['is_ransomware'].values
    addresses = df_raw['address'].values
    dataset_sha256 = compute_file_sha256(resolved_data_path) if os.path.isfile(resolved_data_path) else "NOT_FOUND"
    print(f"[pipeline] Loaded {len(df_raw):,} rows ({time.time() - t0:.2f}s). Prevalence: {y_target.mean() * 100:.3f}%")

    # Phase selection (Amendment 5)
    # Phase 1: All models except deep_mlp across temporal, cv, family
    # Phase 2: deep_mlp on temporal split, seed 42 only (compute cost constraint)
    # Phase all: full protocol
    if phase == "1":
        default_candidate_models = [
            "base_rate", "rule_looped", "rule_count", "rule_income",
            "logistic_regression", "decision_tree",
            "random_forest", "xgboost"
        ]
        default_splits = ["temporal", "cv", "family"]
    elif phase == "2":
        default_candidate_models = ["deep_mlp"]
        default_splits = ["temporal"]
    else:  # "all"
        default_candidate_models = [
            "base_rate", "rule_looped", "rule_count", "rule_income",
            "logistic_regression", "decision_tree",
            "random_forest", "xgboost", "deep_mlp"
        ]
        default_splits = ["temporal", "cv", "family"]

    requested_splits = [s.strip().lower() for s in splits.split(",")] if splits != "all" else default_splits
    requested_models = [m.strip().lower() for m in models_to_run.split(",")] if models_to_run != "all" else default_candidate_models

    lfo_all_models = [
        "base_rate",
        "rule_looped",
        "rule_count",
        "rule_income",
        "logistic_regression",
        "xgboost",
    ]
    lfo_model_names = [m for m in lfo_all_models if (not requested_models or m in requested_models)]
    effective_candidate_models = [m for m in default_candidate_models if (not requested_models or m in requested_models)]

    stoch_models_temporal = [m for m in (["random_forest", "xgboost"] if phase == "1" else (["deep_mlp"] if phase == "2" else ["random_forest", "xgboost", "deep_mlp"])) if m in effective_candidate_models]

    run_config = {
        "phase": phase,
        "splits": requested_splits,
        "models": {
            "temporal": effective_candidate_models if "temporal" in requested_splits else [],
            "group_kfold": effective_candidate_models if "cv" in requested_splits else [],
            "leave_family_out": lfo_model_names if "family" in requested_splits else [],
        },
        "seeds_per_split": {
            "temporal": {
                "single_seed_models": [seed],
                "stochastic_models": {
                    "models": stoch_models_temporal,
                    "seeds": [42, 43, 44] if phase != "2" else [42],
                    "note": "Seed 42 evaluates primary metrics and 1000 bootstrap draws; seeds 43/44 evaluate point metrics for spread" if phase != "2" else "Seed 42 only per Amendment 5"
                }
            },
            "group_kfold": {
                "models": effective_candidate_models,
                "seeds": [seed],
                "note": "Seed 42 only per Amendment 3; 1000 bootstrap draws on pooled OOF per model"
            },
            "leave_family_out": {
                "models": lfo_model_names,
                "seeds": [seed],
                "note": "Seed 42 only across 6 eligible families; 1000 bootstrap draws per model"
            }
        },
        "bootstrap_draws": bootstrap_samples,
        "leave_family_out": {
            "eligible_families": ELIGIBLE_FAMILIES,
            "models": lfo_model_names,
        },
        "thresholds_rule": {
            "temporal": "Val 2015 only: tau_star (max F1) and tau_80 (recall >= 0.80), frozen to test 2016-2017; test oracle diagnostic reported separately",
            "group_kfold": "Primary ranking at threshold-free / tau=0.5; optimistic tau_star on pooled OOF reported for diagnostic",
            "leave_family_out": "tau=0.5 threshold-free / baseline comparison",
        },
        "n_jobs": {
            "random_forest": -1,
            "xgboost": -1,
            "logistic_regression": 1,
            "decision_tree": 1,
            "deep_mlp": 1,
            "fast_bootstrap": "vectorized numpy cumulative operations"
        }
    }

    print("\n[pipeline] Effective Run Configuration:")
    print(f"  - Splits: {run_config['splits']}")
    print(f"  - Temporal Models: {run_config['models']['temporal']}")
    print(f"  - Group CV Models: {run_config['models']['group_kfold']}")
    print(f"  - Leave-Family-Out Families: {run_config['leave_family_out']['eligible_families']}")
    print(f"  - Leave-Family-Out Models: {run_config['models']['leave_family_out']}")
    print(f"  - Seeds: Temporal stochastic [42, 43, 44]; Group CV [{seed}]; LFO [{seed}]")
    print(f"  - Bootstrap draws: {bootstrap_samples}")
    print(f"  - Thresholds rule: Val 2015 tau_star & tau_80 frozen to test (temporal); tau=0.5 (CV/LFO)")
    print(f"  - n_jobs: RF=-1, XGB=-1, fast_bootstrap=vectorized\n")

    results: Dict[str, Any] = {
        "metadata": {
            "run_id": run_id,
            "timestamp": datetime.now().isoformat(),
            "mode": mode,
            "command_line": sys.argv,
            "seed": seed,
            "git_commit": git_commit,
            "git_dirty": is_dirty,
            "protocol_sha256": protocol_sha256,
            "protocol_commits": get_protocol_commits(),
            "dataset_path": resolved_data_path,
            "dataset_sha256": dataset_sha256,
            "environment": env_info,
            "total_rows": len(df_raw),
            "unique_addresses": int(df_raw['address'].nunique()),
            "total_positives": int(y_target.sum()),
            "base_rate": float(y_target.mean()),
            "initial_exported_hashes": initial_exported_hashes,
            "run_configuration": run_config,
        },
        "splits": {}
    }

    # =========================================================================
    # SPLIT 1: FORWARD TEMPORAL HOLDOUT (Protocol §3.2, §A1.1, §A2.1-A2.4)
    # =========================================================================
    if "temporal" in requested_splits:
        print("\n" + "-" * 70)
        print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] RUNNING SPLIT: FORWARD TEMPORAL HOLDOUT")
        print("-" * 70)
        temp_splits = get_temporal_splits(df_raw)

        train_idx = temp_splits["train_indices"]
        val_idx = temp_splits["val_indices"]
        test_idx = temp_splits["test_indices"]

        print(f"  Train (2011-2014): {len(train_idx):,} rows, {temp_splits['train_stats']['pos_rows']:,} pos rows ({temp_splits['train_stats']['pos_addresses']} pos addrs)")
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
            unit_id = f"temporal_{model_name}_seed{seed}"
            cached_unit = load_checkpoint(checkpoints_dir, unit_id)
            if cached_unit is not None:
                print(f"  [{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] [Temporal] Resuming/skipping already-evaluated unit: {unit_id}")
                temporal_results["models"][model_name] = cached_unit
                continue

            print(f"\n  [{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] [Temporal] Training {model_name}...")
            t_start = time.time()
            model.fit(X_train, y_train)
            t_train = time.time() - t_start

            # Predictions
            t0 = time.time()
            p_val = model.predict_proba(X_val)[:, 1]
            p_test = model.predict_proba(X_test)[:, 1]
            t_pred = time.time() - t0

            # Threshold selection on 2015 validation set ONLY (A1.1)
            thresh_info = find_optimal_thresholds(y_val, p_val)
            tau_star = thresh_info["tau_star"]
            tau_80 = thresh_info["tau_80"]

            # Test evaluation at frozen thresholds
            test_metrics_tau_star = compute_metrics(y_test, p_test, threshold=tau_star)
            test_metrics_tau_80 = compute_metrics(y_test, p_test, threshold=tau_80)

            # Oracle threshold diagnostic (A2.3)
            oracle_thresh_info = find_optimal_thresholds(y_test, p_test)
            test_metrics_oracle = compute_metrics(y_test, p_test, threshold=oracle_thresh_info["tau_star"])

            # Address Cluster Bootstrap (A1.4)
            t0 = time.time()
            boot_res = address_cluster_bootstrap(
                y_true=y_test,
                y_prob=p_test,
                addresses=test_addrs,
                tau_star=tau_star,
                n_bootstraps=bootstrap_samples,
                seed=seed
            )
            t_boot = time.time() - t0
            t_total = time.time() - t_start

            # Per-year test evaluations (2016 vs 2017)
            idx_2016 = temp_splits["test_2016_indices"]
            idx_2017 = temp_splits["test_2017_indices"]
            pos_2016 = map_subset_positions(test_idx, idx_2016)
            pos_2017 = map_subset_positions(test_idx, idx_2017)

            metrics_2016 = compute_metrics(y_test[pos_2016], p_test[pos_2016], threshold=tau_star) if len(pos_2016) > 0 else {}
            metrics_2017 = compute_metrics(y_test[pos_2017], p_test[pos_2017], threshold=tau_star) if len(pos_2017) > 0 else {}

            # Calibration curve on test set
            calib_curve = compute_calibration_curve(y_test, p_test, n_bins=10)

            # Multi-seed check on stochastic models (A1.4, A5.2)
            stochastic_seeds_summary = None
            if model_name in ["random_forest", "xgboost"] or (model_name == "deep_mlp" and phase != "2"):
                multi_seed_praucs = []
                for s in [42, 43, 44]:
                    if s == seed:
                        multi_seed_praucs.append(test_metrics_tau_star["pr_auc"])
                    else:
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
            elif model_name == "deep_mlp" and phase == "2":
                stochastic_seeds_summary = {
                    "seeds": [42],
                    "pr_aucs": [test_metrics_tau_star["pr_auc"]],
                    "mean_pr_auc": float(test_metrics_tau_star["pr_auc"]),
                    "min_pr_auc": float(test_metrics_tau_star["pr_auc"]),
                    "max_pr_auc": float(test_metrics_tau_star["pr_auc"]),
                    "spread": 0.0,
                    "note": "Phase 2 evaluates seed 42 only per Amendment 5 (compute cost constraint)"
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
                "timings": {
                    "fit_sec": round(float(t_train), 3),
                    "pred_sec": round(float(t_pred), 3),
                    "boot_sec": round(float(t_boot), 3),
                    "total_sec": round(float(t_total), 3),
                },
                "threshold_selection": {
                    "tau_star": tau_star,
                    "tau_80": tau_80,
                    "val_metrics_at_tau_star": thresh_info["val_metrics_at_tau_star"],
                    "val_metrics_at_tau_80": thresh_info["val_metrics_at_tau_80"],
                },
                "test_metrics_tau_star": test_metrics_tau_star,
                "test_metrics_tau_80": test_metrics_tau_80,
                "oracle_threshold_diagnostic": {
                    "note": "oracle threshold, optimistic upper bound, diagnostic only per EVAL_PROTOCOL §A2.3",
                    "tau_oracle": oracle_thresh_info["tau_star"],
                    "metrics": test_metrics_oracle,
                },
                "address_cluster_bootstrap": boot_res,
                "metrics_2016": metrics_2016,
                "metrics_2017": metrics_2017,
                "calibration_curve": calib_curve,
                "stochastic_seeds_summary": stochastic_seeds_summary,
                "feature_importance_diagnostic": feat_imp,
            }

            save_checkpoint(checkpoints_dir, unit_id, model_record)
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
        print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] RUNNING SPLIT: 5-FOLD STRATIFIED GROUP K-FOLD")
        print("-" * 70)

        cv_results: Dict[str, Any] = {
            "models": {}
        }

        candidate_models = get_models(seed=seed, y_train=y_target)
        if requested_models:
            candidate_models = {k: v for k, v in candidate_models.items() if k in requested_models}

        cached_cv_folds = None

        for model_name in candidate_models:
            unit_id = f"cv_{model_name}_seed{seed}"
            cached_unit = load_checkpoint(checkpoints_dir, unit_id)
            if cached_unit is not None:
                print(f"  [{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] [GroupKFold] Resuming/skipping already-evaluated unit: {unit_id}")
                cv_results["models"][model_name] = cached_unit
                continue

            if cached_cv_folds is None:
                print(f"  [{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] [GroupKFold] Preparing 5-fold splits once...")
                t0_folds = time.time()
                cached_cv_folds = list(get_group_kfold_splits(df_raw, n_splits=5, seed=seed))
                print(f"  [{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] [GroupKFold] 5-fold splits prepared in {time.time() - t0_folds:.1f}s")

            print(f"\n  [{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] [GroupKFold] Evaluating {model_name}...")
            t_start_cv = time.time()
            oof_probs = np.zeros(len(df_raw), dtype=float)
            fold_summaries = []

            for train_idx, val_idx, stats in cached_cv_folds:
                X_tr, y_tr = X_features.iloc[train_idx], y_target[train_idx]
                X_va = X_features.iloc[val_idx]

                m = get_models(seed=seed, y_train=y_tr)[model_name]
                m.fit(X_tr, y_tr)
                oof_probs[val_idx] = m.predict_proba(X_va)[:, 1]
                fold_summaries.append(stats)

            t_cv_fit_pred = time.time() - t_start_cv

            # Pooled OOF threshold-free metrics (Primary specification A1.1)
            pooled_metrics = compute_metrics(y_target, oof_probs, threshold=0.5)

            # Optimal threshold on pooled OOF (labeled optimistic per A1.1)
            thresh_info = find_optimal_thresholds(y_target, oof_probs)
            tau_star = thresh_info["tau_star"]
            pooled_metrics_tau_star = compute_metrics(y_target, oof_probs, threshold=tau_star)

            # Address Cluster Bootstrap
            t0 = time.time()
            boot_res = address_cluster_bootstrap(
                y_true=y_target,
                y_prob=oof_probs,
                addresses=addresses,
                tau_star=tau_star,
                n_bootstraps=bootstrap_samples,
                seed=seed
            )
            t_cv_boot = time.time() - t0
            t_cv_total = time.time() - t_start_cv

            cv_record = {
                "timings": {
                    "5fold_fit_pred_sec": round(float(t_cv_fit_pred), 3),
                    "boot_sec": round(float(t_cv_boot), 3),
                    "total_sec": round(float(t_cv_total), 3),
                },
                "threshold_free_pooled_metrics": pooled_metrics,
                "optimistic_tau_star_metrics": {
                    "note": "Threshold chosen on the same out-of-fold predictions; optimistic estimate per EVAL_PROTOCOL §A1.1",
                    "tau_star": tau_star,
                    "metrics": pooled_metrics_tau_star,
                },
                "address_cluster_bootstrap": boot_res,
                "folds": fold_summaries,
            }

            save_checkpoint(checkpoints_dir, unit_id, cv_record)
            cv_results["models"][model_name] = cv_record

            print(f"    Pooled OOF PR-AUC: {pooled_metrics['pr_auc']:.4f} "
                  f"(95% CI: [{boot_res['pr_auc']['ci_low']:.4f}, {boot_res['pr_auc']['ci_high']:.4f}]) "
                  f"| ROC-AUC: {pooled_metrics['roc_auc']:.4f} | Brier: {pooled_metrics['brier_score']:.4f}")

        results["splits"]["group_kfold"] = cv_results

    # =========================================================================
    # SPLIT 3: LEAVE-FAMILY-OUT (Protocol §3.3 & A1.5)
    # =========================================================================
    if "family" in requested_splits:
        print("\n" + "-" * 70)
        print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] RUNNING SPLIT: LEAVE-FAMILY-OUT")
        print("-" * 70)

        family_results: Dict[str, Any] = {
            "eligible_families": ELIGIBLE_FAMILIES,
            "families": {}
        }

        lfo_model_names = [
            "base_rate",
            "rule_looped",
            "rule_count",
            "rule_income",
            "logistic_regression",
            "xgboost"
        ]
        if requested_models:
            lfo_model_names = [m for m in lfo_model_names if m in requested_models]

        for family, tr_idx, te_idx, stats in get_leave_family_out_splits(df_raw, seed=seed):
            print(f"\n  [{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] [Leave-Family-Out] Family: {family}")
            print(f"    Test: {stats['test']['total_rows']:,} rows ({stats['test']['pos_addresses']:,} pos addrs, prevalence {stats['test']['base_rate']*100:.3f}%)")

            X_tr, y_tr = X_features.loc[tr_idx], y_target[tr_idx]
            X_te, y_te = X_features.loc[te_idx], y_target[te_idx]
            test_addrs = addresses[te_idx]

            fam_model_records = {}
            for m_name in lfo_model_names:
                unit_id = f"lfo_{family}_{m_name}_seed{seed}"
                cached_unit = load_checkpoint(checkpoints_dir, unit_id)
                if cached_unit is not None:
                    print(f"      [{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] [Leave-Family-Out] Resuming/skipping already-evaluated unit: {unit_id}")
                    fam_model_records[m_name] = cached_unit
                    continue

                t_start_lfo = time.time()
                m = get_models(seed=seed, y_train=y_tr)[m_name]
                m.fit(X_tr, y_tr)
                t_lfo_fit = time.time() - t_start_lfo

                t0 = time.time()
                p_te = m.predict_proba(X_te)[:, 1]
                t_lfo_pred = time.time() - t0

                # 1000 address cluster bootstrap draws per Amendment 3
                t0 = time.time()
                boot_res = address_cluster_bootstrap(
                    y_true=y_te,
                    y_prob=p_te,
                    addresses=test_addrs,
                    tau_star=0.5,
                    n_bootstraps=bootstrap_samples,
                    seed=seed
                )
                t_lfo_boot = time.time() - t0

                m_eval = compute_metrics(y_te, p_te, threshold=0.5)
                m_eval["address_cluster_bootstrap"] = boot_res
                m_eval["timings"] = {
                    "fit_sec": round(float(t_lfo_fit), 3),
                    "pred_sec": round(float(t_lfo_pred), 3),
                    "boot_sec": round(float(t_lfo_boot), 3),
                    "total_sec": round(float(t_lfo_fit + t_lfo_pred + t_lfo_boot), 3),
                }

                save_checkpoint(checkpoints_dir, unit_id, m_eval)
                fam_model_records[m_name] = m_eval
                print(f"      {m_name}: PR-AUC = {m_eval['pr_auc']:.4f} (95% CI: [{boot_res['pr_auc']['ci_low']:.4f}, {boot_res['pr_auc']['ci_high']:.4f}]) | ROC-AUC = {m_eval['roc_auc']:.4f}")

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
    parser.add_argument("--phase", choices=["1", "2", "all"], default="1", help="Evaluation phase per Amendment 5 (1: all models except deep_mlp; 2: deep_mlp temporal seed 42 only; all: full protocol)")
    parser.add_argument("--splits", default="all", help="Splits to evaluate (temporal, cv, family, all)")
    parser.add_argument("--models", default="all", help="Models to evaluate (comma-separated or all)")
    parser.add_argument("--data-path", default=None, help="Path to BitcoinHeistData.csv")
    parser.add_argument("--output-dir", default=None, help="Directory to save run manifest")
    parser.add_argument("--seed", type=int, default=42, help="Random seed (default: 42)")
    parser.add_argument("--smoke-samples", type=int, default=5000, help="Number of rows for smoke mode")
    parser.add_argument("--bootstrap-samples", type=int, default=1000, help="Number of bootstrap iterations")
    parser.add_argument("--allow-synthetic", action="store_true", help="Allow synthetic fallback if CSV missing")
    parser.add_argument("--bypass-guards", action="store_true", help="Bypass git clean and protocol hash checks (testing only)")
    parser.add_argument("--resume", action="store_true", help="Resume from existing checkpoints in output-dir if present")

    args = parser.parse_args()

    run_pipeline(
        mode=args.mode,
        phase=args.phase,
        splits=args.splits,
        models_to_run=args.models,
        data_path=args.data_path,
        output_dir=args.output_dir,
        seed=args.seed,
        smoke_samples=args.smoke_samples,
        bootstrap_samples=args.bootstrap_samples,
        allow_synthetic=args.allow_synthetic,
        bypass_guards=args.bypass_guards,
        resume=args.resume
    )


if __name__ == "__main__":
    main()
