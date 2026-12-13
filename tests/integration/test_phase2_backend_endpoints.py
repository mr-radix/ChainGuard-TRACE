"""Integration and security tests for Phase 2 backend endpoints."""

import json
import threading
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

from pathlib import Path

import pytest

from api.server import TraceServiceState, create_server
from src.chainguard_trace.live.provider import EsploraProvider, ProviderConfig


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


class _MockEsploraHandler(BaseHTTPRequestHandler):
    fail_mode = False

    def log_message(self, format, *args):
        return

    def do_GET(self):
        if _MockEsploraHandler.fail_mode:
            self.send_response(500)
            self.end_headers()
            return
        if self.path.startswith("/address/") and self.path.endswith("/txs"):
            payload = [
                {
                    "txid": "a" * 64,
                    "vin": [{"prevout": {"scriptpubkey_address": "1A1zP1eP5QGefi2DMPTfTL5SLmv7DivfNa", "value": 100000000}}],
                    "vout": [{"scriptpubkey_address": "1BitcoinEaterAddressDontSendf59kuE", "value": 99990000}],
                }
            ]
        elif self.path.startswith("/address/"):
            payload = {"chain_stats": {"tx_count": 1, "funded_txo_sum": 100000000, "spent_txo_sum": 0}}
        else:
            self.send_response(404)
            self.end_headers()
            return
        body = json.dumps(payload).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def test_ssrf_guard_blocks_private_host_by_default():
    with pytest.raises(ValueError, match="private/loopback"):
        EsploraProvider(ProviderConfig(base_url="http://127.0.0.1:8080"))


@pytest.mark.skipif(
    not Path("artifacts/release/allowlist.json").is_file(),
    reason="Release artifact absent in clean clone (gitignored); covered by test_clean_clone_synthetic_api.py",
)
def test_phase2_endpoints_rows_lab_benchmark_live_and_public_lists():
    _MockEsploraHandler.fail_mode = False
    mock_srv = HTTPServer(("127.0.0.1", 0), _MockEsploraHandler)
    mock_port = mock_srv.server_address[1]
    threading.Thread(target=mock_srv.serve_forever, daemon=True).start()

    provider = EsploraProvider(
        ProviderConfig(base_url=f"http://127.0.0.1:{mock_port}", allow_private_hosts=True, circuit_failure_threshold=2)
    )
    state = TraceServiceState(
        tokens={"viewer-tok": "viewer", "analyst-tok": "analyst", "admin-tok": "admin"},
        allowlist_path="artifacts/release/allowlist.json",
        provider=provider,
    )
    srv = create_server(host="127.0.0.1", port=0, state=state)
    port = srv.server_address[1]
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{port}"

    try:
        # 1. Lab comparison
        st, lab = _req(f"{base}/v1/lab/comparison", headers={"Authorization": "Bearer viewer-tok"})
        assert st == 200
        assert lab["live_model_status"]["enabled"] is False
        assert len(lab["evaluation_cards"]) >= 4

        # 2. Benchmark browse & subgraph (no raw feature vectors)
        st, br = _req(f"{base}/v1/benchmark/browse?step=40", headers={"Authorization": "Bearer viewer-tok"})
        assert st == 200
        assert br["annotations_hidden"] is True
        assert len(br["items"]) > 0
        first_tx = br["items"][0]["tx_id"]
        assert "features" not in br["items"][0]

        st, sub = _req(f"{base}/v1/benchmark/subgraph/{first_tx}", headers={"Authorization": "Bearer viewer-tok"})
        assert st == 200
        assert sub["center_tx_id"] == first_tx

        # 3. Rows template & scoring (normal + OOD abstention + forbidden key)
        st, tpl = _req(f"{base}/v1/score/rows/template", headers={"Authorization": "Bearer viewer-tok"})
        assert st == 200
        cols = tpl["feature_cols"]
        assert len(cols) == 165

        ood_row = {c: 9999.0 for c in cols}
        st, row_res = _req(
            f"{base}/v1/score/rows",
            method="POST",
            data={"rows": [ood_row]},
            headers={"Authorization": "Bearer analyst-tok"},
        )
        assert st == 200
        assert row_res["results"][0]["decision_status"] == "insufficient_evidence"
        assert row_res["results"][0]["abstention_reason"] == "ood_abstain"

        st, _ = _req(
            f"{base}/v1/score/rows",
            method="POST",
            data={"rows": [{**ood_row, "score": 0.9}]},
            headers={"Authorization": "Bearer analyst-tok"},
        )
        assert st == 422

        # 4. Live status & live check (BTC only, pattern_only + model_disabled)
        st, lstat = _req(f"{base}/v1/live/status", headers={"Authorization": "Bearer viewer-tok"})
        assert st == 200
        assert lstat["live_model"]["enabled"] is False

        st, _ = _req(
            f"{base}/v1/live/check",
            method="POST",
            data={"blockchain": "ETH", "subject_type": "address", "subject_id": "0x123"},
            headers={"Authorization": "Bearer analyst-tok"},
        )
        assert st == 422

        btc_addr = "1A1zP1eP5QGefi2DMPTfTL5SLmv7DivfNa"
        st, lchk = _req(
            f"{base}/v1/live/check",
            method="POST",
            data={"blockchain": "BTC", "subject_type": "address", "subject_id": btc_addr},
            headers={"Authorization": "Bearer analyst-tok"},
        )
        assert st == 200
        assert lchk["decision_status"] == "pattern_only"
        assert lchk["live_model"]["enabled"] is False
        assert lchk["public_source_matches"] == []

        # 5. Public list import (admin only) & exact match
        list_payload = {
            "list_id": "test-sanctions-demo",
            "publisher": "Test Authority",
            "url": "https://example.org/list.json",
            "date_retrieved": "2026-12-11",
            "licence": "Public Domain",
            "entry_reference": "TEST-001",
            "addresses": [btc_addr],
        }
        st, _ = _req(
            f"{base}/v1/admin/public-lists",
            method="POST",
            data=list_payload,
            headers={"Authorization": "Bearer analyst-tok"},
        )
        assert st == 403

        st, imp = _req(
            f"{base}/v1/admin/public-lists",
            method="POST",
            data=list_payload,
            headers={"Authorization": "Bearer admin-tok"},
        )
        assert st == 200
        assert imp["imported"]["address_count"] == 1

        st, lchk2 = _req(
            f"{base}/v1/live/check",
            method="POST",
            data={"blockchain": "BTC", "subject_type": "address", "subject_id": btc_addr},
            headers={"Authorization": "Bearer analyst-tok"},
        )
        assert st == 200
        assert len(lchk2["public_source_matches"]) == 1
        assert "does not establish who controls it" in lchk2["public_source_matches"][0]["display_text"]

        # 6. Circuit breaker test on provider failure
        _MockEsploraHandler.fail_mode = True
        for _ in range(2):
            st_fail, _ = _req(
                f"{base}/v1/live/check",
                method="POST",
                data={"blockchain": "BTC", "subject_type": "address", "subject_id": "1BitcoinEaterAddressDontSendf59kuE"},
                headers={"Authorization": "Bearer analyst-tok"},
            )
            assert st_fail == 502
        st_stat, lstat2 = _req(f"{base}/v1/live/status", headers={"Authorization": "Bearer viewer-tok"})
        assert st_stat == 200
        assert lstat2["provider"]["circuit_open"] is True
    finally:
        srv.shutdown()
        srv.server_close()
        mock_srv.shutdown()
        mock_srv.server_close()
