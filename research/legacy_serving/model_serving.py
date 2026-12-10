import os
import re
import json
import joblib
import time
import hashlib
import torch
import numpy as np
import pandas as pd
from typing import Dict, Any, Optional, List, Tuple
from http.server import HTTPServer, BaseHTTPRequestHandler

from src.features import bitcoinheist_features
from src.risk_scoring import RiskAssessment, classify_score_band

DEFAULT_EXPORT_DIR = "exported_models"

# Exact 15 features on which models and scaler were trained
DEFAULT_FEATURE_COLS = [
    'length', 'weight', 'count', 'looped', 'neighbors', 'income',
    'income_per_neighbor', 'income_per_count', 'loop_ratio',
    'weight_per_count', 'length_per_count', 'log_income',
    'log_weight', 'log_count', 'log_neighbors'
]

# 6 features required from caller
REQUIRED_BH_FEATURES = ("length", "weight", "count", "looped", "neighbors", "income")

# Feature validation caps chosen from observed BitcoinHeist distributions with generous headroom
# (prevents float overflow in ratio and log feature transformations)
FEATURE_LIMITS = {
    "length": 10_000.0,       # Observed dataset max: 144
    "weight": 100_000.0,      # Observed dataset max: 1,828
    "count": 1_000_000.0,     # Observed dataset max: 14,496
    "looped": 1_000_000.0,    # Observed dataset max: 14,496
    "neighbors": 100_000.0,   # Observed dataset max: 7,589
    "income": 2.1e15          # Max theoretical satoshis in existence (21M BTC = 2.1e15 satoshis)
}

# Canonical model names
CANONICAL_MODELS = {
    "xgboost",
    "randomforest",
    "decisiontree",
    "logisticregression",
    "deep_mlp_neuralnet"
}

# Legacy tier aliases mapping to canonical model names
# Tier 'large' -> xgboost
# Tier 'medium' -> randomforest
# Tier 'small' -> decisiontree
# Tier 'baseline' -> logisticregression
# Tier 'deep' -> deep_mlp_neuralnet
TIER_ALIASES = {
    "large": "xgboost",
    "medium": "randomforest",
    "small": "decisiontree",
    "baseline": "logisticregression",
    "deep": "deep_mlp_neuralnet"
}

# Explicit manifest declaring whether each model artifact was trained on scaled features
MODEL_REQUIRES_SCALE = {
    "logisticregression": True,
    "logisticregression_small": True,
    "deep_mlp_neuralnet": True,
    "deep_mlp_neuralnet_deep": True,
    "xgboost": False,
    "xgboost_large": False,
    "randomforest": False,
    "randomforest_medium": False,
    "decisiontree": False,
    "decisiontree_small": False
}


class FeatureValidationError(Exception):
    def __init__(self, message: str, error_code: str = "validation_error"):
        super().__init__(message)
        self.message = message
        self.error_code = error_code


class UnknownModelTierError(Exception):
    pass


class ModelUnavailableError(Exception):
    pass


def validate_and_extract_features(payload: Dict[str, Any]) -> Tuple[Dict[str, float], List[str]]:
    """
    Validates and extracts the 6 required BitcoinHeist features from incoming payload.
    Enforces strict typing, finite non-negative values, and caps to prevent overflow.
    Supports deprecated 'loop' alias for 'looped'.
    """
    deprecations: List[str] = []
    extracted: Dict[str, float] = {}

    raw_payload = dict(payload)
    if "looped" not in raw_payload and "loop" in raw_payload:
        raw_payload["looped"] = raw_payload["loop"]
        deprecations.append("Field 'loop' is deprecated; use 'looped' instead.")

    for feat in REQUIRED_BH_FEATURES:
        if feat not in raw_payload:
            raise FeatureValidationError(f"Missing required feature: '{feat}'")

        val = raw_payload[feat]

        # Explicitly reject boolean (bool is a subclass of int in Python)
        if isinstance(val, bool):
            raise FeatureValidationError(f"Invalid value for feature '{feat}': boolean is not allowed")

        # Reject None
        if val is None:
            raise FeatureValidationError(f"Invalid value for feature '{feat}': cannot be null")

        # Parse numeric
        try:
            val_float = float(val)
        except (ValueError, TypeError):
            raise FeatureValidationError(f"Invalid value for feature '{feat}': must be a finite number")

        if not np.isfinite(val_float):
            raise FeatureValidationError(f"Invalid value for feature '{feat}': must be a finite number")

        if val_float < 0:
            raise FeatureValidationError(f"Invalid value for feature '{feat}': cannot be negative")

        cap = FEATURE_LIMITS.get(feat)
        if cap is not None and val_float > cap:
            raise FeatureValidationError(f"Invalid value for feature '{feat}': exceeds maximum allowed value of {cap}")

        extracted[feat] = val_float

    return extracted, deprecations


