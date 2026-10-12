import pytest
import os
import json
import urllib.request
import urllib.error
import threading
import time
import numpy as np
import pandas as pd

from src.features import bitcoinheist_features
from src.model_serving import (
    ModelRegistry,
    InferenceEngine,
    ServingAPIHandler,
    run_serving_server,
    validate_crypto_address,
    CANONICAL_MODELS,
    DEFAULT_FEATURE_COLS,
    REQUIRED_BH_FEATURES,
    FEATURE_LIMITS,
    MODEL_REQUIRES_SCALE
)


def test_validate_crypto_address():
    # Valid addresses
    assert validate_crypto_address("111K8kZAEnJg245r2cM6y9zgJGHZtJPy6", "BTC") is True
    assert validate_crypto_address("13AM4VW2dhxYgXeQepoHkHSQuy6NgaEb94", "BTC") is True
    assert validate_crypto_address("0x71C7656EC7ab88b098defB751B7401B5f6d8976F", "ETH") is True

    # Invalid non-wallet strings
    assert validate_crypto_address("john", "BTC") is False
    assert validate_crypto_address("hello world", "BTC") is False
    assert validate_crypto_address("123456", "BTC") is False
    assert validate_crypto_address("not_an_address", "ETH") is False


def test_registry_loading():
    registry = ModelRegistry()
    registry.load_registry()

    assert len(registry.tabular_models) == len(CANONICAL_MODELS)
    assert set(registry.tabular_models.keys()) == CANONICAL_MODELS
    assert len(registry.gnn_models) > 0
    assert registry.scaler is not None
    for m in CANONICAL_MODELS:
        assert m in registry.artifact_hashes


def test_stub_model_exact_columns_and_looped():
    """
    Recording stub classifier verifies that:
    1. Exact columns received by predict_proba match DEFAULT_FEATURE_COLS by name and order.
    2. 'looped' feature is correctly incorporated into 'loop_ratio' without defaulting to 0.
    """
    class RecordingStubClassifier:
        def __init__(self):
            self.recorded_X = None

        def predict_proba(self, X):
            self.recorded_X = np.array(X, copy=True)
            return np.array([[0.75, 0.25]])

    engine = InferenceEngine()
    stub = RecordingStubClassifier()
    engine.registry.tabular_models["xgboost"] = stub

    payload = {
        "income": 500000.0,
        "looped": 4.0,
        "count": 20.0,
        "length": 12.0,
        "weight": 1.5,
        "neighbors": 6.0
    }

    res = engine.predict_ransomware(payload, model_tier="xgboost")
    assert res["model_name"] == "xgboost"
    assert stub.recorded_X is not None
    assert stub.recorded_X.shape[1] == len(DEFAULT_FEATURE_COLS)

    # Locate columns by name from DEFAULT_FEATURE_COLS (not hardcoded index)
    loop_ratio_idx = DEFAULT_FEATURE_COLS.index("loop_ratio")
    count_idx = DEFAULT_FEATURE_COLS.index("count")
    looped_idx = DEFAULT_FEATURE_COLS.index("looped")
    income_per_neighbor_idx = DEFAULT_FEATURE_COLS.index("income_per_neighbor")

    expected_loop_ratio = 4.0 / (20.0 + 1e-5)
    assert np.isclose(stub.recorded_X[0, loop_ratio_idx], expected_loop_ratio)
    assert np.isclose(stub.recorded_X[0, looped_idx], 4.0)
    assert np.isclose(stub.recorded_X[0, count_idx], 20.0)
    assert np.isclose(stub.recorded_X[0, income_per_neighbor_idx], 500000.0 / (6.0 + 1e-5))


