"""Strict allowlist input validation & JSON parsing for all ChainGuard-TRACE API routes (AUD-02)."""

from __future__ import annotations

import json
from typing import Any

MAX_OBJECT_KEYS = 250
PROTOTYPE_KEYS = frozenset({"__proto__", "constructor", "prototype"})

ROUTE_ALLOWLISTS: dict[str, frozenset[str]] = {
    "/v1/auth/register": frozenset({"username", "password", "age_18_confirmed", "consent_accepted"}),
    "/v1/auth/login": frozenset({"username", "password"}),
    "/v1/score": frozenset({"case_id", "subject_type", "subject_id", "blockchain"}),
    "/v1/public/score": frozenset({"case_id", "subject_type", "subject_id", "blockchain"}),
    "/v1/score/rows": frozenset({"rows"}),
    "/v1/public/score/rows": frozenset({"rows"}),
    "/v1/public/score/graph": frozenset({"nodes", "edges"}),
    "/v1/heuristics": frozenset({
        "nodes",
        "edges",
        "taint_policy",
        "source_node",
        "max_hops",
        "max_peel_ratio",
        "min_peel_hops",
        "fan_threshold",
        "num_input_addresses",
        "num_output_addresses",
        "equal_output_count",
        "tx_inputs",
    }),
    "/v1/public/heuristics": frozenset({
        "nodes",
        "edges",
        "taint_policy",
        "source_node",
        "max_hops",
        "max_peel_ratio",
        "min_peel_hops",
        "fan_threshold",
        "num_input_addresses",
        "num_output_addresses",
        "equal_output_count",
        "tx_inputs",
    }),
    "/v1/live/check": frozenset({"blockchain", "subject_type", "subject_id"}),
    "/v1/public/live/check": frozenset({"blockchain", "subject_type", "subject_id"}),
    "/v1/report": frozenset({"case_id"}),
    "/v1/account/sessions": frozenset({"title", "tool", "result"}),
    "/v1/account/sessions/delete": frozenset({"id"}),
    "/v1/account/api-keys": frozenset({"label"}),
    "/v1/account/api-keys/revoke": frozenset({"id"}),
    "/v1/account/delete": frozenset({"confirm"}),
    "/v1/admin/public-lists": frozenset({
        "list_id",
        "publisher",
        "url",
        "date_retrieved",
        "licence",
        "entry_reference",
        "addresses",
    }),
}

NESTED_EDGE_KEYS = frozenset({"source", "target", "amount", "timestamp", "tx_id"})
NESTED_NODE_KEYS = frozenset({"id", "features", "label"})
NESTED_TX_INPUT_KEYS = frozenset({"tx_hash", "address", "input_address"})
MAX_TX_INPUTS = 5000


def _safe_key(k: str) -> str:
    return "".join(ch for ch in str(k)[:32] if ch.isalnum() or ch in ("_", "-")) or "invalid"


def _strict_pairs_hook(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    if len(pairs) > MAX_OBJECT_KEYS:
        raise ValueError(f"Object exceeds maximum key count ({MAX_OBJECT_KEYS}).")
    out: dict[str, Any] = {}
    for k, v in pairs:
        if k in out:
            raise ValueError(f"Duplicate JSON key '{_safe_key(k)}' is not allowed.")
        if k in PROTOTYPE_KEYS:
            raise ValueError(f"Forbidden key '{_safe_key(k)}' is not allowed.")
        out[k] = v
    return out


def parse_json_strict(raw_bytes: bytes) -> dict[str, Any]:
    """Parse JSON bytes while rejecting duplicate keys, prototype keys, and oversized objects."""
    obj = json.loads(raw_bytes.decode("utf-8"), object_pairs_hook=_strict_pairs_hook)
    if not isinstance(obj, dict):
        raise TypeError("Top-level JSON payload must be an object.")
    return obj


def _check_nested_keys(obj: Any) -> str | None:
    if isinstance(obj, dict):
        if len(obj) > MAX_OBJECT_KEYS:
            return f"Nested object exceeds {MAX_OBJECT_KEYS} keys."
        for k, v in obj.items():
            if k in PROTOTYPE_KEYS:
                return f"Forbidden nested key: {_safe_key(k)}"
            err = _check_nested_keys(v)
            if err:
                return err
    elif isinstance(obj, list):
        for item in obj:
            err = _check_nested_keys(item)
            if err:
                return err
    return None


def validate_route_payload(path: str, payload: dict[str, Any]) -> str | None:
    """Validate top-level and nested keys for a registered POST route. Returns error message or None."""
    allowed = ROUTE_ALLOWLISTS.get(path)
    if allowed is None:
        return None
    unexpected = sorted(set(payload.keys()) - allowed)
    if unexpected:
        safe = [_safe_key(k) for k in unexpected[:5]]
        return f"Unexpected fields: {safe}"

    if path in ("/v1/heuristics", "/v1/public/heuristics"):
        edges = payload.get("edges")
        if isinstance(edges, list):
            for idx, e in enumerate(edges):
                if isinstance(e, dict):
                    bad_e = sorted(set(e.keys()) - NESTED_EDGE_KEYS)
                    if bad_e:
                        return f"Unexpected edge[{idx}] fields: {[_safe_key(k) for k in bad_e[:3]]}"
        tx_inputs = payload.get("tx_inputs")
        if isinstance(tx_inputs, list):
            if len(tx_inputs) > MAX_TX_INPUTS:
                return f"tx_inputs count {len(tx_inputs)} exceeds maximum {MAX_TX_INPUTS}."
            for idx, item in enumerate(tx_inputs):
                if isinstance(item, dict):
                    bad_t = sorted(set(item.keys()) - NESTED_TX_INPUT_KEYS)
                    if bad_t:
                        return f"Unexpected tx_inputs[{idx}] fields: {[_safe_key(k) for k in bad_t[:3]]}"

    if path == "/v1/public/score/graph":
        nodes = payload.get("nodes")
        if isinstance(nodes, list):
            for idx, n in enumerate(nodes):
                if isinstance(n, dict):
                    bad_n = sorted(set(n.keys()) - NESTED_NODE_KEYS)
                    if bad_n:
                        return f"Unexpected node[{idx}] fields: {[_safe_key(k) for k in bad_n[:3]]}"
        edges = payload.get("edges")
        if isinstance(edges, list):
            for idx, e in enumerate(edges):
                if isinstance(e, dict):
                    bad_e = sorted(set(e.keys()) - NESTED_EDGE_KEYS)
                    if bad_e:
                        return f"Unexpected edge[{idx}] fields: {[_safe_key(k) for k in bad_e[:3]]}"

    return _check_nested_keys(payload)
