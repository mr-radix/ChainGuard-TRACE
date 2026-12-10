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
from src.data_loading import generate_synthetic_bitcoinheist, generate_synthetic_elliptic
from research.engine_w.ransomware_model import RansomwareModelSuite
from src.models.elliptic_gnn import EllipticGNNPipeline
from research.legacy_serving.model_serving import (
    ModelRegistry,
    InferenceEngine,
    ServingAPIHandler,
    run_serving_server,
    CANONICAL_MODELS,
    DEFAULT_FEATURE_COLS,
    REQUIRED_BH_FEATURES,
    FEATURE_LIMITS,
    MODEL_REQUIRES_SCALE
)
from src.chainguard_trace.schema.address import validate_crypto_address


@pytest.fixture(scope="module", autouse=True)
def temp_export_registry(tmp_path_factory):
    """Build fresh test-only model artifacts in a temporary directory so tests do not depend on stale exported_models/."""
    export_dir = str(tmp_path_factory.mktemp("exported_models"))

    df_bh = generate_synthetic_bitcoinheist(n_samples=200)
    df_bh["is_ransomware"] = (df_bh["income"] > df_bh["income"].median()).astype(int)
    df_bh["label"] = np.where(df_bh["is_ransomware"] == 1, "locky", "white")
    suite = RansomwareModelSuite()
    suite.train_and_benchmark(df_bh.iloc[:140], test_df=df_bh.iloc[140:])
    tab_exports = suite.export_models(export_dir)

    features_df, classes_df, edgelist_df = generate_synthetic_elliptic(n_samples=100)
    gnn_pipeline = EllipticGNNPipeline(hidden_dim=8, lr=0.01)
    data = gnn_pipeline.prepare_data(features_df, classes_df, edgelist_df, train_end_step=34, val_end_step=39)
    gnn_pipeline.train(data, epochs=2, verbose=False)
    ts_path = gnn_pipeline.export_torchscript(export_dir, in_features=data["num_features"])

    with open(os.path.join(export_dir, "model_registry.json"), "w") as f:
        json.dump({"status": "test_fixture", "export_paths": {"tabular": tab_exports, "torchscript_gnn": ts_path}}, f)

    orig_init = ModelRegistry.__init__

    def _patched_init(self, export_dir_arg: str = export_dir):
        orig_init(self, export_dir=export_dir_arg if export_dir_arg != "exported_models" else export_dir)

    mp = pytest.MonkeyPatch()
    mp.setattr(ModelRegistry, "__init__", _patched_init)
    yield export_dir
    mp.undo()


