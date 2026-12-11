"""Provenance-enforcing multi-signal risk assessment (migrated from legacy risk_scoring)."""

from typing import Any

import numpy as np

SCORE_BANDS = {
    "LOW": (0.0, 0.33),
    "MEDIUM": (0.33, 0.67),
    "HIGH": (0.67, 1.0),
}


def classify_score_band(score: float) -> str:
    """Classify score into uncalibrated score bands: LOW (<0.33), MEDIUM (<0.67), HIGH (>=0.67)."""
    if score >= 0.67:
        return "HIGH"
    if score >= 0.33:
        return "MEDIUM"
    return "LOW"


class RiskAssessment:
    """Provenance-enforced composite risk fusion with dynamic weight renormalization."""

    def __init__(
        self,
        w_ransomware: float = 0.35,
        w_gnn: float = 0.35,
        w_anomaly: float = 0.15,
        w_pattern: float = 0.15,
    ) -> None:
        total_w = w_ransomware + w_gnn + w_anomaly + w_pattern
        self.w_ransomware = w_ransomware / total_w
        self.w_gnn = w_gnn / total_w
        self.w_anomaly = w_anomaly / total_w
        self.w_pattern = w_pattern / total_w

    def classify_score_band(self, score: float) -> str:
        return classify_score_band(score)

    def evaluate_entity(
        self,
        entity_id: str,
        ransomware_score: float | None = None,
        ransomware_family: str | None = None,
        gnn_score: float | None = None,
        anomaly_score: float | None = None,
        pattern_score: float | None = None,
        peel_chain_detected: bool | None = None,
        fan_out_detected: bool | None = None,
        fan_in_detected: bool | None = None,
        behavioral_drift_score: float | None = None,
        additional_metadata: dict[str, Any] | None = None,
        signal_provenance: dict[str, dict[str, Any]] | None = None,
        require_provenance: bool = True,
    ) -> dict[str, Any]:
        """Fuse available signals with dynamic weight renormalization and mandatory provenance."""
        evidence: list[str] = []
        active_signals: dict[str, float] = {}
        active_weights: dict[str, float] = {}

        if ransomware_score is not None:
            r_val = float(np.clip(ransomware_score, 0.0, 1.0))
            active_signals["ransomware"] = r_val
            active_weights["ransomware"] = self.w_ransomware
            if r_val > 0.3:
                fam = f" ({ransomware_family})" if ransomware_family else ""
                evidence.append(f"[Tabular] Behavioral match{fam} (score: {r_val * 100:.1f}%)")

        if gnn_score is not None:
            g_val = float(np.clip(gnn_score, 0.0, 1.0))
            active_signals["gnn"] = g_val
            active_weights["gnn"] = self.w_gnn
            if g_val > 0.3:
                evidence.append(f"[GNN] Structural topology flagged (score: {g_val * 100:.1f}%)")

        effective_anomaly: float | None = None
        if anomaly_score is not None:
            effective_anomaly = float(np.clip(anomaly_score, 0.0, 1.0))
        if behavioral_drift_score is not None:
            drift_val = float(np.clip(behavioral_drift_score, 0.0, 1.0))
            effective_anomaly = max(effective_anomaly or 0.0, drift_val)

        if effective_anomaly is not None:
            active_signals["anomaly"] = effective_anomaly
            active_weights["anomaly"] = self.w_anomaly
            if anomaly_score is not None and anomaly_score > 0.5:
                evidence.append(f"[Anomaly] Outlier index {anomaly_score:.2f}")
            if behavioral_drift_score is not None and behavioral_drift_score > 0.6:
                evidence.append(f"[Behavioral Drift] Activity velocity spike {behavioral_drift_score:.2f}")

        effective_pattern: float | None = None
        if pattern_score is not None:
            effective_pattern = float(np.clip(pattern_score, 0.0, 1.0))
        elif any(x is not None for x in (peel_chain_detected, fan_out_detected, fan_in_detected)):
            subscores: list[float] = []
            if peel_chain_detected:
                subscores.append(0.8)
                evidence.append("[Graph] Peel-chain pattern observed")
            if fan_out_detected:
                subscores.append(0.7)
                evidence.append("[Graph] Fan-out pattern observed")
            if fan_in_detected:
                subscores.append(0.6)
                evidence.append("[Graph] Fan-in pattern observed")
            effective_pattern = float(np.mean(subscores)) if subscores else 0.0

        if effective_pattern is not None:
            active_signals["pattern"] = effective_pattern
            active_weights["pattern"] = self.w_pattern

        required_prov_fields = ("model_id", "version", "data_source", "evaluation_state")
        prov_map = signal_provenance or {}
        validated_provenance: dict[str, dict[str, Any]] = {}
        for sig_name in ("ransomware", "gnn", "anomaly", "pattern"):
            if sig_name in active_signals:
                entry = prov_map.get(sig_name)
                if require_provenance and (not isinstance(entry, dict) or any(not entry.get(f) for f in required_prov_fields)):
                    raise ValueError(
                        f"Missing or incomplete provenance for active signal '{sig_name}'. "
                        f"Required fields: {', '.join(required_prov_fields)}."
                    )
                if isinstance(entry, dict):
                    validated_provenance[sig_name] = {
                        "model_id": entry.get("model_id"),
                        "version": entry.get("version"),
                        "data_source": entry.get("data_source"),
                        "evaluation_state": entry.get("evaluation_state", "evaluated"),
                    }
                else:
                    validated_provenance[sig_name] = {
                        "model_id": "unspecified",
                        "version": "unspecified",
                        "data_source": "unspecified",
                        "evaluation_state": "evaluated",
                    }
            else:
                validated_provenance[sig_name] = {
                    "model_id": None,
                    "version": None,
                    "data_source": None,
                    "evaluation_state": "not_evaluated",
                }

        if active_weights:
            total_active_w = sum(active_weights.values())
            normalized_weights = {k: w / total_active_w for k, w in active_weights.items()}
            composite_score = float(np.clip(sum(normalized_weights[k] * active_signals[k] for k in active_signals), 0.0, 1.0))
        else:
            normalized_weights = {}
            composite_score = 0.0

        if not evidence:
            evidence.append(
                f"Evaluated signals: {', '.join(sorted(active_signals))}."
                if active_signals
                else "No analytical signals evaluated."
            )

        return {
            "entity_id": entity_id,
            "composite_risk_score": round(composite_score, 4),
            "score_label": "Model score (uncalibrated)",
            "score_semantics": "Model score (uncalibrated); not a probability and not a validated risk rating.",
            "score_band": classify_score_band(composite_score),
            "contributing_signals": list(active_signals.keys()),
            "normalized_weights": {k: round(v, 4) for k, v in normalized_weights.items()},
            "signals": {
                "ransomware_score": round(ransomware_score, 4) if ransomware_score is not None else None,
                "gnn_score": round(gnn_score, 4) if gnn_score is not None else None,
                "anomaly_score": round(effective_anomaly, 4) if effective_anomaly is not None else None,
                "pattern_score": round(effective_pattern, 4) if effective_pattern is not None else None,
            },
            "signal_provenance": validated_provenance,
            "evidence_list": evidence,
            "metadata": additional_metadata or {},
        }
