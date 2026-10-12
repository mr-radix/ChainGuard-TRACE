"""
Reproducible evaluation pipeline for Engine W (BitcoinHeist address scoring).
Protocol specification: docs/EVAL_PROTOCOL_engine_w.md
"""

from src.training.data import verify_environment, load_data, DEFAULT_FEATURE_COLS
from src.training.models import get_models
from src.training.evaluate import compute_metrics, address_cluster_bootstrap, find_optimal_thresholds

__all__ = [
    "verify_environment",
    "load_data",
    "DEFAULT_FEATURE_COLS",
    "get_models",
    "compute_metrics",
    "address_cluster_bootstrap",
    "find_optimal_thresholds",
]
