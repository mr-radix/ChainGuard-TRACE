"""Public anonymous (rate-limited, ephemeral) and optional account route handlers."""

from __future__ import annotations

import hashlib
import json
import time
from pathlib import Path
from typing import Any

from src.chainguard_trace.forensics.runner import (
    get_heuristics_catalog,
    run_heuristics_on_graph,
)
from src.chainguard_trace.live.provider import is_valid_btc_txid
from src.chainguard_trace.schema.address import validate_crypto_address
from src.chainguard_trace.schema.evidence import STANDING_NON_CLAIMS


def handle_public_get(handler: Any, req_id: str) -> bool:
    """Handle rate-limited anonymous GET /v1/public/* routes. Returns True if handled."""
    path: str = handler.path
    if not path.startswith("/v1/public/"):
        return False
    subpath = "/v1/" + path.removeprefix("/v1/public/")

    if subpath == "/v1/heuristics":
        handler._send_json({"heuristics": get_heuristics_catalog()}, status=200, req_id=req_id)
        return True

    if subpath == "/v1/lab/comparison":
        claims_path = Path("web/src/generated/claimsData.json")
        data = json.loads(claims_path.read_text(encoding="utf-8")) if claims_path.is_file() else {}
        handler._send_json(data, status=200, req_id=req_id)
        return True

    if subpath == "/v1/score/rows/template":
        cols = (
            handler.state.runtime.feature_cols
            if handler.state.runtime is not None
            else [f"Local_feature_{i}" for i in range(1, 94)] + [f"Aggregate_feature_{i}" for i in range(1, 73)]
        )
        handler._send_json({"feature_cols": cols, "csv_header": ",".join(cols)}, status=200, req_id=req_id)
        return True

    if subpath == "/v1/graph/template":
        cols = (
            handler.state.runtime.feature_cols
            if handler.state.runtime is not None
            else [f"feature_{i}" for i in range(1, 166)]
        )
        nodes = [
            {"id": f"syn-node-{i}", "features": {c: round(0.1 * ((i + idx) % 5 - 2), 4) for idx, c in enumerate(cols)}}
            for i in range(1, 5)
        ]
        edges = [
            {"source": "syn-node-1", "target": "syn-node-2"},
            {"source": "syn-node-2", "target": "syn-node-3"},
            {"source": "syn-node-3", "target": "syn-node-4"},
            {"source": "syn-node-2", "target": "syn-node-4"},
        ]
        handler._send_json(
            {
                "synthetic": True,
                "label": "SYNTHETIC 4-node example graph (not real Elliptic data)",
                "nodes": nodes,
                "edges": edges,
                "graphsage_loaded": bool(handler.state.runtime and handler.state.runtime.graphsage is not None),
            },
            status=200,
            req_id=req_id,
        )
        return True

    if subpath.startswith("/v1/benchmark/browse"):
        if handler.state.runtime is None:
            handler._send_json({"items": [], "annotations_hidden": True}, status=200, req_id=req_id)
            return True
        step_val: int | None = None
        if "step=" in subpath:
            try:
                step_val = int(subpath.split("step=")[1].split("&")[0])
            except ValueError:
                step_val = None
        handler._send_json(
            {"items": handler.state.runtime.browse_transactions(step=step_val, limit=25), "annotations_hidden": True},
            status=200,
            req_id=req_id,
        )
        return True

    if subpath.startswith("/v1/benchmark/subgraph/"):
        tx_id = subpath.removeprefix("/v1/benchmark/subgraph/").strip()
        if handler.state.runtime is None:
            handler._send_json({"status": "error", "error_code": "no_runtime", "request_id": req_id}, status=503, req_id=req_id)
            return True
        try:
            sub = handler.state.runtime.get_subgraph(tx_id)
        except (ValueError, KeyError) as exc:
            handler._send_json({"status": "error", "error_code": "not_found", "message": str(exc), "request_id": req_id}, status=404, req_id=req_id)
            return True
        handler._send_json(sub, status=200, req_id=req_id)
        return True

    if subpath == "/v1/live/status":
        prov = handler.state.provider.health_summary() if handler.state.provider is not None else {"configured": False}
        handler._send_json(
            {
                "provider": prov,
                "live_model": {
                    "enabled": False,
                    "status": "model_disabled",
                    "message": "Experimental live model: not enabled: no validated model for current chain data",
                },
            },
            status=200,
            req_id=req_id,
        )
        return True

    if subpath == "/v1/public-lists":
        handler._send_json({"lists": handler.state.public_lists.list_metadata()}, status=200, req_id=req_id)
        return True

    return False


