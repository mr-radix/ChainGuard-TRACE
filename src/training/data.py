"""
Data preparation, environment enforcement, and split generation for Engine W.
Protocol specification: docs/EVAL_PROTOCOL_engine_w.md
"""

import sys
import os
from typing import Dict, Any, List, Tuple, Generator, Optional
import numpy as np
import pandas as pd
import sklearn
import xgboost as xgb
from sklearn.model_selection import StratifiedGroupKFold

from src.data_loading import load_bitcoinheist
from src.features import bitcoinheist_features

DEFAULT_FEATURE_COLS: List[str] = [
    'length', 'weight', 'count', 'looped', 'neighbors', 'income',
    'income_per_neighbor', 'income_per_count', 'loop_ratio',
    'weight_per_count', 'length_per_count', 'log_income',
    'log_weight', 'log_count', 'log_neighbors'
]

ELIGIBLE_FAMILIES: List[str] = [
    "princetonCerber",
    "princetonLocky",
    "paduaCryptoWall",
    "montrealCryptoLocker",
    "montrealCryptXXX",
    "montrealDMALockerv3",
]


def verify_environment() -> Dict[str, str]:
    """
    Enforces pinned library versions as required by EVAL_PROTOCOL_engine_w.md §A1.8.
    Aborts immediately if environment does not match exact pins.
    """
    errors = []
    py_ver = f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}"
    if sys.version_info.major != 3 or sys.version_info.minor != 12:
        errors.append(f"Python 3.12 required, found {py_ver}")

    if sklearn.__version__ != "1.5.2":
        errors.append(f"scikit-learn 1.5.2 required, found {sklearn.__version__}")

    if np.__version__ != "2.1.3":
        errors.append(f"numpy 2.1.3 required, found {np.__version__}")

    if xgb.__version__ != "2.1.3":
        errors.append(f"xgboost 2.1.3 required, found {xgb.__version__}")

    if pd.__version__ != "2.2.3":
        errors.append(f"pandas 2.2.3 required, found {pd.__version__}")

    if errors:
        msg = "Environment verification failed per EVAL_PROTOCOL_engine_w.md §A1.8:\n" + "\n".join(f"  - {e}" for e in errors)
        raise RuntimeError(msg)

    return {
        "python": py_ver,
        "scikit-learn": sklearn.__version__,
        "numpy": np.__version__,
        "xgboost": xgb.__version__,
        "pandas": pd.__version__,
    }


def load_data(
    path_or_dir: Optional[str] = None,
    sample_size: Optional[int] = None,
    random_state: int = 42,
    allow_synthetic: bool = False
) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """
    Loads raw BitcoinHeist dataset, applies feature engineering and target labeling.
    Returns:
        (df_raw, df_features)
    """
    verify_environment()
    df_raw = load_bitcoinheist(
        path_or_dir=path_or_dir,
        sample_size=sample_size,
        random_state=random_state,
        allow_synthetic=allow_synthetic
    )

    # Standardize label and binary target
    if 'label' not in df_raw.columns:
        df_raw['label'] = 'white'
    df_raw['is_ransomware'] = (df_raw['label'].astype(str).str.lower() != 'white').astype(int)

    # Engineer features
    df_feat = bitcoinheist_features(df_raw)
    for col in DEFAULT_FEATURE_COLS:
        if col not in df_feat.columns:
            df_feat[col] = 0.0

    X_features = df_feat[DEFAULT_FEATURE_COLS].fillna(0.0)
    return df_raw, X_features


def compute_split_summary(df: pd.DataFrame) -> Dict[str, Any]:
    """
    Computes rows, unique addresses, positives, and base rate for a partition.
    """
    total_rows = len(df)
    if total_rows == 0:
        return {
            "total_rows": 0,
            "unique_addresses": 0,
            "pos_rows": 0,
            "pos_addresses": 0,
            "base_rate": 0.0,
        }

    total_addrs = df['address'].nunique()
    pos_df = df[df['is_ransomware'] == 1]
    pos_rows = len(pos_df)
    pos_addrs = pos_df['address'].nunique()
    base_rate = float(pos_rows / total_rows)

    return {
        "total_rows": total_rows,
        "unique_addresses": total_addrs,
        "pos_rows": pos_rows,
        "pos_addresses": pos_addrs,
        "base_rate": base_rate,
    }


def get_group_kfold_splits(
    df: pd.DataFrame,
    n_splits: int = 5,
    seed: int = 42,
    subsample_train_negatives: bool = False,
    neg_pos_ratio: int = 10
) -> Generator[Tuple[np.ndarray, np.ndarray, Dict[str, Any]], None, None]:
    """
    Generates 5-fold Stratified Group K-Fold splits grouped by address.
    Zero address leakage guaranteed.
    """
    sgkf = StratifiedGroupKFold(n_splits=n_splits, shuffle=True, random_state=seed)
    groups = df['address'].values
    y = df['is_ransomware'].values

    fold = 1
    for train_idx, val_idx in sgkf.split(df, y, groups):
        # Verification: assert 0 address overlap
        train_addrs = set(df.iloc[train_idx]['address'])
        val_addrs = set(df.iloc[val_idx]['address'])
        overlap = train_addrs & val_addrs
        if overlap:
            raise ValueError(f"Fold {fold}: Found {len(overlap)} leaking addresses across train and val!")

        final_train_idx = train_idx
        if subsample_train_negatives:
            train_sub_df = df.iloc[train_idx]
            pos_mask = train_sub_df['is_ransomware'] == 1
            pos_indices = train_idx[pos_mask.values]
            neg_indices = train_idx[(~pos_mask).values]

            n_pos = len(pos_indices)
            n_neg_sample = min(len(neg_indices), n_pos * neg_pos_ratio)

            rng = np.random.default_rng(seed + fold)
            sampled_neg_indices = rng.choice(neg_indices, size=n_neg_sample, replace=False)
            final_train_idx = np.sort(np.concatenate([pos_indices, sampled_neg_indices]))

        stats = {
            "fold": fold,
            "train": compute_split_summary(df.iloc[final_train_idx]),
            "val": compute_split_summary(df.iloc[val_idx]),
        }
        yield final_train_idx, val_idx, stats
        fold += 1


