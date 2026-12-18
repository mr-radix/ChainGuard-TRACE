"""Regression tests for security audit fixes."""

from __future__ import annotations

import json
import threading
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pandas as pd
import pytest

from api.server import TraceServiceState, create_server
from api.validation import validate_route_payload
from src.chainguard_trace.forensics.clustering import common_input_clustering
from src.chainguard_trace.forensics.runner import MAX_HEURISTIC_EDGES, run_heuristics_on_graph
from src.chainguard_trace.live.provider import EsploraProvider, ProviderConfig


def _http_json(url: str, method: str = "GET", body: dict | None = None, headers: dict | None = None) -> tuple[int, dict]:
    data = json.dumps(body).encode("utf-8") if body is not None else None
    hdrs = {"Content-Type": "application/json", **(headers or {})}
    req = urllib.request.Request(url, data=data, headers=hdrs, method=method)
    try:
        with urllib.request.urlopen(req, timeout=5) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        return exc.code, json.loads(exc.read().decode("utf-8"))


def test_case_ownership_isolation():
    state = TraceServiceState(
        tokens={"tok-a1": "analyst", "tok-a2": "analyst", "tok-v1": "viewer", "tok-adm": "admin"},
        db_path=":memory:",
    )
    srv = create_server(host="127.0.0.1", port=0, state=state)
    port = srv.server_address[1]
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{port}"
    try:
        st, _ = _http_json(
            f"{base}/v1/score",
            method="POST",
            body={"case_id": "case-priv-1", "subject_type": "transaction", "subject_id": "12345"},
            headers={"Authorization": "Bearer tok-a1"},
        )
        assert st == 200

        # Other analyst cannot read, overwrite, or report another analyst's case
        st_get, _ = _http_json(f"{base}/v1/evidence/case-priv-1", headers={"Authorization": "Bearer tok-a2"})
        assert st_get == 403

        # Viewer has read-only RBAC access to evidence
        st_v, _ = _http_json(f"{base}/v1/evidence/case-priv-1", headers={"Authorization": "Bearer tok-v1"})
        assert st_v == 200

        st_rep, _ = _http_json(
            f"{base}/v1/report",
            method="POST",
            body={"case_id": "case-priv-1"},
            headers={"Authorization": "Bearer tok-a2"},
        )
        assert st_rep == 403

        st_ow, _ = _http_json(
            f"{base}/v1/score",
            method="POST",
            body={"case_id": "case-priv-1", "subject_type": "transaction", "subject_id": "99999"},
            headers={"Authorization": "Bearer tok-a2"},
        )
        assert st_ow == 403

        # Owner and admin can read
        st_own, _ = _http_json(f"{base}/v1/evidence/case-priv-1", headers={"Authorization": "Bearer tok-a1"})
        assert st_own == 200
        st_adm, _ = _http_json(f"{base}/v1/evidence/case-priv-1", headers={"Authorization": "Bearer tok-adm"})
        assert st_adm == 200
    finally:
        srv.shutdown()
        srv.server_close()


def test_trusted_proxy_rate_limit_separation():
    state = TraceServiceState(tokens={}, rate_limit_per_minute=2, db_path=":memory:")
    srv = create_server(host="127.0.0.1", port=0, state=state)
    port = srv.server_address[1]
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{port}"
    try:
        for _ in range(2):
            st, _ = _http_json(f"{base}/v1/public/lab/comparison", headers={"X-Forwarded-For": "203.0.113.10"})
            assert st == 200
        st_blocked, _ = _http_json(f"{base}/v1/public/lab/comparison", headers={"X-Forwarded-For": "203.0.113.10"})
        assert st_blocked == 429

        # Different forwarded client IP still has its own bucket
        st_other, _ = _http_json(f"{base}/v1/public/lab/comparison", headers={"X-Forwarded-For": "203.0.113.11"})
        assert st_other == 200
    finally:
        srv.shutdown()
        srv.server_close()


def test_union_find_iterative_and_tx_inputs_caps():
    rows = []
    for i in range(2500):
        rows.append({"tx_hash": f"tx-{i}", "address": f"addr-{i}"})
        rows.append({"tx_hash": f"tx-{i}", "address": f"addr-{i + 1}"})
    clusters = common_input_clustering(pd.DataFrame(rows))
    assert len(set(clusters.values())) == 1

    err = validate_route_payload("/v1/public/heuristics", {"tx_inputs": [{"tx_hash": "t1", "address": "a1", "extra": 1}]})
    assert err is not None
    with pytest.raises(ValueError, match="exceeds cap"):
        run_heuristics_on_graph({
            "edges": [{"source": "a", "target": "b"}],
            "tx_inputs": [{"tx_hash": "t", "address": "a"}] * (MAX_HEURISTIC_EDGES + 1),
        })


def test_esplora_rejects_redirects_and_bounds_cache():
    class _Handler(BaseHTTPRequestHandler):
        def log_message(self, format, *args):
            return

        def do_GET(self):
            if self.path.startswith("/tx/"):
                self.send_response(302)
                self.send_header("Location", "http://169.254.169.254/latest/meta-data/")
                self.end_headers()
                return
            body = json.dumps({"chain_stats": {"funded_txo_sum": 1, "spent_txo_sum": 0, "tx_count": 1}}).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    srv = ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
    port = srv.server_address[1]
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        provider = EsploraProvider(ProviderConfig(
            base_url=f"http://127.0.0.1:{port}",
            allow_private_hosts=True,
            max_cache_entries=2,
        ))
        with pytest.raises(PermissionError, match="redirects are disallowed"):
            provider._get_json("/tx/" + "a" * 64)

        provider._get_json("/address/a1")
        provider._get_json("/address/a2")
        provider._get_json("/address/a3")
        assert len(provider._cache) == 2
        assert "/address/a1" not in provider._cache
    finally:
        srv.shutdown()
        srv.server_close()


def test_live_check_rejects_invalid_subject_type():
    provider = EsploraProvider(ProviderConfig(base_url="http://127.0.0.1:9", allow_private_hosts=True))
    state = TraceServiceState(tokens={"tok-a": "analyst"}, provider=provider, db_path=":memory:")
    srv = create_server(host="127.0.0.1", port=0, state=state)
    port = srv.server_address[1]
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{port}"
    try:
        st_pub, body_pub = _http_json(
            f"{base}/v1/public/live/check",
            method="POST",
            body={"subject_type": "block", "subject_id": "12345"},
        )
        assert st_pub == 422
        assert body_pub["error_code"] == "invalid_subject_type"

        st_priv, body_priv = _http_json(
            f"{base}/v1/live/check",
            method="POST",
            body={"subject_type": "block", "subject_id": "12345"},
            headers={"Authorization": "Bearer tok-a"},
        )
        assert st_priv == 422
        assert body_priv["error_code"] == "invalid_subject_type"
    finally:
        srv.shutdown()
        srv.server_close()


def test_docker_compose_does_not_publish_cleartext_8090():
    compose = Path("docker-compose.yml").read_text(encoding="utf-8")
    assert '"8090:8090"' not in compose
    assert "expose:" in compose
