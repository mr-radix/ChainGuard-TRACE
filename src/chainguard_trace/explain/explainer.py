"""Model-agnostic local perturbation explainers and quantitative fidelity tests."""

from collections.abc import Callable

import numpy as np
from scipy.stats import spearmanr


class LocalPerturbationExplainer:
    """
    Computes local feature attribution by replacing each feature with a training
    baseline (mean = 0.0 in standardized space) and measuring output probability drop.
    """

    def __init__(self, predict_fn: Callable[[np.ndarray], np.ndarray], baseline: np.ndarray | None = None) -> None:
        self.predict_fn = predict_fn
        self.baseline = baseline

    def explain_instance(self, x: np.ndarray) -> np.ndarray:
        """Return signed attribution vector (p(x) - p(x_masked_j)) for 1D instance x."""
        x_arr = np.asarray(x, dtype=float).copy()
        base = np.zeros_like(x_arr) if self.baseline is None else np.asarray(self.baseline, dtype=float)
        p_orig = float(self.predict_fn(x_arr.reshape(1, -1))[0])

        perturbed = np.repeat(x_arr.reshape(1, -1), len(x_arr), axis=0)
        for j in range(len(x_arr)):
            perturbed[j, j] = base[j]
        p_masked = self.predict_fn(perturbed)
        return p_orig - p_masked


def deletion_fidelity_gap(
    predict_fn: Callable[[np.ndarray], np.ndarray],
    x: np.ndarray,
    attributions: np.ndarray,
    k: int = 10,
    seed: int = 42,
) -> dict[str, float]:
    """
    Measure probability drop when masking top-k attributed features vs k random features.
    Positive gap means top-k evidence is more faithful than random masking.
    """
    x_arr = np.asarray(x, dtype=float)
    p_orig = float(predict_fn(x_arr.reshape(1, -1))[0])
    k_eff = min(k, len(x_arr))

    top_idx = np.argsort(np.abs(attributions))[::-1][:k_eff]
    x_top = x_arr.copy()
    x_top[top_idx] = 0.0
    drop_top = p_orig - float(predict_fn(x_top.reshape(1, -1))[0])

    rng = np.random.default_rng(seed)
    rand_idx = rng.choice(len(x_arr), size=k_eff, replace=False)
    x_rand = x_arr.copy()
    x_rand[rand_idx] = 0.0
    drop_rand = p_orig - float(predict_fn(x_rand.reshape(1, -1))[0])

    return {
        "drop_top_k": float(drop_top),
        "drop_random_k": float(drop_rand),
        "fidelity_gap": float(drop_top - drop_rand),
    }


def insertion_recovery(
    predict_fn: Callable[[np.ndarray], np.ndarray],
    x: np.ndarray,
    attributions: np.ndarray,
    k: int = 10,
) -> float:
    """Fraction of original prediction recovered by inserting only top-k features into zero baseline."""
    x_arr = np.asarray(x, dtype=float)
    p_orig = float(predict_fn(x_arr.reshape(1, -1))[0])
    p_base = float(predict_fn(np.zeros_like(x_arr).reshape(1, -1))[0])
    k_eff = min(k, len(x_arr))
    top_idx = np.argsort(np.abs(attributions))[::-1][:k_eff]
    x_ins = np.zeros_like(x_arr)
    x_ins[top_idx] = x_arr[top_idx]
    p_ins = float(predict_fn(x_ins.reshape(1, -1))[0])
    denom = p_orig - p_base
    if abs(denom) < 1e-8:
        return 1.0
    return float(np.clip((p_ins - p_base) / denom, 0.0, 1.5))


def spearman_rank_stability(attr_a: np.ndarray, attr_b: np.ndarray) -> float:
    """Spearman rank correlation between two attribution vectors (e.g. perturbed inputs)."""
    corr, _ = spearmanr(np.abs(attr_a), np.abs(attr_b))
    return 0.0 if np.isnan(corr) else float(corr)


def planted_motif_recovery_rate(
    attributions: np.ndarray,
    planted_indices: list[int],
    top_k: int,
) -> float:
    """Recall@top_k of planted synthetic motif features (used ONLY for explainer validation)."""
    if not planted_indices:
        return 1.0
    top_set = set(np.argsort(np.abs(attributions))[::-1][:top_k].tolist())
    hits = sum(1 for idx in planted_indices if idx in top_set)
    return float(hits / len(planted_indices))