def get_temporal_splits(
    df: pd.DataFrame
) -> Dict[str, Any]:
    """
    Executes Forward Temporal Holdout split per EVAL_PROTOCOL_engine_w.md §3.2 & A1.1:
      - Train estimation: 2011–2014
      - Validation tuning: 2015 (post-purge against 2011–2014)
      - Test evaluation: 2016–2017 (post-purge against 2011–2015)
      - Year 2018 excluded
    """
    df_work = df[df['year'].isin([2011, 2012, 2013, 2014, 2015, 2016, 2017])].copy()

    train_mask = df_work['year'] <= 2014
    train_df = df_work[train_mask].copy()
    train_addrs = set(train_df['address'])

    val_mask = df_work['year'] == 2015
    val_df_pre = df_work[val_mask].copy()
    val_stats_pre = compute_split_summary(val_df_pre)

    # Purge 2011-2014 addresses from 2015
    val_purged_mask = ~val_df_pre['address'].isin(train_addrs)
    val_df = val_df_pre[val_purged_mask].copy()
    val_stats_post = compute_split_summary(val_df)

    # Train + Val addresses for test purge
    train_val_addrs = train_addrs | set(val_df['address'])

    test_mask = df_work['year'].isin([2016, 2017])
    test_df_pre = df_work[test_mask].copy()
    test_stats_pre = compute_split_summary(test_df_pre)

    # Purge 2011-2015 addresses from 2016-2017
    test_purged_mask = ~test_df_pre['address'].isin(train_val_addrs)
    test_df = test_df_pre[test_purged_mask].copy()
    test_stats_post = compute_split_summary(test_df)

    # Per-year test evaluation subsets
    test_2016_df = test_df[test_df['year'] == 2016].copy()
    test_2017_df = test_df[test_df['year'] == 2017].copy()

    # Zero leakage verification
    assert len(set(train_df['address']) & set(val_df['address'])) == 0, "Address leakage between train and val!"
    assert len(set(train_df['address']) & set(test_df['address'])) == 0, "Address leakage between train and test!"
    assert len(set(val_df['address']) & set(test_df['address'])) == 0, "Address leakage between val and test!"

    return {
        "train_indices": train_df.index.values,
        "val_indices": val_df.index.values,
        "test_indices": test_df.index.values,
        "test_2016_indices": test_2016_df.index.values,
        "test_2017_indices": test_2017_df.index.values,
        "train_stats": compute_split_summary(train_df),
        "val_stats_pre": val_stats_pre,
        "val_stats_post": val_stats_post,
        "val_purged_addrs_count": len(val_df_pre) - len(val_df),
        "test_stats_pre": test_stats_pre,
        "test_stats_post": test_stats_post,
        "test_purged_addrs_count": len(test_df_pre) - len(test_df),
        "test_2016_stats": compute_split_summary(test_2016_df),
        "test_2017_stats": compute_split_summary(test_2017_df),
    }


def get_leave_family_out_splits(
    df: pd.DataFrame,
    white_test_frac: float = 0.20,
    seed: int = 42
) -> Generator[Tuple[str, np.ndarray, np.ndarray, Dict[str, Any]], None, None]:
    """
    Executes Leave-Family-Out evaluation per EVAL_PROTOCOL_engine_w.md §3.3 & A1.5.
    A fixed 20% sample of unique white addresses is held out across all evaluated families.
    Evaluates families with >= 100 positive addresses.
    """
    white_mask = df['is_ransomware'] == 0
    all_white_addrs = np.sort(df[white_mask]['address'].unique())

    rng = np.random.default_rng(seed)
    n_held_out = int(len(all_white_addrs) * white_test_frac)
    held_out_white_addrs = set(rng.choice(all_white_addrs, size=n_held_out, replace=False))
    train_white_addrs = set(all_white_addrs) - held_out_white_addrs

    for family in ELIGIBLE_FAMILIES:
        family_mask = df['label'].astype(str) == family
        if not family_mask.any():
            continue

        test_family_df = df[family_mask]
        test_white_df = df[df['address'].isin(held_out_white_addrs)]
        test_df = pd.concat([test_family_df, test_white_df])

        train_other_ransom_df = df[(df['is_ransomware'] == 1) & (~family_mask)]
        train_white_df = df[df['address'].isin(train_white_addrs)]
        train_df = pd.concat([train_other_ransom_df, train_white_df])

        # Zero address leakage verification:
        assert len(set(train_df['address']) & set(test_df['address'])) == 0, f"Leakage in LFO for {family}!"

        stats = {
            "family": family,
            "train": compute_split_summary(train_df),
            "test": compute_split_summary(test_df),
        }

        yield family, train_df.index.values, test_df.index.values, stats
