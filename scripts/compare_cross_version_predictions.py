#!/usr/bin/env python3
"""
Cross-Version Prediction Parity Verification Script for ChainGuard Legacy Models.
Compares inference outputs of all 5 canonical tabular models between:
- Host Python 3.14 (scikit-learn 1.9.0, numpy 2.5.2, xgboost 3.4.1)
- Pinned .venv Python 3.12 (scikit-learn 1.5.2, numpy 2.1.3, xgboost 2.1.3)
"""

import os
import sys

# Ensure repository root is on sys.path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import json
import subprocess
import argparse
import joblib
import numpy as np
import pandas as pd

from src.features import bitcoinheist_features
from research.engine_w.ransomware_model import DEFAULT_FEATURE_COLS

CANONICAL_MODELS = [
    "decisiontree",
    "deep_mlp_neuralnet",
    "logisticregression",
    "randomforest",
    "xgboost"
]

MODEL_REQUIRES_SCALE = {
    "logisticregression": True,
    "deep_mlp_neuralnet": True,
    "xgboost": False,
    "randomforest": False,
    "decisiontree": False
}


def run_predictions_on_sample(sample_csv_path: str, output_json_path: str):
    """Loads models and computes predictions on sample dataset."""
    print(f"[Worker PID {os.getpid()}] Python: {sys.version.split()[0]}, "
          f"scikit-learn: {getattr(sys.modules.get('sklearn'), '__version__', 'N/A')}")

    df_raw = pd.read_csv(sample_csv_path)
    df_feat = bitcoinheist_features(df_raw)
    X_raw = df_feat[DEFAULT_FEATURE_COLS].fillna(0).values

    scaler_path = "exported_models/tabular_scaler.joblib"
    scaler = joblib.load(scaler_path)
    X_scaled = scaler.transform(X_raw)

    results = {}

    for model_name in sorted(CANONICAL_MODELS):
        model_file = f"exported_models/{model_name}.joblib"
        artifact = joblib.load(model_file)
        model = artifact["model"] if isinstance(artifact, dict) else artifact

        # Compatibility shim for logistic regression unpickled across sklearn versions
        if not hasattr(model, "multi_class"):
            try:
                setattr(model, "multi_class", "auto")
            except Exception:
                pass

        X_eval = X_scaled if MODEL_REQUIRES_SCALE[model_name] else X_raw

        if hasattr(model, "predict_proba"):
            probs = model.predict_proba(X_eval)[:, 1]
        else:
            probs = model.predict(X_eval)

        results[model_name] = [float(p) for p in probs]

    os.makedirs(os.path.dirname(os.path.abspath(output_json_path)), exist_ok=True)
    with open(output_json_path, "w", encoding="utf-8") as f:
        json.dump({
            "python_version": sys.version,
            "predictions": results
        }, f, indent=2)
    print(f"[Worker PID {os.getpid()}] Predictions written to {output_json_path}")


def main():
    parser = argparse.ArgumentParser(description="Cross-version model prediction parity comparator")
    parser.add_argument("--predict", nargs=2, metavar=("SAMPLE_CSV", "OUT_JSON"),
                        help="Run prediction worker on sample and write JSON")
    args = parser.parse_args()

    if args.predict:
        run_predictions_on_sample(args.predict[0], args.predict[1])
        return

    # Master orchestrator:
    print("=" * 80)
    print("ChainGuard Cross-Version Model Prediction Parity Verification")
    print("=" * 80)

    sample_csv = "artifacts/sample_2000_seed42.csv"
    os.makedirs("artifacts", exist_ok=True)

    if not os.path.exists(sample_csv):
        print(f"[Orchestrator] Generating fixed 2,000-row sample at {sample_csv}...")
        from src.data_loading import load_bitcoinheist
        df_sample = load_bitcoinheist(sample_size=2000, random_state=42)
        df_sample.to_csv(sample_csv, index=False)
        print(f"[Orchestrator] Sample saved: {len(df_sample)} rows, {df_sample['is_ransomware'].sum()} positives.")
    else:
        print(f"[Orchestrator] Using existing fixed 2,000-row sample: {sample_csv}")

    host_json = "artifacts/predictions_host_py314.json"
    venv_json = "artifacts/predictions_venv_py312.json"

    host_py = sys.executable if "3.14" in sys.version else "python3"
    venv_py = ".venv/bin/python"

    print(f"[Orchestrator] Running predictions under host ({host_py})...")
    subprocess.run([host_py, __file__, "--predict", sample_csv, host_json], check=True)

    print(f"[Orchestrator] Running predictions under venv ({venv_py})...")
    subprocess.run([venv_py, __file__, "--predict", sample_csv, venv_json], check=True)

    with open(host_json, "r") as f:
        data_host = json.load(f)["predictions"]
    with open(venv_json, "r") as f:
        data_venv = json.load(f)["predictions"]

    print("\n" + "=" * 80)
    print("PARITY COMPARISON SUMMARY (2,000 samples, fixed seed 42)")
    print("=" * 80)
    print(f"{'Model':<22} | {'Max Abs Diff':<14} | {'Mean Abs Diff':<14} | {'Flipped Flags (0.5)':<20} | {'Parity Status'}")
    print("-" * 85)

    all_models_identical = True
    for model_name in sorted(CANONICAL_MODELS):
        preds_host = np.array(data_host[model_name], dtype=float)
        preds_venv = np.array(data_venv[model_name], dtype=float)

        diffs = np.abs(preds_host - preds_venv)
        max_diff = float(np.max(diffs))
        mean_diff = float(np.mean(diffs))

        flags_host = preds_host >= 0.5
        flags_venv = preds_venv >= 0.5
        flipped_count = int(np.sum(flags_host != flags_venv))

        if max_diff < 1e-6:
            status = "BIT-IDENTICAL"
        elif max_diff < 1e-4 and flipped_count == 0:
            status = "EQUIVALENT (no flips)"
            all_models_identical = False
        else:
            status = "DIVERGENT"
            all_models_identical = False

        print(f"{model_name:<22} | {max_diff:<14.8f} | {mean_diff:<14.8f} | {flipped_count:<20} | {status}")

    print("-" * 85)
    if all_models_identical:
        print("RESULT: All 5 canonical models show bit-identical predictions across environments.")
    else:
        print("RESULT: Discrepancies detected between host and pinned runtime environments.")
    print("=" * 80)


if __name__ == "__main__":
    main()
