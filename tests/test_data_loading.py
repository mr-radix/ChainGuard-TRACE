import pytest
import os
import pandas as pd
from src.data_loading import load_bitcoinheist, load_elliptic, is_synthetic_data


def test_load_bitcoinheist():
    if not os.path.exists("Dataset/Bitcoin Heist Ransomware Address/BitcoinHeistData.csv"):
        pytest.skip("Dataset file not available locally")

    df = load_bitcoinheist(sample_size=100)
    assert len(df) == 100
    assert not is_synthetic_data(df)
    assert 'is_ransomware' in df.columns
    assert 'income' in df.columns
    assert 'label' in df.columns


def test_load_elliptic():
    if not os.path.exists("Dataset/Elliptic/elliptic_txs_classes.csv"):
        pytest.skip("Elliptic dataset not available locally")

    features_df, classes_df, edgelist_df = load_elliptic(max_steps=2)
    assert not is_synthetic_data(features_df)
    steps = sorted(features_df['time_step'].unique())
    assert steps == [1, 2]
    assert 'class_mapped' in classes_df.columns
    assert 'txId1' in edgelist_df.columns or len(edgelist_df) == 0


def test_load_bitcoinheist_missing_raises_filenotfound():
    with pytest.raises(FileNotFoundError, match="BitcoinHeist dataset CSV not found"):
        load_bitcoinheist(path_or_dir="/nonexistent/path/BitcoinHeist.csv", allow_synthetic=False)


def test_load_bitcoinheist_allow_synthetic():
    df = load_bitcoinheist(path_or_dir="/nonexistent/path/BitcoinHeist.csv", sample_size=50, allow_synthetic=True)
    assert len(df) == 50
    assert 'is_ransomware' in df.columns


def test_load_elliptic_missing_raises_filenotfound():
    with pytest.raises(FileNotFoundError, match="Elliptic dataset directory not found"):
        load_elliptic(data_dir="/nonexistent/dir", allow_synthetic=False)


def test_load_elliptic_allow_synthetic():
    features_df, classes_df, edgelist_df = load_elliptic(data_dir="/nonexistent/dir", sample_size=50, allow_synthetic=True)
    assert len(features_df) == 50
    assert is_synthetic_data(features_df)
    assert 'class_mapped' in classes_df.columns