def test_scaled_model_large_income_differs_from_unscaled():
    """
    Verifies that for a large income (~2.5e9 satoshis):
    - LR and MLP outputs equal the offline scaled computation.
    - LR and MLP outputs strictly DIFFER from the unscaled computation.
    """
    engine = InferenceEngine()
    scaler = engine.registry.scaler
    assert scaler is not None

    payload = {
        "income": 2500000000.0,
        "looped": 8.0,
        "count": 40.0,
        "length": 15.0,
        "weight": 2.5,
        "neighbors": 5.0
    }

    df_feat = bitcoinheist_features(pd.DataFrame([payload]))
    X_raw = df_feat[DEFAULT_FEATURE_COLS].values
    X_scaled = scaler.transform(X_raw)

    # 1. Logistic Regression
    lr_model = engine.registry.tabular_models["logisticregression"]
    offline_scaled_lr = float(lr_model.predict_proba(X_scaled)[0, 1])
    offline_unscaled_lr = float(lr_model.predict_proba(X_raw)[0, 1])

    res_lr = engine.predict_ransomware(payload, model_tier="logisticregression")
    assert np.isclose(res_lr["ransomware_risk_score"], round(offline_scaled_lr, 4), atol=1e-4)
    # Must strictly differ from unscaled evaluation
    assert not np.isclose(offline_scaled_lr, offline_unscaled_lr, atol=1e-2)

    # 2. Deep MLP NeuralNet
    mlp_model = engine.registry.tabular_models["deep_mlp_neuralnet"]
    offline_scaled_mlp = float(mlp_model.predict_proba(X_scaled)[0, 1])
    offline_unscaled_mlp = float(mlp_model.predict_proba(X_raw)[0, 1])

    res_mlp = engine.predict_ransomware(payload, model_tier="deep_mlp_neuralnet")
    assert np.isclose(res_mlp["ransomware_risk_score"], round(offline_scaled_mlp, 4), atol=1e-4)
    # Must strictly differ from unscaled evaluation
    assert not np.isclose(offline_scaled_mlp, offline_unscaled_mlp, atol=1e-2)


def test_address_independence():
    """
    Address-independence test:
    Two addresses (one containing 111K8 and 13AM4 fragments, one not) and an omitted address,
    evaluated with identical features, must return identical model scores, family None, and confidence None.
    """
    engine = InferenceEngine()

    base_features = {
        "income": 100050000.0,
        "count": 10.0,
        "neighbors": 5.0,
        "length": 18.0,
        "weight": 1.0,
        "looped": 2.0
    }

    payload_111k8 = dict(base_features, address="111K8kZAEnJg245r2cM6y9zgJGHZtJPy6")
    payload_13am4 = dict(base_features, address="13AM4VW2dhxYgXeQepoHkHSQuy6NgaEb94")
    payload_clean = dict(base_features, address="1A1zP1eP5QGefi2DMPTfTL5SLmv7DivfNa")
    payload_none = dict(base_features)

    res_111k8 = engine.predict_ransomware(payload_111k8, model_tier="xgboost")
    res_13am4 = engine.predict_ransomware(payload_13am4, model_tier="xgboost")
    res_clean = engine.predict_ransomware(payload_clean, model_tier="xgboost")
    res_none = engine.predict_ransomware(payload_none, model_tier="xgboost")

    # Identical model scores
    assert res_111k8["ransomware_risk_score"] == res_clean["ransomware_risk_score"]
    assert res_13am4["ransomware_risk_score"] == res_clean["ransomware_risk_score"]
    assert res_none["ransomware_risk_score"] == res_clean["ransomware_risk_score"]

    # Address echo and used-by-model flag
    assert res_111k8["address"] == "111K8kZAEnJg245r2cM6y9zgJGHZtJPy6"
    assert res_111k8["address_used_by_model"] is False
    assert res_none["address"] is None
    assert res_none["address_used_by_model"] is False

    # Inputs defaulted must NOT be present
    assert "inputs_defaulted" not in res_111k8

    # Evaluate composite risk
    risk_111k8 = engine.predict_risk({
        "entity_id": payload_111k8["address"],
        "ransomware_score": res_111k8["ransomware_risk_score"]
    })
    risk_clean = engine.predict_risk({
        "entity_id": payload_clean["address"],
        "ransomware_score": res_clean["ransomware_risk_score"]
    })

    assert risk_111k8["composite_risk_score"] == risk_clean["composite_risk_score"]
    assert risk_111k8["signals"]["ransomware_family"] is None


