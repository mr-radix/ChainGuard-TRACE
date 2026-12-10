import numpy as np
from typing import Dict, List, Any, Optional

# Score band cut-offs (0.33, 0.67) are arbitrary, uncalibrated heuristics; they are NOT validated probabilities or threat levels.
SCORE_BANDS = {
    "LOW": (0.0, 0.33),
    "MEDIUM": (0.33, 0.67),
    "HIGH": (0.67, 1.0)
}


def classify_score_band(score: float) -> str:
    """Classifies score into documented score bands: LOW (< 0.33), MEDIUM (0.33 to < 0.67), HIGH (>= 0.67).
    Cut-offs (0.33, 0.67) are arbitrary and uncalibrated; not validated probabilities or risk ratings.
    """
    if score >= 0.67:
        return "HIGH"
    elif score >= 0.33:
        return "MEDIUM"
    return "LOW"


class RiskAssessment:
    """
    Composite Risk Scoring & Evidence Fusion Engine.
    Fuses outputs from ransomware ML, Elliptic GNN, Isolation Forest, and Graph Pattern Detectors.
    Produces an explainable evidence list alongside the composite score and score band.
    Accepts null signals and dynamically renormalizes weights over only the signals actually computed.
    Never treats a missing signal as 0.0.
    """

    def __init__(
        self,
        w_ransomware: float = 0.35,
        w_gnn: float = 0.35,
        w_anomaly: float = 0.15,
        w_pattern: float = 0.15
    ):
        self.w_ransomware = w_ransomware
        self.w_gnn = w_gnn
        self.w_anomaly = w_anomaly
        self.w_pattern = w_pattern

        # Base normalized weights
        total_w = w_ransomware + w_gnn + w_anomaly + w_pattern
        self.w_ransomware /= total_w
        self.w_gnn /= total_w
        self.w_anomaly /= total_w
        self.w_pattern /= total_w

    def classify_score_band(self, score: float) -> str:
        return classify_score_band(score)

    def classify_tier(self, score: float) -> str:
        return classify_score_band(score)

    def evaluate_entity(
        self,
        entity_id: str,
        ransomware_score: Optional[float] = None,
        ransomware_family: Optional[str] = None,
        gnn_score: Optional[float] = None,
        anomaly_score: Optional[float] = None,
        pattern_score: Optional[float] = None,
        peel_chain_detected: Optional[bool] = None,
        fan_out_detected: Optional[bool] = None,
        fan_in_detected: Optional[bool] = None,
        behavioral_drift_score: Optional[float] = None,
        additional_metadata: Optional[Dict[str, Any]] = None,
        signal_provenance: Optional[Dict[str, Dict[str, Any]]] = None,
        require_provenance: bool = True,
    ) -> Dict[str, Any]:
        """
        Fuses all available signals into a single Risk Assessment report with explicit evidence.
        Dynamically renormalizes weights over actually computed signals.
        Missing (None) signals never contribute 0.0 to the composite score.
        """
        evidence = []
        active_signals: Dict[str, float] = {}
        active_weights: Dict[str, float] = {}

        # 1. Ransomware model signal
        if ransomware_score is not None:
            r_val = float(np.clip(ransomware_score, 0.0, 1.0))
            active_signals["ransomware"] = r_val
            active_weights["ransomware"] = self.w_ransomware
            if r_val > 0.3:
                family_str = f" ({ransomware_family})" if ransomware_family else ""
                evidence.append(
                    f"[Ransomware Model] High behavioral match to known ransomware payout patterns{family_str} "
                    f"(confidence: {r_val * 100:.1f}%)"
                )

        # 2. Elliptic GNN signal
        if gnn_score is not None:
            g_val = float(np.clip(gnn_score, 0.0, 1.0))
            active_signals["gnn"] = g_val
            active_weights["gnn"] = self.w_gnn
            if g_val > 0.3:
                evidence.append(
                    f"[GraphSAGE GNN] Transaction structural topology flagged as illicit flow "
                    f"(score: {g_val * 100:.1f}%)"
                )

        # 3. Anomaly detection signal (Isolation Forest / Behavioral drift)
        effective_anomaly: Optional[float] = None
        if anomaly_score is not None:
            effective_anomaly = float(np.clip(anomaly_score, 0.0, 1.0))
        if behavioral_drift_score is not None:
            drift_val = float(np.clip(behavioral_drift_score, 0.0, 1.0))
            effective_anomaly = max(effective_anomaly or 0.0, drift_val)

        if effective_anomaly is not None:
            active_signals["anomaly"] = effective_anomaly
            active_weights["anomaly"] = self.w_anomaly
            if anomaly_score is not None and anomaly_score > 0.5:
                evidence.append(
                    f"[Isolation Forest] High behavioral outlier score relative to baseline transactions "
                    f"(anomaly index: {anomaly_score:.2f})"
                )
            if behavioral_drift_score is not None and behavioral_drift_score > 0.6:
                evidence.append(
                    f"[Behavioral Drift] Sudden activity or volume velocity spike detected "
                    f"(z-score index: {behavioral_drift_score:.2f})"
                )

        # 4. Graph pattern signals
        effective_pattern: Optional[float] = None
        if pattern_score is not None:
            effective_pattern = float(np.clip(pattern_score, 0.0, 1.0))
        elif any(x is not None for x in [peel_chain_detected, fan_out_detected, fan_in_detected]):
            pattern_subscores = []
            if peel_chain_detected:
                pattern_subscores.append(0.8)
                evidence.append("[Graph Engine] Active peel-chain pattern observed (sequential peeling hops)")
            if fan_out_detected:
                pattern_subscores.append(0.7)
                evidence.append("[Graph Engine] Rapid fan-out pattern observed (high out-degree burst)")
            if fan_in_detected:
                pattern_subscores.append(0.6)
                evidence.append("[Graph Engine] Fan-in pattern observed (multiple input sources to single sink)")
            effective_pattern = float(np.mean(pattern_subscores)) if pattern_subscores else 0.0

        if effective_pattern is not None:
            active_signals["pattern"] = effective_pattern
            active_weights["pattern"] = self.w_pattern

        # Enforce per-signal provenance (model_id, version, data_source, evaluation_state)
        required_prov_fields = ("model_id", "version", "data_source", "evaluation_state")
        prov_map = signal_provenance or {}
        validated_provenance: Dict[str, Dict[str, Any]] = {}
        for sig_name in ("ransomware", "gnn", "anomaly", "pattern"):
            if sig_name in active_signals:
                entry = prov_map.get(sig_name)
                if require_provenance:
                    if not isinstance(entry, dict) or any(not entry.get(f) for f in required_prov_fields):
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

        # Dynamic weight renormalization
        if active_weights:
            total_active_w = sum(active_weights.values())
            normalized_weights = {k: w / total_active_w for k, w in active_weights.items()}
            composite_score = sum(normalized_weights[k] * active_signals[k] for k in active_signals)
            composite_score = float(np.clip(composite_score, 0.0, 1.0))
        else:
            normalized_weights = {}
            composite_score = 0.0

        score_band = self.classify_score_band(composite_score)

        if not evidence:
            if list(active_signals.keys()) == ["ransomware"]:
                evidence.append("Only one signal evaluated: legacy tabular model score from manually supplied features. Graph, anomaly and pattern signals were not computed.")
            elif active_signals:
                sig_list = ", ".join(sorted(active_signals.keys()))
                evidence.append(f"Evaluated signals: {sig_list}. No signals exceeded anomaly thresholds.")
            else:
                evidence.append("No analytical signals evaluated.")

        signals_dict: Dict[str, Any] = {
            "ransomware_score": round(ransomware_score, 4) if ransomware_score is not None else None,
            "gnn_score": round(gnn_score, 4) if gnn_score is not None else None,
            "anomaly_score": round(effective_anomaly, 4) if effective_anomaly is not None else None,
            "pattern_score": round(effective_pattern, 4) if effective_pattern is not None else None
        }
        if ransomware_family is not None:
            signals_dict["ransomware_family"] = ransomware_family

        return {
            "entity_id": entity_id,
            "composite_risk_score": round(composite_score, 4),
            "score_label": "Model score (uncalibrated)",
            "score_semantics": "Model score (uncalibrated); not a probability and not a validated risk rating.",
            "model_status": "legacy_unvalidated",
            "score_band": score_band,
            "contributing_signals": list(active_signals.keys()),
            "normalized_weights": {k: round(v, 4) for k, v in normalized_weights.items()},
            "signals": signals_dict,
            "signal_provenance": validated_provenance,
            "flags": {
                "peel_chain": bool(peel_chain_detected) if peel_chain_detected is not None else None,
                "fan_out": bool(fan_out_detected) if fan_out_detected is not None else None,
                "fan_in": bool(fan_in_detected) if fan_in_detected is not None else None
            },
            "evidence_list": evidence,
            "metadata": additional_metadata or {}
        }
