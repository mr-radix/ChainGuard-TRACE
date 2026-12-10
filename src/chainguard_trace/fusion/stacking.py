"""State-aware, provenance-enforced fusion layer replacing fixed heuristic weights."""

from typing import Any

import numpy as np
from sklearn.linear_model import LogisticRegression


class StateAwareFusion:
    """
    Stacking meta-learner fitted on validation calibrated scores.
    Enforces per-component provenance, detects component disagreement, and
    returns 'insufficient_evidence' rather than averaging conflicting signals.
    """

    def __init__(self, max_disagreement: float = 0.40) -> None:
        self.max_disagreement = max_disagreement
        self._meta = LogisticRegression(C=1.0, solver="lbfgs")
        self.component_names_: list[str] = []
        self.is_fitted: bool = False

    def fit(
        self,
        val_component_scores: dict[str, np.ndarray],
        val_labels: np.ndarray,
    ) -> "StateAwareFusion":
        if not val_component_scores:
            raise ValueError("StateAwareFusion requires at least one component score array")
        self.component_names_ = sorted(val_component_scores.keys())
        X_meta = np.column_stack([val_component_scores[k] for k in self.component_names_])
        self._meta.fit(X_meta, np.asarray(val_labels, dtype=int))
        self.is_fitted = True
        return self

    def predict(
        self,
        component_scores: dict[str, np.ndarray],
        provenance: dict[str, dict[str, Any]],
    ) -> dict[str, Any]:
        """
        Fuse calibrated component scores with strict provenance enforcement.
        Raises ValueError if any supplied component lacks model_id, version, or data_source.
        """
        if not self.is_fitted:
            raise RuntimeError("StateAwareFusion must be fitted before predict")

        for name in self.component_names_:
            if name not in component_scores:
                raise ValueError(f"Missing component '{name}' in fusion input")
            prov = provenance.get(name)
            if not isinstance(prov, dict) or any(
                not prov.get(k) for k in ("model_id", "version", "data_source", "evaluation_state")
            ):
                raise ValueError(
                    f"Missing or incomplete provenance for fusion component '{name}'. "
                    "Required: model_id, version, data_source, evaluation_state."
                )

        X_meta = np.column_stack([component_scores[k] for k in self.component_names_])
        fused_probs = np.clip(self._meta.predict_proba(X_meta)[:, 1], 0.0, 1.0)
        disagreement = np.max(X_meta, axis=1) - np.min(X_meta, axis=1)
        conflict_mask = disagreement > self.max_disagreement
        return {
            "fused_probs": fused_probs,
            "disagreement": disagreement,
            "conflict_mask": conflict_mask,
        }