def test_registry_order_determinism():
    """
    Shuffled-registry-order determinism test:
    Shuffling tabular_models dictionary keys must not alter resolved model or score.
    """
    engine = InferenceEngine()
    features = {
        "income": 1000000.0,
        "looped": 1.0,
        "count": 5.0,
        "length": 8.0,
        "weight": 0.8,
        "neighbors": 4.0
    }

    # Baseline scores across canonical names and aliases
    score_xgb = engine.predict_ransomware(features, model_tier="xgboost")
    score_large = engine.predict_ransomware(features, model_tier="large")
    assert score_xgb["model_name"] == "xgboost"
    assert score_large["model_name"] == "xgboost"
    assert score_xgb["ransomware_risk_score"] == score_large["ransomware_risk_score"]

    # Reverse registry order
    original_items = list(engine.registry.tabular_models.items())
    engine.registry.tabular_models = dict(reversed(original_items))

    score_xgb_rev = engine.predict_ransomware(features, model_tier="xgboost")
    score_large_rev = engine.predict_ransomware(features, model_tier="large")
    assert score_xgb_rev["model_name"] == "xgboost"
    assert score_large_rev["model_name"] == "xgboost"
    assert score_xgb_rev["ransomware_risk_score"] == score_xgb["ransomware_risk_score"]


def test_missing_scaler_fails_cleanly():
    """
    Missing-scaler failure test:
    When the scaler is missing, requesting a scaled model must raise RuntimeError,
    and must NEVER silently evaluate unscaled features.
    """
    engine = InferenceEngine()
    engine.registry.scaler = None

    features = {
        "income": 1000000.0,
        "looped": 1.0,
        "count": 5.0,
        "length": 8.0,
        "weight": 0.8,
        "neighbors": 4.0
    }

    with pytest.raises(RuntimeError) as exc_info:
        engine.predict_ransomware(features, model_tier="logisticregression")
    assert "requires feature scaler, but scaler artifact is missing" in str(exc_info.value)


def test_alias_deprecations():
    """
    Alias deprecation test:
    1. Using 'loop' instead of 'looped' records a deprecations warning entry.
    2. Using legacy tier names ('large', 'medium', etc.) records a deprecations warning entry.
    3. Using canonical names and 'looped' produces no deprecations entry.
    """
    engine = InferenceEngine()

    # 'loop' alias deprecation
    res_loop = engine.predict_ransomware({
        "income": 1000000.0,
        "loop": 3.0,
        "count": 10.0,
        "length": 5.0,
        "weight": 0.5,
        "neighbors": 2.0
    }, model_tier="xgboost")
    assert "deprecations" in res_loop
    assert any("Field 'loop' is deprecated" in d for d in res_loop["deprecations"])

    # 'large' tier alias deprecation
    res_large = engine.predict_ransomware({
        "income": 1000000.0,
        "looped": 3.0,
        "count": 10.0,
        "length": 5.0,
        "weight": 0.5,
        "neighbors": 2.0
    }, model_tier="large")
    assert "deprecations" in res_large
    assert any("Tier 'large' is deprecated" in d for d in res_large["deprecations"])

    # Clean canonical request
    res_clean = engine.predict_ransomware({
        "income": 1000000.0,
        "looped": 3.0,
        "count": 10.0,
        "length": 5.0,
        "weight": 0.5,
        "neighbors": 2.0
    }, model_tier="xgboost")
    assert "deprecations" not in res_clean


