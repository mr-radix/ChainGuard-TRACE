"""Unit tests for Rung 3 feature engineering and Rung 1 heuristics scorer."""

import numpy as np
import pandas as pd

from src.chainguard_trace.features.engineering import build_elliptic_engineered_features
from src.chainguard_trace.forensics.heuristics import HeuristicsOnlyScorer


def test_engineered_features_and_heuristics_scorer():
    features_df = pd.DataFrame({
        "txId": [1, 2, 3],
        "time_step": [1, 1, 1],
        "feature_1": [10.0, 20.0, 30.0],
    })
    edgelist_df = pd.DataFrame({"txId1": [1, 1], "txId2": [2, 3]})

    eng = build_elliptic_engineered_features(features_df, edgelist_df)
    assert eng.loc[eng["txId"] == 1, "out_degree"].iloc[0] == 2.0
    assert eng.loc[eng["txId"] == 2, "in_degree"].iloc[0] == 1.0
    assert eng.loc[eng["txId"] == 1, "succ_mean_f1"].iloc[0] == 25.0
    assert eng.loc[eng["txId"] == 2, "pred_mean_f1"].iloc[0] == 10.0

    scorer = HeuristicsOnlyScorer().fit(eng)
    scores = scorer.score(eng)
    assert len(scores) == 3
    assert np.all((scores >= 0.0) & (scores <= 1.0))
    assert scorer.metadata()["validation_status"] == "unvalidated"
