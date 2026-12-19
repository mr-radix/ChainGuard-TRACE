"""Security & contract tests for ChainGuard-TRACE API and VerifiedArtifactLoader."""

import json
import threading
import urllib.error
import urllib.request

import pytest
import torch

from api.artifact_loader import VerifiedArtifactLoader, sha256_file
from api.server import TraceServiceState, create_server


def _req(url: str, method: str = "GET", data: dict | None = None, headers: dict | None = None):
    body = json.dumps(data).encode("utf-8") if data is not None else None
    hdrs = dict(headers or {})
    if body is not None:
        hdrs["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=body, headers=hdrs, method=method)
    try:
        with urllib.request.urlopen(req, timeout=5) as resp:
            return resp.status, dict(resp.headers), json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        return e.code, dict(e.headers), json.loads(e.read().decode("utf-8"))


def test_verified_artifact_loader_blocks_unlisted_and_tampered(tmp_path):
    ckpt = tmp_path / "weights.pt"
    torch.save({"w": torch.tensor([1.0, 2.0])}, ckpt)
    digest = sha256_file(str(ckpt))

    loader = VerifiedArtifactLoader(allowlist={"good_model": digest})
    loaded = loader.load_torch_weights_only("good_model", str(ckpt))
    assert "w" in loaded

    with pytest.raises(PermissionError, match="not in the verified SHA-256 allowlist"):
        loader.load_torch_weights_only("unlisted_model", str(ckpt))

    bad_loader = VerifiedArtifactLoader(allowlist={"good_model": "0" * 64})
    with pytest.raises(PermissionError, match="SHA-256 mismatch"):
        bad_loader.load_torch_weights_only("good_model", str(ckpt))


def test_api_auth_rbac_cors_and_evidence_flow():
    state = TraceServiceState(
        tokens={"viewer-tok": "viewer", "analyst-tok": "analyst"},
        allowed_origins=["http://localhost:8090"],
    )
    srv = create_server(host="127.0.0.1", port=0, state=state)
    port = srv.server_address[1]
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    base = f"http://127.0.0.1:{port}"

    try:
        # 1. Health & Dashboard are public
        st, _, body = _req(f"{base}/health")
        assert st == 200
        assert len(body["non_claims"]) == 5
        with urllib.request.urlopen(f"{base}/dashboard", timeout=5) as resp:
            assert resp.status == 200
            assert "ChainGuard-TRACE" in resp.read().decode("utf-8")

        # 2. Unauthenticated rejected
        st, _, _ = _req(f"{base}/v1/models")
        assert st == 401

        # 3. CORS: allowed vs disallowed origin
        st, hdrs, _ = _req(f"{base}/v1/models", headers={"Authorization": "Bearer viewer-tok", "Origin": "http://localhost:8090"})
        assert st == 200
        assert hdrs.get("Access-Control-Allow-Origin") == "http://localhost:8090"

        st, hdrs, _ = _req(f"{base}/v1/models", headers={"Authorization": "Bearer viewer-tok", "Origin": "https://evil.example"})
        assert st == 200
        assert "Access-Control-Allow-Origin" not in hdrs

        # 3b. /health allows cross-origin liveness checks & HEAD
        st, hdrs, _ = _req(f"{base}/health", headers={"Origin": "https://any-frontend.vercel.app"})
        assert st == 200
        assert hdrs.get("Access-Control-Allow-Origin") == "*"
        req_head = urllib.request.Request(f"{base}/health", method="HEAD")
        with urllib.request.urlopen(req_head, timeout=5) as resp:
            assert resp.status == 200

        # 3c. Wildcard & trailing-slash normalization in allowed_origins
        assert state.is_origin_allowed("http://localhost:8090/")
        wc_state = TraceServiceState(
            tokens={"t": "viewer"},
            allowed_origins=["https://*.vercel.app/", "https://example.com/"],
        )
        assert wc_state.is_origin_allowed("https://chainguard-trace.vercel.app")
        assert wc_state.is_origin_allowed("https://example.com")
        assert not wc_state.is_origin_allowed("http://chainguard-trace.vercel.app")
        assert not wc_state.is_origin_allowed("https://evil.example")

        # 4. Viewer cannot POST /v1/score (RBAC 403)
        st, _, _ = _req(f"{base}/v1/score", method="POST", data={"subject_id": "tx1"}, headers={"Authorization": "Bearer viewer-tok"})
        assert st == 403

        # 5. Analyst: non-BTC rejected (422), caller_score rejected (422)
        st, _, _ = _req(f"{base}/v1/score", method="POST", data={"blockchain": "ETH", "subject_id": "0x123"}, headers={"Authorization": "Bearer analyst-tok"})
        assert st == 422
        st, _, _ = _req(f"{base}/v1/score", method="POST", data={"subject_id": "tx1", "caller_score": 0.9}, headers={"Authorization": "Bearer analyst-tok"})
        assert st == 422

        # 6. Valid score -> fetch evidence -> generate grounded report
        st, _, res = _req(f"{base}/v1/score", method="POST", data={"case_id": "c-100", "subject_id": "tx-100"}, headers={"Authorization": "Bearer analyst-tok"})
        assert st == 200
        assert res["evidence"]["case_id"] == "c-100"

        st, _, ev_res = _req(f"{base}/v1/evidence/c-100", headers={"Authorization": "Bearer viewer-tok"})
        assert st == 200
        assert ev_res["evidence"]["subject_id"] == "tx-100"

        st, _, rep_res = _req(f"{base}/v1/report", method="POST", data={"case_id": "c-100"}, headers={"Authorization": "Bearer analyst-tok"})
        assert st == 200
        assert rep_res["report"]["verification"]["metrics"]["unsupported_claim_rate"] == 0.0

        # 7. All score-like extra keys rejected with 422
        for bad_key in ("caller_score", "gnn_score", "tabular_score", "risk_score", "calibrated_risk", "probability", "score"):
            st, _, err = _req(
                f"{base}/v1/score",
                method="POST",
                data={"subject_id": "tx-100", bad_key: 0.99},
                headers={"Authorization": "Bearer analyst-tok"},
            )
            assert st == 422
            assert err["error_code"] == "unprovenanced_or_unexpected_field"
    finally:
        srv.shutdown()
        srv.server_close()


def test_tampered_release_artifact_blocks_startup(tmp_path):
    from pathlib import Path

    from api.artifact_loader import sha256_file as _sha

    xgb_file = tmp_path / "champion_xgb.json"
    xgb_file.write_text("{}", encoding="utf-8")
    meta_file = tmp_path / "champion_metadata.json"
    meta_file.write_text('{"model_id": "m1"}', encoding="utf-8")
    allow_file = tmp_path / "allowlist.json"
    allow_file.write_text(
        json.dumps(
            {
                "sha256_allowlist": {
                    "champion_xgb": _sha(str(xgb_file)),
                    "champion_metadata": "0" * 64,  # tampered!
                },
                "files": {
                    "champion_xgb": str(xgb_file),
                    "champion_metadata": str(meta_file),
                },
            }
        ),
        encoding="utf-8",
    )
    with pytest.raises(PermissionError, match="SHA-256 mismatch"):
        TraceServiceState(allowlist_path=Path(allow_file))


def test_live_scoring_with_release_artifact():
    from pathlib import Path

    allow_path = Path("artifacts/release/allowlist.json")
    if not allow_path.is_file():
        pytest.skip("artifacts/release/allowlist.json not built")

    state = TraceServiceState(tokens={"analyst-tok": "analyst"}, allowlist_path=allow_path)
    srv = create_server(host="127.0.0.1", port=0, state=state)
    port = srv.server_address[1]
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    base = f"http://127.0.0.1:{port}"
    try:
        st, _, m_res = _req(f"{base}/v1/models", headers={"Authorization": "Bearer analyst-tok"})
        assert st == 200
        model_ids = {m["model_id"] for m in m_res["models"]}
        assert "elliptic_xgb_platt_champion" in model_ids
        if "elliptic_graphsage_2layer_both" in model_ids:
            gs = next(m for m in m_res["models"] if m["model_id"] == "elliptic_graphsage_2layer_both")
            assert gs["role"] == "lower_performing_comparison"

        # Score a real Elliptic transaction ID from the indexed store
        real_tx = str(next(iter(state.runtime.tx_to_idx.keys())))
        st, _, s_res = _req(
            f"{base}/v1/score",
            method="POST",
            data={"case_id": "live-1", "subject_id": real_tx},
            headers={"Authorization": "Bearer analyst-tok"},
        )
        assert st == 200
        ev = s_res["evidence"]
        assert ev["components"][0]["evaluation_state"] == "evaluated"
        assert ev["evidence_records"][0]["source_pointers"][0].startswith(f"elliptic:{real_tx}:")
    finally:
        srv.shutdown()
        srv.server_close()