def test_real_exported_models_registry_is_clean():
    with open("exported_models/model_registry.json", "r") as f:
        reg = json.load(f)
    assert reg["status"] == "empty_no_validated_artifacts"
    assert reg["models"] == {}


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
        "income": 1000000.0,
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
    assert np.isclose(res_lr["raw_score"], round(offline_scaled_lr, 4), atol=1e-4)
    # Must strictly differ from unscaled evaluation
    assert not np.isclose(offline_scaled_lr, offline_unscaled_lr, atol=1e-4)

    # 2. Deep MLP NeuralNet
    mlp_model = engine.registry.tabular_models["deep_mlp_neuralnet"]
    offline_scaled_mlp = float(mlp_model.predict_proba(X_scaled)[0, 1])
    offline_unscaled_mlp = float(mlp_model.predict_proba(X_raw)[0, 1])

    res_mlp = engine.predict_ransomware(payload, model_tier="deep_mlp_neuralnet")
    assert np.isclose(res_mlp["raw_score"], round(offline_scaled_mlp, 4), atol=1e-4)
    # Must strictly differ from unscaled evaluation
    assert not np.isclose(offline_scaled_mlp, offline_unscaled_mlp, atol=1e-4)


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

    # Identical model scores and bands
    assert res_111k8["raw_score"] == res_clean["raw_score"]
    assert res_13am4["raw_score"] == res_clean["raw_score"]
    assert res_none["raw_score"] == res_clean["raw_score"]
    assert res_111k8["score_band"] == res_clean["score_band"]
    assert res_111k8["flagged_by_legacy_model"] == res_clean["flagged_by_legacy_model"]

    # Address echo and used-by-model flag
    assert res_111k8["address"] == "111K8kZAEnJg245r2cM6y9zgJGHZtJPy6"
    assert res_111k8["address_used_by_model"] is False
    assert res_none["address"] is None
    assert res_none["address_used_by_model"] is False

    # Inputs defaulted must NOT be present
    assert "inputs_defaulted" not in res_111k8

    # Evaluate composite risk with provenance
    prov = {
        "ransomware": {
            "model_id": "xgboost",
            "version": res_111k8.get("model_artifact_sha256", "test"),
            "data_source": "manual_features",
            "evaluation_state": "evaluated",
        }
    }
    risk_111k8 = engine.predict_risk({
        "entity_id": payload_111k8["address"],
        "ransomware_score": res_111k8["raw_score"],
        "signal_provenance": prov,
    })
    risk_clean = engine.predict_risk({
        "entity_id": payload_clean["address"],
        "ransomware_score": res_clean["raw_score"],
        "signal_provenance": prov,
    })

    assert risk_111k8["composite_risk_score"] == risk_clean["composite_risk_score"]
    assert risk_111k8["score_band"] == risk_clean["score_band"]
    assert "ransomware_family" not in risk_111k8["signals"]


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
    assert score_xgb["raw_score"] == score_large["raw_score"]

    # Reverse registry order
    original_items = list(engine.registry.tabular_models.items())
    engine.registry.tabular_models = dict(reversed(original_items))

    score_xgb_rev = engine.predict_ransomware(features, model_tier="xgboost")
    score_large_rev = engine.predict_ransomware(features, model_tier="large")
    assert score_xgb_rev["model_name"] == "xgboost"
    assert score_large_rev["model_name"] == "xgboost"
    assert score_xgb_rev["raw_score"] == score_xgb["raw_score"]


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


@pytest.fixture(scope="module")
def server_url():
    port = 8899
    server = run_serving_server(port=port)
    thread = threading.Thread(target=server.serve_forever)
    thread.daemon = True
    thread.start()
    time.sleep(0.3)
    yield f"http://127.0.0.1:{port}"
    server.shutdown()


def post_json(base_url: str, endpoint: str, data: dict):
    req = urllib.request.Request(
        f"{base_url}{endpoint}",
        data=json.dumps(data).encode("utf-8"),
        headers={"Content-Type": "application/json"}
    )
    return urllib.request.urlopen(req)


def post_json_error(base_url: str, endpoint: str, data: dict):
    try:
        post_json(base_url, endpoint, data)
        pytest.fail(f"Expected HTTPError on {endpoint}")
    except urllib.error.HTTPError as err:
        err_data = json.loads(err.read().decode("utf-8"))
        return err.code, err_data


VALID_BH_PAYLOAD = {
    "address": "111K8kZAEnJg245r2cM6y9zgJGHZtJPy6",
    "income": 500000.0,
    "looped": 2.0,
    "count": 5.0,
    "length": 10.0,
    "weight": 0.5,
    "neighbors": 8.0,
    "model_tier": "xgboost"
}


def test_server_health_and_models(server_url):
    req = urllib.request.urlopen(f"{server_url}/health")
    assert req.status == 200
    data = json.loads(req.read().decode("utf-8"))
    assert data["status"] == "healthy"


def test_predict_ransomware_success(server_url):
    resp = post_json(server_url, "/predict/ransomware", VALID_BH_PAYLOAD)
    assert resp.status == 200
    res_body = json.loads(resp.read().decode("utf-8"))
    assert res_body["input_mode"] == "manual_features"
    assert res_body["address_used_by_model"] is False
    assert res_body["model_name"] == "xgboost"
    assert "model_artifact_sha256" in res_body
    assert res_body["feature_contract_version"] == "1.0.0"
    assert res_body["model_status"] == "legacy_unvalidated"
    assert res_body["score_label"] == "Model score (uncalibrated)"
    assert res_body["score_band"] in ["LOW", "MEDIUM", "HIGH"]
    assert "raw_score" in res_body
    assert "flagged_by_legacy_model" in res_body
    assert "probability" not in res_body
    assert "is_ransomware" not in res_body
    assert "inputs_defaulted" not in res_body


