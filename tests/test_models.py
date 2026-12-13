import pytest
import pandas as pd
import numpy as np
import torch
from research.engine_w.ransomware_model import RansomwareClassifier, RansomwareModelSuite
from src.models.elliptic_gnn import EllipticGNNPipeline, GraphSAGEModel, GCNModel, MLPGraphModel


def _make_bh_df(n: int = 100) -> pd.DataFrame:
    return pd.DataFrame({
        'address': [f'addr_{i}' for i in range(n)],
        'year': [2017] * n,
        'day': list(range(n)),
        'length': np.random.randint(1, 50, n),
        'weight': np.random.uniform(0.1, 10.0, n),
        'count': np.random.randint(1, 20, n),
        'looped': np.random.randint(0, 5, n),
        'neighbors': np.random.randint(1, 10, n),
        'income': np.random.uniform(100, 10000, n),
        'label': ['white'] * int(n * 0.8) + ['princetonLocky'] * int(n * 0.1) + ['princetonCerber'] * (n - int(n * 0.8) - int(n * 0.1)),
        'is_ransomware': [0] * int(n * 0.8) + [1] * (n - int(n * 0.8)),
    })


def test_ransomware_classifier():
    train_df = _make_bh_df(100)
    eval_df = _make_bh_df(50)

    model = RansomwareClassifier()
    with pytest.raises(ValueError, match="Explicit held-out eval_df is required"):
        model.fit(train_df)

    metrics = model.fit(train_df, eval_df=eval_df)
    assert metrics['precision'] >= 0.0
    assert metrics['recall'] >= 0.0
    assert metrics['f1'] >= 0.0

    scores = model.predict_risk_score(eval_df[:10])
    assert len(scores) == 10
    assert (scores >= 0.0).all() and (scores <= 1.0).all()


def test_ransomware_model_suite():
    train_df = _make_bh_df(100)
    test_df = _make_bh_df(50)

    suite = RansomwareModelSuite()
    with pytest.raises(ValueError, match="Explicit held-out test_df is required"):
        suite.train_and_benchmark(train_df)

    benchmarks = suite.train_and_benchmark(train_df, test_df=test_df)
    assert not benchmarks.empty
    assert 'Model' in benchmarks.columns
    assert 'PR-AUC' in benchmarks.columns
    assert len(benchmarks) == 5


def test_elliptic_gnn_model_suite():
    model_sage = GraphSAGEModel(in_features=165, hidden_dim=32)
    model_gcn = GCNModel(in_features=165, hidden_dim=32)
    model_mlp = MLPGraphModel(in_features=165, hidden_dim=32)

    x = torch.randn(20, 165)
    edge_index = torch.tensor([[0, 1, 2, 3], [1, 2, 3, 4]], dtype=torch.long)

    out1 = model_sage(x, edge_index)
    out2 = model_gcn(x, edge_index)
    out3 = model_mlp(x, edge_index)

    assert out1.shape == (20,)
    assert out2.shape == (20,)
    assert out3.shape == (20,)