def handle_public_post(handler: Any, payload: dict[str, Any], req_id: str, allowed_score_keys: frozenset[str]) -> bool:
    """Handle rate-limited anonymous POST /v1/public/* and /v1/auth/* routes. Returns True if handled."""
    path: str = handler.path

    if path == "/v1/auth/register":
        try:
            user = handler.state.store.create_user(
                username=str(payload.get("username", "")),
                password=str(payload.get("password", "")),
                role="analyst",
                age_18_confirmed=bool(payload.get("age_18_confirmed", False)),
                consent_accepted=bool(payload.get("consent_accepted", False)),
            )
        except ValueError as exc:
            handler._send_json({"status": "error", "error_code": "registration_failed", "message": str(exc), "request_id": req_id}, status=422, req_id=req_id)
            return True
        handler._send_json({"user": user}, status=201, req_id=req_id)
        return True

    if path == "/v1/auth/login":
        sess = handler.state.store.authenticate_user(
            username=str(payload.get("username", "")),
            password=str(payload.get("password", "")),
        )
        if not sess:
            handler._send_json({"status": "error", "error_code": "invalid_credentials", "request_id": req_id}, status=401, req_id=req_id)
            return True
        handler._send_json(sess, status=200, req_id=req_id)
        return True

    if not path.startswith("/v1/public/"):
        return False
    subpath = "/v1/" + path.removeprefix("/v1/public/")

    if subpath == "/v1/score":
        unexpected = sorted(set(payload.keys()) - allowed_score_keys)
        if unexpected:
            handler._send_json(
                {"status": "error", "error_code": "unprovenanced_or_unexpected_field", "message": f"Unexpected fields: {unexpected}", "request_id": req_id},
                status=422,
                req_id=req_id,
            )
            return True
        chain = str(payload.get("blockchain", "BTC")).upper()
        if chain != "BTC":
            handler._send_json({"status": "error", "error_code": "unsupported_chain", "message": "Only BTC is validated.", "request_id": req_id}, status=422, req_id=req_id)
            return True
        if handler.state.runtime is None:
            handler._send_json({"status": "error", "error_code": "no_runtime", "request_id": req_id}, status=503, req_id=req_id)
            return True
        subject_type = str(payload.get("subject_type", "transaction"))
        subject_id = str(payload.get("subject_id", "")).strip()
        case_id = str(payload.get("case_id") or f"ephemeral-{req_id[:8]}")
        # Ephemeral: not persisted in handler.state.cases
        ev = handler.state.runtime.score_subject(case_id=case_id, subject_type=subject_type, subject_id=subject_id or "unspecified")
        handler._send_json({"evidence": ev.to_dict(), "ephemeral": True}, status=200, req_id=req_id)
        return True

    if subpath == "/v1/score/rows":
        if handler.state.runtime is None:
            handler._send_json({"status": "error", "error_code": "no_runtime", "request_id": req_id}, status=503, req_id=req_id)
            return True
        rows = payload.get("rows")
        if not isinstance(rows, list):
            handler._send_json({"status": "error", "error_code": "invalid_payload", "message": "Expected 'rows' list.", "request_id": req_id}, status=422, req_id=req_id)
            return True
        try:
            scored = handler.state.runtime.score_feature_rows(rows)
        except (ValueError, TypeError) as exc:
            handler._send_json({"status": "error", "error_code": "invalid_rows", "message": str(exc), "request_id": req_id}, status=422, req_id=req_id)
            return True
        handler._send_json({"results": scored, "ephemeral": True}, status=200, req_id=req_id)
        return True

    if subpath == "/v1/score/graph":
        if handler.state.runtime is None or handler.state.runtime.graphsage is None:
            handler._send_json({"status": "error", "error_code": "graphsage_not_loaded", "request_id": req_id}, status=503, req_id=req_id)
            return True
        nodes = payload.get("nodes")
        edges = payload.get("edges", [])
        if not isinstance(nodes, list) or not isinstance(edges, list):
            handler._send_json({"status": "error", "error_code": "invalid_graph", "message": "Expected 'nodes' and 'edges' lists.", "request_id": req_id}, status=422, req_id=req_id)
            return True
        try:
            out = handler.state.runtime.score_graph_upload(nodes, edges)
        except (ValueError, TypeError, RuntimeError) as exc:
            handler._send_json({"status": "error", "error_code": "invalid_graph", "message": str(exc), "request_id": req_id}, status=422, req_id=req_id)
            return True
        handler._send_json({**out, "ephemeral": True}, status=200, req_id=req_id)
        return True

    if subpath == "/v1/heuristics":
        try:
            res = run_heuristics_on_graph(payload)
        except (ValueError, TypeError) as exc:
            handler._send_json({"status": "error", "error_code": "invalid_graph", "message": str(exc), "request_id": req_id}, status=422, req_id=req_id)
            return True
        handler._send_json(res, status=200, req_id=req_id)
        return True

    if subpath == "/v1/live/check":
        chain = str(payload.get("blockchain", "BTC")).upper()
        if chain != "BTC":
            handler._send_json({"status": "error", "error_code": "unsupported_chain", "message": "Only BTC is validated.", "request_id": req_id}, status=422, req_id=req_id)
            return True
        if handler.state.provider is None:
            handler._send_json({"status": "error", "error_code": "provider_not_configured", "message": "No Esplora provider configured.", "request_id": req_id}, status=503, req_id=req_id)
            return True
        subject_type = str(payload.get("subject_type", "address"))
        subject_id = str(payload.get("subject_id", "")).strip()
        if subject_type == "address" and not validate_crypto_address(subject_id, "BTC"):
            handler._send_json({"status": "error", "error_code": "invalid_btc_address", "request_id": req_id}, status=422, req_id=req_id)
            return True
        if subject_type == "transaction" and not is_valid_btc_txid(subject_id):
            handler._send_json({"status": "error", "error_code": "invalid_btc_txid", "request_id": req_id}, status=422, req_id=req_id)
            return True
        try:
            facts = (
                handler.state.provider.fetch_transaction(subject_id)
                if subject_type == "transaction"
                else handler.state.provider.fetch_address(subject_id)
            )
        except LookupError as exc:
            handler._send_json(
                {
                    "status": "error",
                    "error_code": "not_found_on_chain",
                    "message": f"{exc} Ensure the identifier is a Bitcoin mainnet address or 64-hex txid (not testnet or an Elliptic integer ID).",
                    "request_id": req_id,
                },
                status=404,
                req_id=req_id,
            )
            return True
        except (RuntimeError, ValueError, TypeError, PermissionError) as exc:
            handler._send_json({"status": "error", "error_code": "provider_error", "message": str(exc), "request_id": req_id}, status=502, req_id=req_id)
            return True
        heuristics_out = (
            run_heuristics_on_graph({"source_node": subject_id[:12] if subject_type == "transaction" else subject_id, "edges": facts["edges"]})
            if facts.get("edges")
            else {"detectors": []}
        )
        input_sha256 = hashlib.sha256(f"{chain}:{subject_type}:{subject_id}".encode()).hexdigest()
        facts_sha256 = hashlib.sha256(json.dumps(facts, sort_keys=True).encode("utf-8")).hexdigest()
        handler._send_json(
            {
                "report_schema": "live_check_v1",
                "generated_at": int(time.time()),
                "subject_type": subject_type,
                "subject_id": subject_id,
                "input_sha256": input_sha256,
                "facts_sha256": facts_sha256,
                "decision_status": "pattern_only",
                "live_model": {
                    "enabled": False,
                    "status": "model_disabled",
                    "message": "Experimental live model: not enabled: no validated model for current chain data",
                },
                "on_chain_facts": facts,
                "pattern_statuses": heuristics_out.get("detectors", []),
                "public_source_matches": handler.state.public_lists.exact_match(subject_id),
                "non_claims": STANDING_NON_CLAIMS,
                "ephemeral": True,
                "shareable": False,
            },
            status=200,
            req_id=req_id,
        )
        return True

    return False
