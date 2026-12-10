"""
One-off verification script for P0-03:
Evaluates logisticregression and deep_mlp_neuralnet on real BitcoinHeist data
to compare performance (ROC-AUC, PR-AUC, prediction statistics) when inputs
are scaled with tabular_scaler.joblib vs when inputs are unscaled.
"""

import os
import joblib
import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score, average_precision_score

from src.data_loading import load_bitcoinheist
from src.features import bitcoinheist_features
from research.engine_w.ransomware_model import DEFAULT_FEATURE_COLS

def main():
    print("[verify_scaler] Loading tabular scaler and models from exported_models/...")
    scaler = joblib.load("exported_models/tabular_scaler.joblib")
    lr_data = joblib.load("exported_models/logisticregression.joblib")
    mlp_data = joblib.load("exported_models/deep_mlp_neuralnet.joblib")
    
    lr_model = lr_data["model"]
    mlp_model = mlp_data["model"]

    if not hasattr(lr_model, "multi_class"):
        lr_model.multi_class = "auto"

    print("[verify_scaler] Loading 5,000 real samples from BitcoinHeist dataset...")
    df = load_bitcoinheist(sample_size=5000)
    df_feat = bitcoinheist_features(df)
    
    X_unscaled = df_feat[DEFAULT_FEATURE_COLS].fillna(0).values
    X_scaled = scaler.transform(X_unscaled)
    y_true = df_feat["is_ransomware"].values
    
    num_pos = int((y_true == 1).sum())
    num_neg = int((y_true == 0).sum())
    print(f"[verify_scaler] Dataset sample: {len(y_true)} rows ({num_pos} ransomware, {num_neg} white)")

    # 1. Logistic Regression
    lr_prob_unscaled = lr_model.predict_proba(X_unscaled)[:, 1]
    lr_prob_scaled = lr_model.predict_proba(X_scaled)[:, 1]
    
    lr_auc_unscaled = roc_auc_score(y_true, lr_prob_unscaled) if num_pos > 0 else float("nan")
    lr_auc_scaled = roc_auc_score(y_true, lr_prob_scaled) if num_pos > 0 else float("nan")
    lr_ap_unscaled = average_precision_score(y_true, lr_prob_unscaled) if num_pos > 0 else float("nan")
    lr_ap_scaled = average_precision_score(y_true, lr_prob_scaled) if num_pos > 0 else float("nan")

    # 2. Deep MLP NeuralNet
    mlp_prob_unscaled = mlp_model.predict_proba(X_unscaled)[:, 1]
    mlp_prob_scaled = mlp_model.predict_proba(X_scaled)[:, 1]
    
    mlp_auc_unscaled = roc_auc_score(y_true, mlp_prob_unscaled) if num_pos > 0 else float("nan")
    mlp_auc_scaled = roc_auc_score(y_true, mlp_prob_scaled) if num_pos > 0 else float("nan")
    mlp_ap_unscaled = average_precision_score(y_true, mlp_prob_unscaled) if num_pos > 0 else float("nan")
    mlp_ap_scaled = average_precision_score(y_true, mlp_prob_scaled) if num_pos > 0 else float("nan")

    print("\n" + "="*70)
    print("SCALER VERIFICATION REPORT (5,000 Real Dataset Rows)")
    print("="*70)
    print(f"Logistic Regression:")
    print(f"  Unscaled: ROC-AUC = {lr_auc_unscaled:.4f} | PR-AUC (AP) = {lr_ap_unscaled:.4f} | Mean Prob = {lr_prob_unscaled.mean():.4f}")
    print(f"  Scaled:   ROC-AUC = {lr_auc_scaled:.4f} | PR-AUC (AP) = {lr_ap_scaled:.4f} | Mean Prob = {lr_prob_scaled.mean():.4f}")
    print(f"Deep MLP NeuralNet:")
    print(f"  Unscaled: ROC-AUC = {mlp_auc_unscaled:.4f} | PR-AUC (AP) = {mlp_ap_unscaled:.4f} | Mean Prob = {mlp_prob_unscaled.mean():.4f}")
    print(f"  Scaled:   ROC-AUC = {mlp_auc_scaled:.4f} | PR-AUC (AP) = {mlp_ap_scaled:.4f} | Mean Prob = {mlp_prob_scaled.mean():.4f}")
    print("="*70 + "\n")

if __name__ == "__main__":
    main()