def test_serving_rest_api_and_validation_suite():
    port = 8899
    server = run_serving_server(port=port)
    thread = threading.Thread(target=server.serve_forever)
    thread.daemon = True
    thread.start()

    time.sleep(0.5)

    base_url = f"http://127.0.0.1:{port}"

    def post_json(endpoint: str, data: dict):
        req = urllib.request.Request(
            f"{base_url}{endpoint}",
            data=json.dumps(data).encode("utf-8"),
            headers={"Content-Type": "application/json"}
        )
        return urllib.request.urlopen(req)

    def post_json_error(endpoint: str, data: dict):
        try:
            post_json(endpoint, data)
            pytest.fail(f"Expected HTTPError on {endpoint}")
        except urllib.error.HTTPError as err:
            err_data = json.loads(err.read().decode("utf-8"))
            return err.code, err_data

    try:
        # 1. Health check
        req = urllib.request.urlopen(f"{base_url}/health")
        assert req.status == 200
        data = json.loads(req.read().decode("utf-8"))
        assert data["status"] == "healthy"

        # 2. Valid POST /predict/ransomware with optional address
        valid_bh_payload = {
            "address": "111K8kZAEnJg245r2cM6y9zgJGHZtJPy6",
            "income": 500000.0,
            "looped": 2.0,
            "count": 5.0,
            "length": 10.0,
            "weight": 0.5,
            "neighbors": 8.0,
            "model_tier": "xgboost"
        }
        resp = post_json("/predict/ransomware", valid_bh_payload)
        assert resp.status == 200
        res_body = json.loads(resp.read().decode("utf-8"))
        assert res_body["input_mode"] == "manual_features"
        assert res_body["address_used_by_model"] is False
        assert res_body["model_name"] == "xgboost"
        assert "model_version" in res_body
        assert res_body["feature_contract_version"] == "1.0.0"
        assert res_body["model_status"] == "legacy_unvalidated"
        assert res_body["score_label"] == "Model score (uncalibrated)"
        assert "inputs_defaulted" not in res_body

        # 3. Valid POST /predict/ransomware with NO address (optional address)
        no_addr_payload = {
            "income": 500000.0,
            "looped": 2.0,
            "count": 5.0,
            "length": 10.0,
            "weight": 0.5,
            "neighbors": 8.0,
            "model_tier": "xgboost"
        }
        resp_no_addr = post_json("/predict/ransomware", no_addr_payload)
        assert resp_no_addr.status == 200
        res_no_addr = json.loads(resp_no_addr.read().decode("utf-8"))
        assert res_no_addr["address"] is None
        assert res_no_addr["address_used_by_model"] is False

        # 4. Strict 422: Missing required feature (missing length)
        missing_feat = dict(valid_bh_payload)
        del missing_feat["length"]
        code, err = post_json_error("/predict/ransomware", missing_feat)
        assert code == 422
        assert err["error_code"] == "validation_error"
        assert "Missing required feature: 'length'" in err["message"]

        # 5. Strict 422: Boolean value (isinstance bool check)
        bool_feat = dict(valid_bh_payload, count=True)
        code, err = post_json_error("/predict/ransomware", bool_feat)
        assert code == 422
        assert err["error_code"] == "validation_error"
        assert "boolean is not allowed" in err["message"]

        # 6. Strict 422: None value
        none_feat = dict(valid_bh_payload, income=None)
        code, err = post_json_error("/predict/ransomware", none_feat)
        assert code == 422
        assert err["error_code"] == "validation_error"
        assert "cannot be null" in err["message"]

        # 7. Strict 422: Non-numeric string
        str_feat = dict(valid_bh_payload, weight="heavy")
        code, err = post_json_error("/predict/ransomware", str_feat)
        assert code == 422
        assert err["error_code"] == "validation_error"
        assert "must be a finite number" in err["message"]

        # 7b. Strict 422: NaN string or value
        nan_feat = dict(valid_bh_payload, income="nan")
        code, err = post_json_error("/predict/ransomware", nan_feat)
        assert code == 422
        assert err["error_code"] == "validation_error"
        assert "must be a finite number" in err["message"]

        # 7c. Strict 422: Inf string or value
        inf_feat = dict(valid_bh_payload, income="inf")
        code, err = post_json_error("/predict/ransomware", inf_feat)
        assert code == 422
        assert err["error_code"] == "validation_error"
        assert "must be a finite number" in err["message"]

        # 8. Strict 422: Negative value
        neg_feat = dict(valid_bh_payload, income=-500.0)
        code, err = post_json_error("/predict/ransomware", neg_feat)
        assert code == 422
        assert err["error_code"] == "validation_error"
        assert "cannot be negative" in err["message"]

        # 9. Strict 422: Value exceeding cap
        cap_feat = dict(valid_bh_payload, income=1e20)
        code, err = post_json_error("/predict/ransomware", cap_feat)
        assert code == 422
        assert err["error_code"] == "validation_error"
        assert "exceeds maximum allowed value" in err["message"]

        # 10. Strict 422: Unsupported blockchain
        bad_chain = dict(valid_bh_payload, blockchain="ETH")
        code, err = post_json_error("/predict/ransomware", bad_chain)
        assert code == 422
        assert err["error_code"] == "unsupported_chain"

        # 11. Strict 422: Unknown model tier
        bad_tier = dict(valid_bh_payload, model_tier="unsupported_tier")
        code, err = post_json_error("/predict/ransomware", bad_tier)
        assert code == 422
        assert err["error_code"] == "unknown_model_tier"

        # 12. Strict 400: Invalid non-wallet address format when supplied
        bad_addr = dict(valid_bh_payload, address="not_a_valid_bitcoin_address")
        code, err = post_json_error("/predict/ransomware", bad_addr)
        assert code == 400
        assert err["error_code"] == "invalid_address"

        # 13. POST /predict/risk end-to-end
        risk_resp = post_json("/predict/risk", valid_bh_payload)
        assert risk_resp.status == 200
        risk_data = json.loads(risk_resp.read().decode("utf-8"))
        assert risk_data["status"] == "success"
        assessment = risk_data["risk_assessment"]
        assert assessment["input_mode"] == "manual_features"
        assert assessment["address_used_by_model"] is False
        assert assessment["model_name"] == "xgboost"
        assert assessment["model_status"] == "legacy_unvalidated"
        assert assessment["score_label"] == "Model score (uncalibrated)"
        assert assessment["ransomware_prediction"]["family"] is None
        assert assessment["ransomware_prediction"]["confidence"] is None
        assert "inputs_defaulted" not in assessment

        # 14. 503 Model Unavailable when model artifact is missing from registry
        saved_dt = ServingAPIHandler.engine.registry.tabular_models.pop("decisiontree", None)
        try:
            code, err = post_json_error("/predict/ransomware", dict(valid_bh_payload, model_tier="decisiontree"))
            assert code == 503
            assert err["error_code"] == "model_unavailable"
        finally:
            if saved_dt is not None:
                ServingAPIHandler.engine.registry.tabular_models["decisiontree"] = saved_dt

        # 15. 503 Model Unavailable when feature scaler is missing for scaled model
        saved_scaler = ServingAPIHandler.engine.registry.scaler
        try:
            ServingAPIHandler.engine.registry.scaler = None
            code, err = post_json_error("/predict/ransomware", dict(valid_bh_payload, model_tier="logisticregression"))
            assert code == 503
            assert err["error_code"] == "model_unavailable"
            assert "Feature scaler required" in err["message"]
        finally:
            ServingAPIHandler.engine.registry.scaler = saved_scaler

        # 16. 500 Feature Mismatch when scaler dimensions do not match
        class BrokenScaler:
            n_features_in_ = 99
            def transform(self, X): return X
        try:
            ServingAPIHandler.engine.registry.scaler = BrokenScaler()
            code, err = post_json_error("/predict/ransomware", dict(valid_bh_payload, model_tier="logisticregression"))
            assert code == 500
            assert err["error_code"] == "feature_mismatch"
            assert "dimensions do not match" in err["message"]
        finally:
            ServingAPIHandler.engine.registry.scaler = saved_scaler

    finally:
        server.shutdown()
