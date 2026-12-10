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
    finally:
        srv.shutdown()
        srv.server_close()
