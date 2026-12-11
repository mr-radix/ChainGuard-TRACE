"""Tests for real forensic heuristics runner and /v1/heuristics endpoint."""

import json
import threading
import urllib.request

from api.server import TraceServiceState, create_server
from src.chainguard_trace.forensics.runner import (
    get_heuristics_catalog,
    run_heuristics_on_graph,
)


def test_heuristics_catalog_loads_manifest_cards():
    cat = get_heuristics_catalog()
    names = {item["name"] for item in cat}
    assert {"common_input_clustering", "coinjoin_heuristic", "taint_trace", "monotonic_peel_chain", "fanout_ge_10", "behavior_drift"} <= names
    fan = next(item for item in cat if item["name"] == "fanout_ge_10")
    assert fan["evaluation_card"]["precision"] == 0.0
    assert fan["evaluation_card"]["recall"] == 0.0
    assert fan["evaluation_card"]["base_rate"] is not None


def test_heuristics_runner_all_detectors():
    payload = {
        "source_node": "A",
        "taint_policy": "haircut",
        "edges": [
            {"source": "A", "target": "B", "amount": 10.0, "timestamp": 1},
            {"source": "B", "target": "C", "amount": 9.5, "timestamp": 2},
            {"source": "C", "target": "D", "amount": 9.0, "timestamp": 3},
            {"source": "D", "target": "E", "amount": 8.5, "timestamp": 4},
        ],
        "tx_inputs": [
            {"tx_hash": "t1", "input_address": "A"},
            {"tx_hash": "t1", "input_address": "A2"},
        ],
    }
    res = run_heuristics_on_graph(payload)
    assert res["graph_summary"]["node_count"] == 5
    detectors = {d["detector_name"]: d for d in res["detectors"]}
    assert detectors["monotonic_peel_chain"]["pattern_status"] == "matched"
    assert detectors["taint_trace"]["pattern_status"] == "matched"
    assert detectors["common_input_clustering"]["pattern_status"] == "matched"
    assert detectors["fanout_ge_10"]["pattern_status"] == "not_matched"
    assert "does not indicate safety" in detectors["fanout_ge_10"]["note"]


def test_heuristics_api_endpoint():
    state = TraceServiceState(tokens={"analyst-tok": "analyst"}, allowlist_path=None)
    srv = create_server(host="127.0.0.1", port=0, state=state)
    port = srv.server_address[1]
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    try:
        req = urllib.request.Request(
            f"http://127.0.0.1:{port}/v1/heuristics",
            data=json.dumps({
                "source_node": "X",
                "taint_policy": "poison",
                "edges": [{"source": "X", "target": "Y", "amount": 1.0}],
            }).encode("utf-8"),
            headers={"Content-Type": "application/json", "Authorization": "Bearer analyst-tok"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=5) as resp:
            assert resp.status == 200
            body = json.loads(resp.read().decode("utf-8"))
            assert len(body["detectors"]) == 6
    finally:
        srv.shutdown()
        srv.server_close()
