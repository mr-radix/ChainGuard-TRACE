import os
import re
import json
import joblib
import time
import torch
import numpy as np
import pandas as pd
from typing import Dict, Any, Optional, List
from http.server import HTTPServer, BaseHTTPRequestHandler

from src.features import bitcoinheist_features
from src.risk_scoring import RiskAssessment

DEFAULT_EXPORT_DIR = "exported_models"


class ModelRegistry:
    """
    Registry & Production Loader for exported ChainGuard models across Small-to-Big tiers.
    """

    def __init__(self, export_dir: str = DEFAULT_EXPORT_DIR):
        self.export_dir = export_dir
        self.tabular_models = {}
        self.gnn_models = {}
        self.scaler = None
        self.feature_cols = None
        self.registry_metadata = {}

    def load_registry(self):
        os.makedirs(self.export_dir, exist_ok=True)
        meta_path = os.path.join(self.export_dir, "model_registry.json")

        if os.path.exists(meta_path):
            with open(meta_path, "r") as f:
                self.registry_metadata = json.load(f)

        # Load scaler
        scaler_path = os.path.join(self.export_dir, "tabular_scaler.joblib")
        if os.path.exists(scaler_path):
            self.scaler = joblib.load(scaler_path)

        # Load tabular models
        for filename in os.listdir(self.export_dir):
            full_path = os.path.join(self.export_dir, filename)
            if filename.endswith(".joblib") and filename != "tabular_scaler.joblib":
                data = joblib.load(full_path)
                model_key = filename.replace(".joblib", "")
                self.tabular_models[model_key] = data.get("model")
                if not self.feature_cols and "feature_cols" in data:
                    self.feature_cols = data["feature_cols"]

            elif filename.endswith(".ptc") or filename == "elliptic_graphsage.pt":
                try:
                    if filename.endswith(".ptc"):
                        gnn_model = torch.jit.load(full_path)
                    else:
                        gnn_model = torch.load(full_path)
                    model_key = filename.replace(".ptc", "").replace(".pt", "")
                    self.gnn_models[model_key] = gnn_model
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
        model_tier: str = "large"
    ) -> Dict[str, Any]:
        df = pd.DataFrame([address_data])
        df_feat = bitcoinheist_features(df)

        feat_cols = self.registry.feature_cols or [
            'length', 'weight', 'count', 'looped', 'neighbors', 'income',
            'income_per_neighbor', 'income_per_count', 'loop_ratio',
            'weight_per_count', 'length_per_count', 'log_income',
            'log_weight', 'log_count', 'log_neighbors'
        ]
        available = [c for c in feat_cols if c in df_feat.columns]
        X = df_feat[available].fillna(0).values

        # Select model key by tier
        target_key = "xgboost_large"
        for key in self.registry.tabular_models.keys():
            if model_tier.lower() in key:
                target_key = key
                break

        model = self.registry.tabular_models.get(target_key)
        if not model and self.registry.tabular_models:
            model = list(self.registry.tabular_models.values())[0]

        if model is None:
            raise RuntimeError(f"No tabular model found in registry for model tier '{model_tier}'.")

        t0 = time.time()
        if hasattr(model, "predict_proba"):
            probs = model.predict_proba(X)[:, 1]
            risk_score = float(probs[0])
        else:
            preds = model.predict(X)
            risk_score = float(preds[0])

        latency_ms = round((time.time() - t0) * 1000.0, 3)

        return {
            "address": address_data.get("address", "unknown"),
            "model_used": target_key,
            "ransomware_risk_score": round(risk_score, 4),
            "score_label": "Model score (uncalibrated)",
            "score_semantics": "Model score (uncalibrated); not a probability and not a validated risk rating.",
            "model_status": "legacy_unvalidated",
            "is_ransomware": int(risk_score >= 0.5),
            "latency_ms": latency_ms
        }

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

        return self.risk_assessment.evaluate_entity(
            entity_id=entity_id,
            ransomware_score=ransomware_score,
            ransomware_family=ransomware_family,
            gnn_score=gnn_score,
            anomaly_score=anomaly_score,
            pattern_score=pattern_score,
            peel_chain_detected=peel_chain,
            fan_out_detected=fan_out,
            fan_in_detected=fan_in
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

    engine = None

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
            payload = {}

        if self.path == "/predict/ransomware":
            blockchain = (payload.get("blockchain") or "BTC").upper()
            if blockchain != "BTC":
                self._send_response_json({
                    "status": "error",
                    "error_code": "unsupported_chain",
                    "message": "ChainGuard currently supports Bitcoin (BTC) only for wallet risk analysis."
                }, status=422)
                return

            address_str = str(payload.get("address", "")).strip()
            if not validate_crypto_address(address_str, "BTC"):
                self._send_response_json({
                    "status": "error",
                    "error_code": "invalid_address",
                    "message": "Invalid cryptocurrency wallet address format for BTC. Please enter a valid address."
                }, status=400)
                return

            try:
                res = ServingAPIHandler.engine.predict_ransomware(
                    address_data=payload,
                    model_tier=payload.get("model_tier", "large")
                )
                self._send_response_json(res)
            except Exception as e:
                self._send_response_json({
                    "status": "error",
                    "error_code": "inference_error",
                    "message": str(e)
                }, status=500)

        elif self.path == "/predict/risk":
            blockchain = (payload.get("blockchain") or "BTC").upper()
            if blockchain != "BTC":
                self._send_response_json({
                    "status": "error",
                    "error_code": "unsupported_chain",
                    "message": "ChainGuard currently supports Bitcoin (BTC) only for wallet risk analysis."
                }, status=422)
                return

            address_str = str(payload.get("address", "")).strip()
            if not validate_crypto_address(address_str, "BTC"):
                self._send_response_json({
                    "status": "error",
                    "error_code": "invalid_address",
                    "message": "Invalid cryptocurrency wallet address format for BTC. Please enter a valid wallet address."
                }, status=400)
                return

            # Determine requested model tier
            target_model = str(payload.get("target_model", "xgboost")).lower()
            tier_map = {
                "xgboost": "large",
                "randomforest": "medium",
                "logisticregression": "small",
                "decisiontree": "small"
            }
            model_tier = tier_map.get(target_model, "large")

            # Real ransomware model prediction
            try:
                ransomware_res = ServingAPIHandler.engine.predict_ransomware(payload, model_tier=model_tier)
            except Exception as e:
                self._send_response_json({
                    "status": "error",
                    "error_code": "inference_error",
                    "message": str(e)
                }, status=500)
                return

            r_score = float(ransomware_res.get("ransomware_risk_score", 0.0))
            model_used = ransomware_res.get("model_used", target_model)

            # Evaluate composite risk without fabricated signals
            # Missing models pass None, dynamically renormalizing weights
            eval_payload = {
                "entity_id": address_str,
                "ransomware_score": r_score,
                "ransomware_family": None,
                "gnn_score": payload.get("gnn_score"),
                "anomaly_score": payload.get("anomaly_score"),
                "pattern_score": payload.get("pattern_score"),
                "peel_chain_detected": payload.get("peel_chain_detected"),
                "fan_out_detected": payload.get("fan_out_detected"),
                "fan_in_detected": payload.get("fan_in_detected")
            }
            res = ServingAPIHandler.engine.predict_risk(eval_payload)

            res["blockchain_target"] = "BTC"
            res["target_model_used"] = model_used
            res["score_label"] = "Model score (uncalibrated)"
            res["score_semantics"] = "Model score (uncalibrated); not a probability and not a validated risk rating."
            res["model_status"] = "legacy_unvalidated"
            res["ransomware_prediction"] = {
                "is_ransomware": int(r_score >= 0.5),
                "probability": round(r_score, 4),
                "score_label": "Model score (uncalibrated)",
                "score_semantics": "Model score (uncalibrated); not a probability and not a validated risk rating.",
                "family": None,
                "confidence": None
            }

            risk_level_str = res.get("risk_tier", "MINIMAL")
            res["risk_level"] = risk_level_str

            evidence_chain = [
                f"Target Feed: Bitcoin (BTC) Network | Evaluated Engine: {model_used}",
                f"Model score (uncalibrated): {r_score:.4f} (tier: {risk_level_str}, legacy unvalidated)"
            ]
            if r_score >= 0.5:
                evidence_chain.append("Tabular features match known ransomware transaction patterns from BitcoinHeist dataset")
            else:
                evidence_chain.append("Tabular features consistent with licit Bitcoin transaction baseline")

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