def resolve_model_tier(model_tier: str) -> Tuple[str, List[str]]:
    """
    Resolves requested model tier or model name to canonical model name.
    Returns (canonical_model_name, deprecations_list).
    Raises UnknownModelTierError if unrecognized.
    """
    key = str(model_tier).lower().strip()
    if key in CANONICAL_MODELS:
        return key, []
    if key in TIER_ALIASES:
        canonical = TIER_ALIASES[key]
        return canonical, [f"Tier '{model_tier}' is deprecated; specify canonical model name '{canonical}'."]
    raise UnknownModelTierError(
        f"Unknown model or tier '{model_tier}'. Supported canonical models: "
        f"{', '.join(sorted(CANONICAL_MODELS))} (or legacy tiers: {', '.join(sorted(TIER_ALIASES.keys()))})."
    )


class ModelRegistry:
    """
    Registry & Production Loader for exported ChainGuard models across Small-to-Big tiers.
    """

    def __init__(self, export_dir: str = DEFAULT_EXPORT_DIR):
        self.export_dir = export_dir
        self.tabular_models: Dict[str, Any] = {}
        self.gnn_models: Dict[str, Any] = {}
        self.scaler = None
        self.feature_cols: Optional[List[str]] = None
        self.registry_metadata: Dict[str, Any] = {}
        self.artifact_hashes: Dict[str, str] = {}
        self.scaler_hash: Optional[str] = None

    def load_registry(self):
        os.makedirs(self.export_dir, exist_ok=True)
        meta_path = os.path.join(self.export_dir, "model_registry.json")

        if os.path.exists(meta_path):
            with open(meta_path, "r") as f:
                self.registry_metadata = json.load(f)

        # Load scaler
        scaler_path = os.path.join(self.export_dir, "tabular_scaler.joblib")
        if os.path.exists(scaler_path):
            with open(scaler_path, "rb") as f:
                self.scaler_hash = hashlib.sha256(f.read()).hexdigest()
            self.scaler = joblib.load(scaler_path)

        # Load tabular models in deterministic sorted order (only canonical models)
        for filename in sorted(os.listdir(self.export_dir)):
            full_path = os.path.join(self.export_dir, filename)
            if filename.endswith(".joblib") and filename != "tabular_scaler.joblib":
                model_key = filename.replace(".joblib", "")
                if model_key not in CANONICAL_MODELS:
                    continue

                with open(full_path, "rb") as f:
                    file_hash = hashlib.sha256(f.read()).hexdigest()

                data = joblib.load(full_path)
                self.artifact_hashes[model_key] = file_hash

                if isinstance(data, dict):
                    model_obj = data.get("model")
                    # Check metadata if artifact specifies requires_scale
                    artifact_req_scale = data.get("requires_scale")
                    if artifact_req_scale is not None:
                        expected = MODEL_REQUIRES_SCALE.get(model_key)
                        if expected is not None and artifact_req_scale != expected:
                            raise RuntimeError(
                                f"Artifact '{filename}' metadata requires_scale={artifact_req_scale} "
                                f"mismatches manifest expected={expected}."
                            )
                    if not self.feature_cols and "feature_cols" in data:
                        self.feature_cols = data["feature_cols"]
                else:
                    model_obj = data

                # Compatibility fix for LogisticRegression unpickled across sklearn versions
                if model_obj is not None and not hasattr(model_obj, "multi_class"):
                    try:
                        setattr(model_obj, "multi_class", "auto")
                    except Exception:
                        pass

                self.tabular_models[model_key] = model_obj

            elif filename.endswith(".ptc") or filename == "elliptic_graphsage.pt":
                try:
                    with open(full_path, "rb") as f:
                        file_hash = hashlib.sha256(f.read()).hexdigest()

                    if filename.endswith(".ptc"):
                        gnn_model = torch.jit.load(full_path)
                    else:
                        gnn_model = torch.load(full_path, weights_only=True)
                    model_key = filename.replace(".ptc", "").replace(".pt", "")
                    self.gnn_models[model_key] = gnn_model
                    self.artifact_hashes[model_key] = file_hash
                except Exception as e:
                    print(f"[ModelRegistry] Warning loading GNN {filename}: {e}")

        print(f"[ModelRegistry] Loaded {len(self.tabular_models)} tabular models, {len(self.gnn_models)} GNN models from {self.export_dir}")