def test_predict_ransomware_optional_address(server_url):
    no_addr_payload = {k: v for k, v in VALID_BH_PAYLOAD.items() if k != "address"}
    resp = post_json(server_url, "/predict/ransomware", no_addr_payload)
    assert resp.status == 200
    res_body = json.loads(resp.read().decode("utf-8"))
    assert res_body["address"] is None
    assert res_body["address_used_by_model"] is False


def test_predict_ransomware_validation_missing_feature(server_url):
    missing_feat = dict(VALID_BH_PAYLOAD)
    del missing_feat["length"]
    code, err = post_json_error(server_url, "/predict/ransomware", missing_feat)
    assert code == 422
    assert err["error_code"] == "validation_error"
    assert "Missing required feature: 'length'" in err["message"]


def test_predict_ransomware_validation_boolean_rejected(server_url):
    bool_feat = dict(VALID_BH_PAYLOAD, count=True)
    code, err = post_json_error(server_url, "/predict/ransomware", bool_feat)
    assert code == 422
    assert err["error_code"] == "validation_error"
    assert "boolean is not allowed" in err["message"]


def test_predict_ransomware_validation_none_rejected(server_url):
    none_feat = dict(VALID_BH_PAYLOAD, income=None)
    code, err = post_json_error(server_url, "/predict/ransomware", none_feat)
    assert code == 422
    assert err["error_code"] == "validation_error"
    assert "cannot be null" in err["message"]


@pytest.mark.parametrize("bad_val", ["heavy", "nan", "inf"])
def test_predict_ransomware_validation_non_numeric_and_nan_inf(server_url, bad_val):
    bad_feat = dict(VALID_BH_PAYLOAD, weight=bad_val)
    code, err = post_json_error(server_url, "/predict/ransomware", bad_feat)
    assert code == 422
    assert err["error_code"] == "validation_error"
    assert "must be a finite number" in err["message"]


def test_predict_ransomware_validation_negative_rejected(server_url):
    neg_feat = dict(VALID_BH_PAYLOAD, income=-500.0)
    code, err = post_json_error(server_url, "/predict/ransomware", neg_feat)
    assert code == 422
    assert err["error_code"] == "validation_error"
    assert "cannot be negative" in err["message"]


def test_predict_ransomware_validation_cap_exceeded(server_url):
    cap_feat = dict(VALID_BH_PAYLOAD, income=1e20)
    code, err = post_json_error(server_url, "/predict/ransomware", cap_feat)
    assert code == 422
    assert err["error_code"] == "validation_error"
    assert "exceeds maximum allowed value" in err["message"]


def test_predict_risk_unsupported_blockchain(server_url):
    bad_chain = dict(VALID_BH_PAYLOAD, blockchain="ETH")
    code, err = post_json_error(server_url, "/predict/risk", bad_chain)
    assert code == 422
    assert err["error_code"] == "unsupported_chain"


def test_predict_ransomware_unknown_model_tier(server_url):
    bad_tier = dict(VALID_BH_PAYLOAD, model_tier="unsupported_tier")
    code, err = post_json_error(server_url, "/predict/ransomware", bad_tier)
    assert code == 422
    assert err["error_code"] == "unknown_model_tier"


def test_predict_ransomware_invalid_address(server_url):
    bad_addr = dict(VALID_BH_PAYLOAD, address="not_a_valid_bitcoin_address")
    code, err = post_json_error(server_url, "/predict/ransomware", bad_addr)
    assert code == 400
    assert err["error_code"] == "invalid_address"


