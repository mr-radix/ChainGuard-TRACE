"""AUD-04 clean-clone fixture test: always runs without Dataset/ or artifacts/release/."""

import hashlib
import json
import threading
import urllib.error
import urllib.request
from pathlib import Path

import numpy as np
import xgboost as xgb

from api.server import TraceServiceState, create_server


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _req(port: int, method: str, path: str, body: dict | None = None):
    url = f"http://127.0.0.1:{port}{path}"
    data = json.dumps(body).encode("utf-8") if body is not None else None
    hdrs = {"Content-Type": "application/json"} if body is not None else {}
    r = urllib.request.Request(url, data=data, headers=hdrs, method=method)
    try:
        with urllib.request.urlopen(r, timeout=5) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read().decode("utf-8"))


def test_clean_clone_synthetic_api_and_strict_validation(tmp_path):
    """Build a synthetic allowlisted model in tmp_path so API, OOD abstention, and AUD-02 run in any clean clone."""
    rng = np.random.default_rng(42)
    X = rng.normal(0.0, 1.0, size=(40, 4)).astype(np.float32)
    y = (X[:, 0] > 0.0).astype(int)
    clf = xgb.XGBClassifier(n_estimators=4, max_depth=2, random_state=42, eval_metric="logloss")
    clf.fit(X, y)

    xgb_path = tmp_path / "synth_xgb.json"
    clf.save_model(xgb_path)

    npz_path = tmp_path / "synth_index.npz"
    np.savez(
        npz_path,
        tx_ids=np.array([1001, 1002], dtype=np.int64),
        time_steps=np.array([40, 45], dtype=np.int32),
        X_raw=X[:2],
        y=y[:2],
    )

    meta_path = tmp_path / "synth_meta.json"
    meta_path.write_text(json.dumps({
        "model_id": "synthetic_xgb_fixture",
        "version": "test-0.1",
        "data_source": "synthetic_fixture",
        "calibration_status": "fitted",
        "validation_period": "synthetic",
        "split_id": "synthetic_chronological",
        "feature_cols": ["feature_1", "feature_2", "feature_3", "feature_4"],
        "preprocessor": {"mean": [0.0, 0.0, 0.0, 0.0], "std": [1.0, 1.0, 1.0, 1.0]},
        "platt_calibrator": {"coef": 1.0, "intercept": 0.0},
        "policy": {"abstention": {"high_risk_threshold": 0.65, "low_risk_threshold": 0.25, "max_missing_fraction": 0.2}},
        "drift_detector": {"train_mean": [0.0, 0.0, 0.0, 0.0], "train_std": [1.0, 1.0, 1.0, 1.0], "threshold": 2.5},
    }), encoding="utf-8")

    allow_path = tmp_path / "allowlist.json"
    allow_path.write_text(json.dumps({
        "files": {
            "champion_xgb": str(xgb_path),
            "champion_metadata": str(meta_path),
            "feature_index": str(npz_path),
        },
        "sha256_allowlist": {
            "champion_xgb": _sha256(xgb_path),
            "champion_metadata": _sha256(meta_path),
            "feature_index": _sha256(npz_path),
        },
    }), encoding="utf-8")

    state = TraceServiceState(tokens={}, allowlist_path=str(allow_path), db_path=str(tmp_path / "db.sqlite"))
    srv = create_server(host="127.0.0.1", port=0, state=state)
    port = srv.server_address[1]
    threading.Thread(target=srv.serve_forever, daemon=True).start()

    try:
        st, body = _req(port, "GET", "/health")
        assert st == 200 and body["status"] == "ok"

        # Valid synthetic row
        st, res = _req(port, "POST", "/v1/public/score/rows", {"rows": [{"feature_1": 0.2, "feature_2": 0.1, "feature_3": 0.0, "feature_4": -0.1}]})
        assert st == 200 and len(res["results"]) == 1

        # OOD row must abstain
        st, ood = _req(port, "POST", "/v1/public/score/rows", {"rows": [{"feature_1": 9999.0, "feature_2": 9999.0, "feature_3": 9999.0, "feature_4": 9999.0}]})
        assert st == 200 and ood["results"][0]["decision_status"] == "insufficient_evidence"

        # Score-like key must be rejected (AUD-02)
        st, err = _req(port, "POST", "/v1/public/score/rows", {"rows": [{"feature_1": 0.1, "gnn_score": 0.99}]})
        assert st == 422
    finally:
        srv.shutdown()
        srv.server_close()