class InferenceEngine:
    """
    High-throughput Production Inference Engine.
    Exposes low-latency predictions across small, medium, large, and deep models.
    """

    def __init__(self, registry: Optional[ModelRegistry] = None):
        self.registry = registry or ModelRegistry()
        self.registry.load_registry()
        self.risk_assessment = RiskAssessment()

    def predict_ransomware(
        self,
        address_data: Dict[str, Any],
        model_tier: str = "xgboost"
    ) -> Dict[str, Any]:
        """
        Evaluates BitcoinHeist tabular transaction features against requested model.
        Does not perform on-chain lookups; scores caller-supplied features directly.
        """
        # Strict validation and extraction of 6 required features
        features_dict, feat_deprecations = validate_and_extract_features(address_data)

        # Resolve tier/model name
        canonical_name, tier_deprecations = resolve_model_tier(model_tier)
        deprecations = feat_deprecations + tier_deprecations

        # Model lookup (strict canonical mapping, no fallback to other models)
        model = self.registry.tabular_models.get(canonical_name)
        actual_key = canonical_name
        if model is None:
            raise ModelUnavailableError(f"Model '{canonical_name}' is not available in the model registry.")

        # Engineer 15 features
        df = pd.DataFrame([features_dict])
        df_feat = bitcoinheist_features(df)

        feat_cols = self.registry.feature_cols or DEFAULT_FEATURE_COLS
        X = df_feat[feat_cols].fillna(0).values

        # Scaling logic based on explicit manifest
        needs_scale = MODEL_REQUIRES_SCALE.get(canonical_name, False)
        if needs_scale:
            if self.registry.scaler is None:
                raise RuntimeError(f"Model '{canonical_name}' requires feature scaler, but scaler artifact is missing.")
            expected_n_feat = len(feat_cols)
            scaler_n_feat = getattr(self.registry.scaler, "n_features_in_", None)
            if scaler_n_feat is not None and scaler_n_feat != expected_n_feat:
                raise RuntimeError(
                    f"Scaler feature count mismatch: expected {expected_n_feat}, but scaler has {scaler_n_feat} features."
                )
            X_eval = self.registry.scaler.transform(X)
        else:
            X_eval = X

        t0 = time.time()
        if hasattr(model, "predict_proba"):
            probs = model.predict_proba(X_eval)[:, 1]
            risk_score = float(probs[0])
        else:
            preds = model.predict(X_eval)
            risk_score = float(preds[0])

        latency_ms = round((time.time() - t0) * 1000.0, 3)

        raw_addr = address_data.get("address")
        address_echo = str(raw_addr).strip() if raw_addr is not None and str(raw_addr).strip() else None

        score_band_val = classify_score_band(risk_score)
        res: Dict[str, Any] = {
            "address": address_echo,
            "address_used_by_model": False,
            "input_mode": "manual_features",
            "model_name": canonical_name,
            "model_artifact_sha256": self.registry.artifact_hashes.get(actual_key, "unknown"),
            "feature_contract_version": "1.0.0",
            "model_status": "legacy_unvalidated",
            "score_label": "Model score (uncalibrated)",
            "score_semantics": "Model score (uncalibrated); not a probability and not a validated risk rating.",
            "raw_score": round(risk_score, 4),
            "score_band": score_band_val,
            "flagged_by_legacy_model": bool(risk_score >= 0.5),
            "latency_ms": latency_ms
        }
        if deprecations:
            res["deprecations"] = deprecations

        return res

    def predict_risk(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        entity_id = payload.get("entity_id", "unknown_entity")
        ransomware_score = payload.get("ransomware_score")
        ransomware_family = payload.get("ransomware_family")
        gnn_score = payload.get("gnn_score")
        anomaly_score = payload.get("anomaly_score")
        pattern_score = payload.get("pattern_score")
        peel_chain = payload.get("peel_chain_detected")
        fan_out = payload.get("fan_out_detected")
        fan_in = payload.get("fan_in_detected")
        signal_provenance = payload.get("signal_provenance")

        return self.risk_assessment.evaluate_entity(
            entity_id=entity_id,
            ransomware_score=ransomware_score,
            ransomware_family=ransomware_family,
            gnn_score=gnn_score,
            anomaly_score=anomaly_score,
            pattern_score=pattern_score,
            peel_chain_detected=peel_chain,
            fan_out_detected=fan_out,
            fan_in_detected=fan_in,
            signal_provenance=signal_provenance,
            require_provenance=True,
        )


def validate_crypto_address(address: str, blockchain: str = "BTC") -> bool:
    """
    Strictly validates whether the input string conforms to valid cryptocurrency address specifications.
    Returns False for non-wallet strings (such as names, arbitrary words, or malformed hashes).
    """
    if not address or not isinstance(address, str):
        return False

    addr = address.strip()
    if len(addr) < 24 or len(addr) > 105 or " " in addr:
        return False

    chain = (blockchain or "BTC").upper()

    if chain == "BTC":
        # Bitcoin: Base58 (starts 1 or 3, len 26-35) or Bech32 (starts bc1, len 26-90)
        btc_pattern = r'^(1|3)[a-km-zA-HJ-NP-Z1-9]{25,34}$|^bc1[a-zA-Z0-9]{8,87}$'
        return bool(re.match(btc_pattern, addr))
    elif chain in ["ETH", "USDT"]:
        # Ethereum / USDT ERC20: 0x + 40 hex chars OR TRC20: T + 33 chars
        eth_pattern = r'^0x[a-fA-F0-9]{40}$|^T[a-zA-Z0-9]{33}$'
        return bool(re.match(eth_pattern, addr))
    elif chain == "SOL":
        # Solana: 32 to 44 base58 chars
        sol_pattern = r'^[1-9A-HJ-NP-Za-km-z]{32,44}$'
        return bool(re.match(sol_pattern, addr))
    elif chain == "LTC":
        # Litecoin: L, M, or ltc1
        ltc_pattern = r'^(L|M)[a-km-zA-HJ-NP-Z1-9]{26,34}$|^ltc1[a-zA-Z0-9]{8,87}$'
        return bool(re.match(ltc_pattern, addr))
    elif chain == "XMR":
        # Monero: starts with 4 or 8, length 95
        xmr_pattern = r'^[48][0-9a-zA-Z]{94}$'
        return bool(re.match(xmr_pattern, addr))
    elif chain == "XRP":
        # Ripple: starts with r, length 25-35
        xrp_pattern = r'^r[0-9a-zA-Z]{24,34}$'
        return bool(re.match(xrp_pattern, addr))
    else:
        return bool(re.match(r'^[a-zA-Z0-9]{25,95}$', addr))


class ServingAPIHandler(BaseHTTPRequestHandler):
    """
    Lightweight REST API HTTP Handler for hosting exported ChainGuard models.
    """

    engine: Optional[InferenceEngine] = None

    def _send_response_json(self, data: Dict[str, Any], status: int = 200):
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, Authorization, X-Requested-With")
        self.end_headers()
        self.wfile.write(json.dumps(data, indent=2).encode("utf-8"))

    def do_OPTIONS(self):
        self.send_response(200)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, Authorization, X-Requested-With")
        self.end_headers()

    def do_GET(self):
        if self.path in ["/health", "/"]:
            self._send_response_json({
                "status": "healthy",
                "service": "ChainGuard Model Serving REST API",
                "version": "1.0.0"
            })
        elif self.path == "/models":
            self._send_response_json({
                "tabular_models": list(ServingAPIHandler.engine.registry.tabular_models.keys()),
                "gnn_models": list(ServingAPIHandler.engine.registry.gnn_models.keys())
            })
        else:
            self._send_response_json({"error": "Endpoint not found"}, status=404)

    def do_POST(self):
        content_length = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(content_length)
        try:
            payload = json.loads(body.decode("utf-8")) if body else {}
        except Exception:
            self._send_response_json({
                "status": "error",
                "error_code": "invalid_json",
                "message": "Malformed JSON request body."
            }, status=400)
            return

        if not isinstance(payload, dict):
            self._send_response_json({
                "status": "error",
                "error_code": "invalid_json",
                "message": "Request body must be a JSON object."
            }, status=400)
            return

        if self.path == "/predict/ransomware":
            blockchain = (payload.get("blockchain") or "BTC").upper()
            if blockchain != "BTC":
                self._send_response_json({
                    "status": "error",
                    "error_code": "unsupported_chain",
                    "message": "ChainGuard currently supports Bitcoin (BTC) only for wallet risk analysis."
                }, status=422)
                return

            # Address is optional
            address_val = payload.get("address")
            if address_val is not None and str(address_val).strip() != "":
                address_str = str(address_val).strip()
                if not validate_crypto_address(address_str, "BTC"):
                    self._send_response_json({
                        "status": "error",
                        "error_code": "invalid_address",
                        "message": "Invalid cryptocurrency wallet address format for BTC. Please enter a valid address."
                    }, status=400)
                    return
            else:
                address_str = None

            requested_tier = payload.get("model_tier") or payload.get("target_model") or "xgboost"

            try:
                res = ServingAPIHandler.engine.predict_ransomware(
                    address_data=payload,
                    model_tier=requested_tier
                )
                self._send_response_json(res)
            except FeatureValidationError as e:
                self._send_response_json({
                    "status": "error",
                    "error_code": e.error_code,
                    "message": e.message
                }, status=422)
            except UnknownModelTierError as e:
                self._send_response_json({
                    "status": "error",
                    "error_code": "unknown_model_tier",
                    "message": str(e)
                }, status=422)
            except ModelUnavailableError as e:
                self._send_response_json({
                    "status": "error",
                    "error_code": "model_unavailable",
                    "message": str(e)
                }, status=503)
            except Exception as e:
                err_str = str(e)
                if "requires feature scaler, but scaler artifact is missing" in err_str:
                    status_code = 503
                    err_code = "model_unavailable"
                    clean_msg = "Feature scaler required by model is missing from registry."
                elif "feature count mismatch" in err_str:
                    status_code = 500
                    err_code = "feature_mismatch"
                    clean_msg = "Feature scaler dimensions do not match model features."
                else:
                    status_code = 500
                    err_code = "inference_error"
                    clean_msg = "Internal inference failure during model evaluation."
                self._send_response_json({
                    "status": "error",
                    "error_code": err_code,
                    "message": clean_msg
                }, status=status_code)

        elif self.path == "/predict/risk":
            blockchain = (payload.get("blockchain") or "BTC").upper()
            if blockchain != "BTC":
                self._send_response_json({
                    "status": "error",
                    "error_code": "unsupported_chain",
                    "message": "ChainGuard currently supports Bitcoin (BTC) only for wallet risk analysis."
                }, status=422)
                return

            # Address is optional
            address_val = payload.get("address")
            if address_val is not None and str(address_val).strip() != "":
                address_str = str(address_val).strip()
                if not validate_crypto_address(address_str, "BTC"):
                    self._send_response_json({
                        "status": "error",
                        "error_code": "invalid_address",
                        "message": "Invalid cryptocurrency wallet address format for BTC. Please enter a valid wallet address."
                    }, status=400)
                    return
            else:
                address_str = None

            requested_tier = payload.get("target_model") or payload.get("model_tier") or "xgboost"

            # Execute ransomware feature inference
            try:
                ransomware_res = ServingAPIHandler.engine.predict_ransomware(
                    payload,
                    model_tier=requested_tier
                )
            except FeatureValidationError as e:
                self._send_response_json({
                    "status": "error",
                    "error_code": e.error_code,
                    "message": e.message
                }, status=422)
                return
            except UnknownModelTierError as e:
                self._send_response_json({
                    "status": "error",
                    "error_code": "unknown_model_tier",
                    "message": str(e)
                }, status=422)
                return
            except ModelUnavailableError as e:
                self._send_response_json({
                    "status": "error",
                    "error_code": "model_unavailable",
                    "message": str(e)
                }, status=503)
                return
            except Exception as e:
                err_str = str(e)
                if "requires feature scaler, but scaler artifact is missing" in err_str:
                    status_code = 503
                    err_code = "model_unavailable"
                    clean_msg = "Feature scaler required by model is missing from registry."
                elif "feature count mismatch" in err_str:
                    status_code = 500
                    err_code = "feature_mismatch"
                    clean_msg = "Feature scaler dimensions do not match model features."
                else:
                    status_code = 500
                    err_code = "inference_error"
                    clean_msg = "Internal inference failure during model evaluation."
                self._send_response_json({
                    "status": "error",
                    "error_code": err_code,
                    "message": clean_msg
                }, status=status_code)
                return

            r_score = float(ransomware_res.get("raw_score", ransomware_res.get("ransomware_risk_score", 0.0)))
            model_used = ransomware_res.get("model_name", "xgboost")

            # Evaluate composite risk without fabricated signals and with strict provenance
            caller_prov = payload.get("signal_provenance") if isinstance(payload.get("signal_provenance"), dict) else {}
            merged_prov = dict(caller_prov)
            merged_prov["ransomware"] = {
                "model_id": model_used,
                "version": ransomware_res.get("model_artifact_sha256", "unknown"),
                "data_source": "manual_features",
                "evaluation_state": "evaluated",
            }
            eval_payload = {
                "entity_id": address_str or "unspecified_entity",
                "ransomware_score": r_score,
                "ransomware_family": None,
                "gnn_score": payload.get("gnn_score"),
                "anomaly_score": payload.get("anomaly_score"),
                "pattern_score": payload.get("pattern_score"),
                "peel_chain_detected": payload.get("peel_chain_detected"),
                "fan_out_detected": payload.get("fan_out_detected"),
                "fan_in_detected": payload.get("fan_in_detected"),
                "signal_provenance": merged_prov,
            }
            try:
                res = ServingAPIHandler.engine.predict_risk(eval_payload)
            except ValueError as e:
                self._send_response_json({
                    "status": "error",
                    "error_code": "missing_provenance",
                    "message": str(e),
                }, status=422)
                return

            res["address"] = address_str
            res["address_used_by_model"] = False
            res["input_mode"] = "manual_features"
            res["model_name"] = model_used
            res["model_artifact_sha256"] = ransomware_res.get("model_artifact_sha256", "unknown")
            res["feature_contract_version"] = "1.0.0"
            res["model_status"] = "legacy_unvalidated"
            res["score_label"] = "Model score (uncalibrated)"
            res["score_semantics"] = "Model score (uncalibrated); not a probability and not a validated risk rating."
            res["blockchain_target"] = "BTC"
            res["target_model_used"] = model_used

            if "deprecations" in ransomware_res:
                res["deprecations"] = ransomware_res["deprecations"]

            score_band_val = classify_score_band(r_score)
            res["score_band"] = score_band_val

            res["ransomware_prediction"] = {
                "flagged_by_legacy_model": bool(r_score >= 0.5),
                "raw_score": round(r_score, 4),
                "score_band": score_band_val,
                "score_label": "Model score (uncalibrated)",
                "score_semantics": "Model score (uncalibrated); not a probability and not a validated risk rating."
            }

            evidence_chain = [
                f"Evaluated engine: {model_used}",
                f"Model score (uncalibrated): {r_score:.4f} (score_band: {score_band_val}, legacy unvalidated)"
            ]
            if r_score >= 0.5:
                evidence_chain.append("Tabular features flagged by legacy model above 0.5 threshold")
            else:
                evidence_chain.append("Tabular features below legacy model 0.5 threshold")
            evidence_chain.append("Only one signal evaluated: legacy tabular model score from manually supplied features. Graph, anomaly and pattern signals were not computed.")

            res["evidence_chain"] = evidence_chain

            self._send_response_json({"status": "success", "risk_assessment": res})

        else:
            self._send_response_json({"error": "POST endpoint not found"}, status=404)


def run_serving_server(host: str = "0.0.0.0", port: int = 8080):
    ServingAPIHandler.engine = InferenceEngine()
    server_address = (host, port)
    httpd = HTTPServer(server_address, ServingAPIHandler)
    print(f"[ModelServing] ChainGuard REST API Server running at http://{host}:{port}/")
    return httpd
