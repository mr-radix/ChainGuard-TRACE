"""AUD-02 regression tests: strict allowlist input validation on ALL body-accepting routes."""

import json
import re
import threading
import urllib.error
import urllib.request
from pathlib import Path

import pytest

from api.server import TraceServiceState, create_server

BANNED_AND_UNKNOWN_KEYS = [
    "score",
    "gnn_score",
    "tabular_score",
    "risk_score",
    "calibrated_risk",
    "probability",
    "my_risk_field",
    "__proto__",
    "constructor",
    "prototype",
    "unexpected_extra",
]


def _req(port: int, method: str, path: str, body: bytes | dict | None = None, headers: dict | None = None):
    url = f"http://127.0.0.1:{port}{path}"
    data = json.dumps(body).encode("utf-8") if isinstance(body, dict) else body
    hdrs = {"Content-Type": "application/json"} if body is not None else {}
    if headers:
        hdrs.update(headers)
    r = urllib.request.Request(url, data=data, headers=hdrs, method=method)
    try:
        with urllib.request.urlopen(r, timeout=5) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read().decode("utf-8"))


def test_every_post_route_is_in_validation_registry():
    from api.validation import ROUTE_ALLOWLISTS

    discovered: set[str] = set()
    server_src = Path("api/server.py").read_text(encoding="utf-8")
    pub_src = Path("api/routes_public.py").read_text(encoding="utf-8")

    for m in re.finditer(r'self\.path\s*==\s*"(/v1/[^"]+)"', server_src):
        p = m.group(1)
        if p not in {"/v1/models", "/v1/heuristics", "/v1/lab/comparison", "/v1/score/rows/template", "/v1/live/status", "/v1/public-lists", "/v1/account/me", "/v1/account/export"}:
            discovered.add(p)
    # GET+POST shared paths
    discovered.update({"/v1/heuristics", "/v1/account/sessions", "/v1/account/api-keys"})

    for m in re.finditer(r'subpath\s*==\s*"(/v1/[^"]+)"', pub_src):
        p = m.group(1)
        if p in {"/v1/score", "/v1/score/rows", "/v1/score/graph", "/v1/heuristics", "/v1/live/check"}:
            discovered.add("/v1/public/" + p.removeprefix("/v1/"))
    for m in re.finditer(r'path\s*==\s*"(/v1/auth/[^"]+)"', pub_src):
        discovered.add(m.group(1))

    missing = discovered - set(ROUTE_ALLOWLISTS.keys())
    assert not missing, f"Routes missing from api.validation.ROUTE_ALLOWLISTS: {sorted(missing)}"


@pytest.mark.skipif(
    not Path("artifacts/release/allowlist.json").is_file(),
    reason="Release artifact absent in clean clone (gitignored); covered by test_clean_clone_synthetic_api.py",
)
def test_all_body_routes_reject_banned_unknown_and_duplicate_keys(tmp_path):
    state = TraceServiceState(db_path=str(tmp_path / "aud02.db"))
    state.rate_limit_per_minute = 2000
    srv = create_server(host="127.0.0.1", port=0, state=state)
    port = srv.server_address[1]
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()

    try:
        # Register + login an analyst user for authenticated routes
        st, _ = _req(port, "POST", "/v1/auth/register", {
            "username": "aud02user",
            "password": "StrongPassword123!",
            "age_18_confirmed": True,
            "consent_accepted": True,
        })
        assert st == 201
        st, sess = _req(port, "POST", "/v1/auth/login", {
            "username": "aud02user",
            "password": "StrongPassword123!",
        })
        assert st == 200
        auth_hdr = {"Authorization": f"Bearer {sess['token']}"}

        # Table-driven checks: (path, valid_base_payload, headers)
        cases = [
            ("/v1/auth/register", {"username": "u2", "password": "StrongPassword123!", "age_18_confirmed": True, "consent_accepted": True}, None),
            ("/v1/auth/login", {"username": "aud02user", "password": "StrongPassword123!"}, None),
            ("/v1/public/score", {"subject_type": "transaction", "subject_id": "1", "blockchain": "BTC"}, None),
            ("/v1/public/score/rows", {"rows": [{"feature_1": 0.1}]}, None),
            ("/v1/public/heuristics", {"edges": [{"source": "a", "target": "b", "amount": 1.0}]}, None),
            ("/v1/public/live/check", {"blockchain": "BTC", "subject_type": "address", "subject_id": "1A1zP1eP5QGefi2DMPTfTL5SLmv7DivfNa"}, None),
            ("/v1/score", {"subject_type": "transaction", "subject_id": "1", "blockchain": "BTC"}, auth_hdr),
            ("/v1/score/rows", {"rows": [{"feature_1": 0.1}]}, auth_hdr),
            ("/v1/heuristics", {"edges": [{"source": "a", "target": "b", "amount": 1.0}]}, auth_hdr),
            ("/v1/live/check", {"blockchain": "BTC", "subject_type": "address", "subject_id": "1A1zP1eP5QGefi2DMPTfTL5SLmv7DivfNa"}, auth_hdr),
            ("/v1/report", {"case_id": "nonexistent"}, auth_hdr),
            ("/v1/account/sessions", {"title": "s1", "tool": "rows", "result": {}}, auth_hdr),
            ("/v1/account/sessions/delete", {"id": 1}, auth_hdr),
            ("/v1/account/api-keys", {}, auth_hdr),
            ("/v1/account/api-keys/revoke", {"id": 1}, auth_hdr),
            ("/v1/admin/public-lists", {"list_id": "x"}, auth_hdr),
        ]

        for path, base, hdrs in cases:
            for bad_key in BANNED_AND_UNKNOWN_KEYS:
                payload = {**base, bad_key: 0.99}
                st_code, body = _req(port, "POST", path, payload, hdrs)
                assert st_code in (400, 403, 422), f"{path} accepted top-level '{bad_key}' with HTTP {st_code}: {body}"

            # Duplicate JSON key probe
            dup_raw = b'{"dup": 1, "dup": 2}'
            st_dup, body_dup = _req(port, "POST", path, dup_raw, hdrs)
            assert st_dup in (400, 403, 422), f"{path} accepted duplicate JSON key with HTTP {st_dup}: {body_dup}"

        # Nested row injection on /v1/public/score/rows
        for bad_key in BANNED_AND_UNKNOWN_KEYS:
            st_row, body_row = _req(port, "POST", "/v1/public/score/rows", {"rows": [{"feature_1": 0.1, bad_key: 0.99}]})
            assert st_row == 422, f"/v1/public/score/rows accepted nested row key '{bad_key}' with HTTP {st_row}: {body_row}"
    finally:
        srv.shutdown()
        srv.server_close()