def test_predict_risk_honest_response_contract(server_url):
    risk_resp = post_json(server_url, "/predict/risk", VALID_BH_PAYLOAD)
    assert risk_resp.status == 200
    risk_data = json.loads(risk_resp.read().decode("utf-8"))
    assert risk_data["status"] == "success"
    assessment = risk_data["risk_assessment"]
    assert assessment["input_mode"] == "manual_features"
    assert assessment["address_used_by_model"] is False
    assert assessment["model_name"] == "xgboost"
    assert "model_artifact_sha256" in assessment
    assert assessment["model_status"] == "legacy_unvalidated"
    assert assessment["score_label"] == "Model score (uncalibrated)"
    assert assessment["score_band"] in ["LOW", "MEDIUM", "HIGH"]
    assert "risk_tier" not in assessment
    assert "risk_level" not in assessment
    assert "probability" not in assessment["ransomware_prediction"]
    assert "raw_score" in assessment["ransomware_prediction"]
    assert "score_band" in assessment["ransomware_prediction"]
    assert "flagged_by_legacy_model" in assessment["ransomware_prediction"]
    assert "family" not in assessment["ransomware_prediction"]
    assert "confidence" not in assessment["ransomware_prediction"]
    assert "inputs_defaulted" not in assessment
    assert assessment["flags"]["peel_chain"] is None
    assert assessment["flags"]["fan_out"] is None
    assert assessment["flags"]["fan_in"] is None
    assert "Target Feed:" not in assessment["evidence_chain"][0]
    assert assessment["evidence_chain"][0].startswith("Evaluated engine:")
    assert "Only one signal evaluated: legacy tabular model score from manually supplied features. Graph, anomaly and pattern signals were not computed." in assessment["evidence_chain"]


def test_predict_ransomware_missing_model_503(server_url):
    saved_dt = ServingAPIHandler.engine.registry.tabular_models.pop("decisiontree", None)
    try:
        code, err = post_json_error(server_url, "/predict/ransomware", dict(VALID_BH_PAYLOAD, model_tier="decisiontree"))
        assert code == 503
        assert err["error_code"] == "model_unavailable"
    finally:
        if saved_dt is not None:
            ServingAPIHandler.engine.registry.tabular_models["decisiontree"] = saved_dt


def test_predict_ransomware_missing_scaler_503(server_url):
    saved_scaler = ServingAPIHandler.engine.registry.scaler
    try:
        ServingAPIHandler.engine.registry.scaler = None
        code, err = post_json_error(server_url, "/predict/ransomware", dict(VALID_BH_PAYLOAD, model_tier="logisticregression"))
        assert code == 503
        assert err["error_code"] == "model_unavailable"
        assert "Feature scaler required" in err["message"]
    finally:
        ServingAPIHandler.engine.registry.scaler = saved_scaler


def test_predict_ransomware_broken_scaler_500(server_url):
    class BrokenScaler:
        n_features_in_ = 99
        def transform(self, X): return X
    saved_scaler = ServingAPIHandler.engine.registry.scaler
    try:
        ServingAPIHandler.engine.registry.scaler = BrokenScaler()
        code, err = post_json_error(server_url, "/predict/ransomware", dict(VALID_BH_PAYLOAD, model_tier="logisticregression"))
        assert code == 500
        assert err["error_code"] == "feature_mismatch"
        assert "dimensions do not match" in err["message"]
    finally:
        ServingAPIHandler.engine.registry.scaler = saved_scaler


def test_legacy_multiclass_shim_preserves_binary_predictions():
    """
    Temporary compatibility shim test:
    Demonstrates that setting model.multi_class = "auto" on the legacy LogisticRegression
    artifact (pickled under scikit-learn 1.9.0 without self.multi_class) produces
    bit-identical predictions to the direct sigmoid mathematical formula sigma(z) = 1 / (1 + e^-z)
    under runtime scikit-learn 1.5.2, without altering binary classification behavior.
    This temporary shim will be removed upon P0-04 retraining.
    """
    engine = InferenceEngine()
    model = engine.registry.tabular_models["logisticregression"]
    scaler = engine.registry.scaler
    assert scaler is not None

    test_features = {
        "length": 18.0,
        "weight": 0.008,
        "count": 1.0,
        "looped": 0.0,
        "neighbors": 2.0,
        "income": 2.5e9
    }
    df_raw = pd.DataFrame([test_features])
    df_feat = bitcoinheist_features(df_raw)
    X_scaled = scaler.transform(df_feat[DEFAULT_FEATURE_COLS].fillna(0).values)

    # Exact sigmoid calculation from model parameters: z = X @ coef_.T + intercept_
    z = (X_scaled @ model.coef_.T + model.intercept_).ravel()
    exact_sigmoid = float(1.0 / (1.0 + np.exp(-z[0])))

    # Inference engine score via multi_class="auto" shim
    model.multi_class = "auto"
    engine_score = float(model.predict_proba(X_scaled)[0, 1])

    # Must be identical within floating point precision (1e-12)
    assert abs(exact_sigmoid - engine_score) < 1e-12
