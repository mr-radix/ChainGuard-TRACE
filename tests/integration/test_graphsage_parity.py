"""Parity & OOD abstention tests for served inductive GraphSAGE (/v1/public/score/graph)."""

import json
import threading
import urllib.request

import numpy as np
import torch

from pathlib import Path

import pytest

from api.server import TraceServiceState, create_server
from src.chainguard_trace.models.graph.gnn import (
    ConfigurableGNN,
    prepare_edge_direction,
)


@pytest.mark.skipif(
    not Path("artifacts/release/allowlist.json").is_file(),
    reason="Release artifact absent in clean clone (gitignored); covered by test_clean_clone_synthetic_api.py",
)
def test_graphsage_endpoint_parity_and_ood_abstention():
    state = TraceServiceState(tokens={}, allowlist_path="artifacts/release/allowlist.json", db_path=":memory:")
    assert state.runtime is not None
    assert state.runtime.graphsage is not None

    srv = create_server(host="127.0.0.1", port=0, state=state)
    port = srv.server_address[1]
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{port}"

    try:
        # 1. Fetch synthetic template & score via API
        with urllib.request.urlopen(f"{base}/v1/public/graph/template", timeout=5) as r:
            tpl = json.loads(r.read().decode("utf-8"))
        assert tpl["graphsage_loaded"] is True

        req = urllib.request.Request(
            f"{base}/v1/public/score/graph",
            data=json.dumps({"nodes": tpl["nodes"], "edges": tpl["edges"]}).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=5) as r:
            api_out = json.loads(r.read().decode("utf-8"))

        assert api_out["role"] == "lower_performing_comparison"
        assert len(api_out["nodes"]) == 4

        # 2. Direct PyTorch parity check (within 1e-4)
        meta = state.runtime.gs_meta
        assert meta is not None
        cols = meta["feature_cols"]
        X = np.array([[n["features"][c] for c in cols] for n in tpl["nodes"]], dtype=np.float32)
        X_scaled = ((X - state.runtime.gs_mean) / state.runtime.gs_std).astype(np.float32)
        id_map = {n["id"]: i for i, n in enumerate(tpl["nodes"])}
        ei = torch.tensor([[id_map[e["source"]] for e in tpl["edges"]], [id_map[e["target"]] for e in tpl["edges"]]], dtype=torch.long)
        bi_ei = prepare_edge_direction(ei, "both")

        model = ConfigurableGNN(in_features=len(cols), hidden_dim=int(meta["hidden_dim"]), num_layers=int(meta["num_layers"]), arch="graphsage")
        model.load_state_dict(torch.load("artifacts/release/graphsage_inductive.pt", map_location="cpu", weights_only=True))
        model.eval()
        with torch.no_grad():
            direct_raw = torch.sigmoid(model(torch.from_numpy(X_scaled), bi_ei)).numpy()

        for i, node_res in enumerate(api_out["nodes"]):
            assert abs(node_res["raw_score"] - float(direct_raw[i])) < 1e-4

        # 3. OOD graph triggers graph_ood_abstain
        ood_nodes = [{"id": f"ood-{i}", "features": {c: 9999.0 for c in cols}} for i in range(3)]
        req_ood = urllib.request.Request(
            f"{base}/v1/public/score/graph",
            data=json.dumps({"nodes": ood_nodes, "edges": [{"source": "ood-0", "target": "ood-1"}]}).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req_ood, timeout=5) as r:
            ood_out = json.loads(r.read().decode("utf-8"))
        assert ood_out["graph_checks"]["graph_ood_triggered"] is True
        assert all(n["decision_status"] == "insufficient_evidence" for n in ood_out["nodes"])
        assert all(n["abstention_reason"] == "graph_ood_abstain" for n in ood_out["nodes"])
    finally:
        srv.shutdown()
        srv.server_close()
