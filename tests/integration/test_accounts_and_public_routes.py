"""Integration tests for optional accounts, API keys, opt-in saved sessions, and public demo routes."""

import json
import threading
import urllib.error
import urllib.request

from pathlib import Path

import pytest

from api.server import TraceServiceState, create_server


def _req(url: str, method: str = "GET", data: dict | None = None, headers: dict | None = None):
    body = json.dumps(data).encode("utf-8") if data is not None else None
    hdrs = dict(headers or {})
    if body is not None:
        hdrs["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=body, headers=hdrs, method=method)
    try:
        with urllib.request.urlopen(req, timeout=5) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as err:
        return err.code, json.loads(err.read().decode("utf-8"))


@pytest.mark.skipif(
    not Path("artifacts/release/allowlist.json").is_file(),
    reason="Release artifact absent in clean clone (gitignored); covered by test_clean_clone_synthetic_api.py",
)
def test_public_routes_and_account_lifecycle():
    state = TraceServiceState(
        tokens={},
        allowlist_path="artifacts/release/allowlist.json",
        db_path=":memory:",
    )
    srv = create_server(host="127.0.0.1", port=0, state=state)
    port = srv.server_address[1]
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{port}"

    try:
        # 1. Anonymous Check Center routes work without auth
        st, lab = _req(f"{base}/v1/public/lab/comparison")
        assert st == 200
        assert lab["live_model_status"]["enabled"] is False

        st, br = _req(f"{base}/v1/public/benchmark/browse?step=40")
        assert st == 200
        tx_id = br["items"][0]["tx_id"]

        st, sc = _req(f"{base}/v1/public/score", method="POST", data={"subject_id": tx_id})
        assert st == 200
        assert sc["ephemeral"] is True
        assert sc["evidence"]["subject_id"] == tx_id

        # Ephemeral score is not stored in state.cases
        assert state.cases == {}

        # 2. Register requires 18+ and consent
        st, _ = _req(
            f"{base}/v1/auth/register",
            method="POST",
            data={"username": "researcher1", "password": "StrongPassword123!", "age_18_confirmed": False, "consent_accepted": True},
        )
        assert st == 422

        st, reg = _req(
            f"{base}/v1/auth/register",
            method="POST",
            data={"username": "researcher1", "password": "StrongPassword123!", "age_18_confirmed": True, "consent_accepted": True},
        )
        assert st == 201
        assert reg["user"]["store_history_opt_in"] is False

        # 3. Login & opt-in save session & delete
        st, login = _req(
            f"{base}/v1/auth/login",
            method="POST",
            data={"username": "researcher1", "password": "StrongPassword123!"},
        )
        assert st == 200
        tok = login["token"]
        auth = {"Authorization": f"Bearer {tok}"}

        st, saved = _req(
            f"{base}/v1/account/sessions",
            method="POST",
            data={"title": "Test check", "tool": "benchmark", "result": sc["evidence"]},
            headers=auth,
        )
        assert st == 201
        sid = saved["saved"]["id"]

        st, lst = _req(f"{base}/v1/account/sessions", headers=auth)
        assert st == 200
        assert len(lst["sessions"]) == 1

        # 4. API key creation + using API key + revocation
        st, ak = _req(f"{base}/v1/account/api-keys", method="POST", data={}, headers=auth)
        assert st == 201
        raw_key = ak["api_key"]["api_key"]
        key_id = ak["api_key"]["id"]

        st, models_res = _req(f"{base}/v1/models", headers={"Authorization": f"Bearer {raw_key}"})
        assert st == 200
        assert models_res["supported_chains"] == ["BTC"]

        st, _ = _req(f"{base}/v1/account/api-keys/revoke", method="POST", data={"id": key_id}, headers=auth)
        assert st == 200

        st, _ = _req(f"{base}/v1/models", headers={"Authorization": f"Bearer {raw_key}"})
        assert st == 401

        # 5. Export & delete session & delete account
        st, exp = _req(f"{base}/v1/account/export", headers=auth)
        assert st == 200
        assert exp["user"]["username"] == "researcher1"

        st, _ = _req(f"{base}/v1/account/sessions/delete", method="POST", data={"id": sid}, headers=auth)
        assert st == 200

        st, _ = _req(f"{base}/v1/account/delete", method="POST", data={}, headers=auth)
        assert st == 200
        st, _ = _req(f"{base}/v1/account/me", headers=auth)
        assert st == 401
    finally:
        srv.shutdown()
        srv.server_close()
