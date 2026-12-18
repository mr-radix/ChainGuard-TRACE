"""Real forensic heuristic runner with manifest-backed Evaluation Cards and strict caps."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from src.chainguard_trace.forensics.clustering import (
    build_flow_graph,
    common_input_clustering,
    detect_fan_out_fan_in,
)
from src.chainguard_trace.forensics.detectors import (
    detect_coinjoin_pattern,
    detect_monotonic_peel_chain,
    trace_taint_with_policy,
)

MAX_HEURISTIC_NODES = 200
MAX_HEURISTIC_EDGES = 500

NO_MATCH_NOTE = "No pattern matched; does not indicate safety."
COINJOIN_CAUTION = (
    "Common-input group means addresses spent together in a transaction; "
    "this is a heuristic and can be wrong (CoinJoin, PayJoin, custodial wallets)."
)


def _load_e11_benchmark_cards() -> dict[str, dict[str, Any]]:
    """Load measured E11 heuristic benchmark metrics from clean-HEAD manifest."""
    p5_path = Path("experiments/phase5_explain_actors/manifest.json")
    if not p5_path.is_file():
        return {}
    data = json.loads(p5_path.read_text(encoding="utf-8"))
    e11 = data.get("e11_heuristics", {})
    cards: dict[str, dict[str, Any]] = {}
    for name in ("fanout_ge_10", "out_degree_ge_5"):
        m = e11.get(name)
        if isinstance(m, dict):
            cards[name] = {
                "detector": name,
                "validation_status": "validated_low_precision",
                "precision": round(float(m.get("precision", 0.0)), 4),
                "recall": round(float(m.get("recall", 0.0)), 4),
                "f1": round(float(m.get("f1", 0.0)), 4),
                "average_precision": round(float(m.get("average_precision", 0.0)), 4),
                "base_rate": round(float(m.get("base_rate", 0.0)), 4),
                "sample_count": int(m.get("sample_count", 0)),
                "evaluation_setting": "Elliptic++ test steps 40..49 (n=11,184, 636 illicit)",
                "what_it_does_not_mean": "Does not identify illicit actors or prove safety when unmatched.",
            }
    return cards


def _unvalidated_card(detector: str) -> dict[str, Any]:
    return {
        "detector": detector,
        "validation_status": "unvalidated",
        "precision": None,
        "recall": None,
        "f1": None,
        "average_precision": None,
        "base_rate": None,
        "sample_count": None,
        "evaluation_setting": "Not evaluated on labeled benchmark (unvalidated heuristic)",
        "what_it_does_not_mean": "Descriptive structural pattern only; not validated against labels and does not indicate safety or risk.",
    }


def get_heuristics_catalog() -> list[dict[str, Any]]:
    """Return all supported heuristic detectors with manifest-backed Evaluation Cards."""
    e11 = _load_e11_benchmark_cards()
    return [
        {
            "name": "common_input_clustering",
            "label": "Common-Input Grouping (UTXO Heuristic)",
            "validation_status": "unvalidated",
            "evaluation_card": _unvalidated_card("common_input_clustering"),
            "caution": COINJOIN_CAUTION,
        },
        {
            "name": "coinjoin_heuristic",
            "label": "Equal-Output CoinJoin Pattern",
            "validation_status": "unvalidated",
            "evaluation_card": _unvalidated_card("coinjoin_heuristic"),
            "caution": "Heuristic structural check; equal outputs can occur in batch payouts.",
        },
        {
            "name": "taint_trace",
            "label": "Bounded Fund-Flow Taint Trace (Haircut / Poison / FIFO)",
            "validation_status": "unvalidated",
            "evaluation_card": _unvalidated_card("taint_trace"),
            "caution": "Taint policies are accounting conventions, not proof of ownership or control.",
        },
        {
            "name": "monotonic_peel_chain",
            "label": "Monotonic Peel Chain",
            "validation_status": "unvalidated",
            "evaluation_card": _unvalidated_card("monotonic_peel_chain"),
            "caution": "Sequential change-output pattern; common in normal wallets too.",
        },
        {
            "name": "fanout_ge_10",
            "label": "Fan-Out / Fan-In Concentration (E11 Benchmark)",
            "validation_status": "validated_low_precision" if "fanout_ge_10" in e11 else "unvalidated",
            "evaluation_card": e11.get("fanout_ge_10") or _unvalidated_card("fanout_ge_10"),
            "caution": "Measured 0.0000 precision and 0.0000 recall on Elliptic++ test steps 40..49.",
        },
        {
            "name": "behavior_drift",
            "label": "Temporal Behavior Drift (Early vs Late Window)",
            "validation_status": "unvalidated",
            "evaluation_card": _unvalidated_card("behavior_drift"),
            "caution": "Requires timestamped edges; descriptive shift only.",
        },
    ]


def run_heuristics_on_graph(payload: dict[str, Any]) -> dict[str, Any]:
    """Run all heuristic detectors on a supplied small transaction graph."""
    raw_edges = payload.get("edges")
    if not isinstance(raw_edges, list) or len(raw_edges) == 0:
        raise ValueError("Payload must include a non-empty 'edges' list.")
    if len(raw_edges) > MAX_HEURISTIC_EDGES:
        raise ValueError(f"Edge count {len(raw_edges)} exceeds cap of {MAX_HEURISTIC_EDGES}.")

    parsed_edges: list[tuple[str, str, float]] = []
    rows_for_df: list[dict[str, Any]] = []
    nodes: set[str] = set()
    timestamps: list[float] = []

    for idx, item in enumerate(raw_edges):
        if not isinstance(item, dict):
            raise TypeError(f"Edge at index {idx} must be an object.")
        src = str(item.get("source", "")).strip()
        dst = str(item.get("target", "")).strip()
        if not src or not dst:
            raise ValueError(f"Edge at index {idx} missing non-empty source/target.")
        try:
            amt = float(item.get("amount", 0.0))
        except (TypeError, ValueError) as exc:
            raise ValueError(f"Edge at index {idx} has invalid amount.") from exc
        if amt < 0 or not np.isfinite(amt):
            raise ValueError(f"Edge at index {idx} amount must be finite and non-negative.")
        ts_val = item.get("timestamp")
        if ts_val is not None:
            try:
                timestamps.append(float(ts_val))
            except (TypeError, ValueError) as exc:
                raise ValueError(f"Edge at index {idx} has invalid timestamp.") from exc
        nodes.add(src)
        nodes.add(dst)
        parsed_edges.append((src, dst, amt))
        rows_for_df.append({"from_address": src, "to_address": dst, "amount": amt, "tx_hash": str(item.get("tx_id") or f"e-{idx}")})

    if len(nodes) > MAX_HEURISTIC_NODES:
        raise ValueError(f"Node count {len(nodes)} exceeds cap of {MAX_HEURISTIC_NODES}.")

    taint_policy = str(payload.get("taint_policy", "haircut")).lower()
    if taint_policy not in ("haircut", "poison", "fifo"):
        raise ValueError("taint_policy must be one of 'haircut', 'poison', or 'fifo'.")

    source_node = str(payload.get("source_node") or parsed_edges[0][0]).strip()
    max_hops = min(max(int(payload.get("max_hops", 3)), 1), 5)
    max_peel_ratio = float(payload.get("max_peel_ratio", 0.15))
    min_peel_hops = min(max(int(payload.get("min_peel_hops", 3)), 2), 10)
    fan_threshold = min(max(int(payload.get("fan_threshold", 10)), 2), 100)

    e11 = _load_e11_benchmark_cards()
    results: list[dict[str, Any]] = []

    # 1. CoinJoin check (from tx_inputs/outputs or edge equality)
    out_amounts = [amt for u, _, amt in parsed_edges if u == source_node]
    equal_outs = max((out_amounts.count(a) for a in set(out_amounts)), default=0) if out_amounts else 0
    in_deg_src = sum(1 for _, v, _ in parsed_edges if v == source_node)
    cj_hit = detect_coinjoin_pattern(
        num_input_addresses=max(in_deg_src, int(payload.get("num_input_addresses", 1))),
        num_output_addresses=max(len(out_amounts), int(payload.get("num_output_addresses", len(out_amounts)))),
        equal_output_count=max(equal_outs if equal_outs >= 2 else 0, int(payload.get("equal_output_count", 0))),
    )
    cj_matched = cj_hit.matched_structure != "no_coinjoin_pattern"
    results.append({
        "detector_name": cj_hit.detector_name,
        "pattern_status": "matched" if cj_matched else "not_matched",
        "note": "Equal-output structure observed; common-input grouping confidence downgraded." if cj_matched else NO_MATCH_NOTE,
        "parameters": cj_hit.parameters,
        "matched_structure": cj_hit.matched_structure,
        "confidence_qualifier": cj_hit.confidence_qualifier,
        "truncated": False,
        "coinjoin_caution": COINJOIN_CAUTION,
        "validation_status": cj_hit.validation_status,
        "evaluation_card": _unvalidated_card("coinjoin_heuristic"),
    })

    # 2. Common-input grouping (if tx_inputs provided)
    tx_inputs = payload.get("tx_inputs")
    if isinstance(tx_inputs, list) and tx_inputs:
        if len(tx_inputs) > MAX_HEURISTIC_EDGES:
            raise ValueError(f"tx_inputs count {len(tx_inputs)} exceeds cap {MAX_HEURISTIC_EDGES}.")
        df_inputs = pd.DataFrame(tx_inputs)
        if "address" not in df_inputs.columns and "input_address" in df_inputs.columns:
            df_inputs["address"] = df_inputs["input_address"]
        if {"tx_hash", "address"}.issubset(df_inputs.columns):
            clusters = common_input_clustering(df_inputs)
            n_groups = len(set(clusters.values()))
            results.append({
                "detector_name": "common_input_clustering",
                "pattern_status": "matched" if n_groups < len(clusters) else "not_matched",
                "note": (
                    f"Grouped {len(clusters)} addresses into {n_groups} common-input group(s)."
                    if n_groups < len(clusters)
                    else NO_MATCH_NOTE
                ),
                "parameters": {"method": "union_find_co_spend"},
                "matched_structure": f"addresses={len(clusters)}, common_input_groups={n_groups}",
                "confidence_qualifier": "heuristic_low" if cj_matched else "heuristic_medium",
                "truncated": False,
                "coinjoin_caution": COINJOIN_CAUTION,
                "validation_status": "unvalidated",
                "evaluation_card": _unvalidated_card("common_input_clustering"),
            })
        else:
            results.append({
                "detector_name": "common_input_clustering",
                "pattern_status": "not_evaluable",
                "note": "tx_inputs missing required columns ('tx_hash', 'input_address').",
                "parameters": {"method": "union_find_co_spend"},
                "matched_structure": "not_evaluable",
                "confidence_qualifier": "none",
                "truncated": False,
                "coinjoin_caution": COINJOIN_CAUTION,
                "validation_status": "unvalidated",
                "evaluation_card": _unvalidated_card("common_input_clustering"),
            })
    else:
        results.append({
            "detector_name": "common_input_clustering",
            "pattern_status": "not_evaluable",
            "note": "No co-spend tx_inputs supplied in graph payload.",
            "parameters": {"method": "union_find_co_spend"},
            "matched_structure": "not_evaluable",
            "confidence_qualifier": "none",
            "truncated": False,
            "coinjoin_caution": COINJOIN_CAUTION,
            "validation_status": "unvalidated",
            "evaluation_card": _unvalidated_card("common_input_clustering"),
        })

    # 3. Taint trace
    taint_res = trace_taint_with_policy(parsed_edges, source_node=source_node, policy=taint_policy, max_hops=max_hops)
    n_tainted = max(len(taint_res["tainted_nodes"]) - 1, 0)
    results.append({
        "detector_name": "taint_trace",
        "pattern_status": "matched" if n_tainted > 0 else "not_matched",
        "note": (
            f"Traced {n_tainted} downstream node(s) from {source_node} under '{taint_policy}' policy."
            if n_tainted > 0
            else NO_MATCH_NOTE
        ),
        "parameters": {"policy": taint_policy, "source_node": source_node, "max_hops": max_hops, "max_degree_cap": 50},
        "matched_structure": f"tainted_downstream_nodes={n_tainted}",
        "confidence_qualifier": "heuristic_low",
        "truncated": bool(taint_res["truncated"]),
        "tainted_nodes": taint_res["tainted_nodes"],
        "coinjoin_caution": COINJOIN_CAUTION,
        "validation_status": "unvalidated",
        "evaluation_card": _unvalidated_card("taint_trace"),
    })

    # 4. Monotonic peel chain along greedy max-amount path from source_node
    hop_amounts: list[float] = []
    cur = source_node
    visited = {cur}
    adj_map: dict[str, list[tuple[str, float]]] = {}
    for u, v, amt in parsed_edges:
        adj_map.setdefault(u, []).append((v, amt))
    while cur in adj_map and len(hop_amounts) < 20:
        nxt_list = [(v, a) for v, a in adj_map[cur] if v not in visited]
        if not nxt_list:
            break
        nxt_node, nxt_amt = max(nxt_list, key=lambda x: x[1])
        hop_amounts.append(nxt_amt)
        visited.add(nxt_node)
        cur = nxt_node
    peel_hit = detect_monotonic_peel_chain(hop_amounts, max_peel_ratio=max_peel_ratio, min_hops=min_peel_hops)
    peel_matched = peel_hit.matched_structure != "none"
    results.append({
        "detector_name": peel_hit.detector_name,
        "pattern_status": "matched" if peel_matched else "not_matched",
        "note": f"Observed {peel_hit.matched_structure}." if peel_matched else NO_MATCH_NOTE,
        "parameters": peel_hit.parameters,
        "matched_structure": peel_hit.matched_structure,
        "confidence_qualifier": peel_hit.confidence_qualifier,
        "truncated": False,
        "coinjoin_caution": COINJOIN_CAUTION,
        "validation_status": peel_hit.validation_status,
        "evaluation_card": _unvalidated_card("monotonic_peel_chain"),
    })

    # 5. Fan-out / Fan-in
    flow_g = build_flow_graph(pd.DataFrame(rows_for_df))
    fan_res = detect_fan_out_fan_in(flow_g, min_fan_degree=fan_threshold, include_subgraphs=False)
    fo_list = fan_res.get("fan_out", [])
    fi_list = fan_res.get("fan_in", [])
    fan_matched = bool(fo_list or fi_list)
    fo_addrs = [n["address"] for n in fo_list[:5]]
    fi_addrs = [n["address"] for n in fi_list[:5]]
    results.append({
        "detector_name": "fanout_ge_10",
        "pattern_status": "matched" if fan_matched else "not_matched",
        "note": (
            f"fan_out={len(fo_list)}, fan_in={len(fi_list)}."
            if fan_matched
            else NO_MATCH_NOTE
        ),
        "parameters": {"min_fan_degree": fan_threshold},
        "matched_structure": f"fan_out_nodes={fo_addrs}, fan_in_nodes={fi_addrs}",
        "confidence_qualifier": "validated_low_precision",
        "truncated": False,
        "coinjoin_caution": COINJOIN_CAUTION,
        "validation_status": "validated_low_precision" if "fanout_ge_10" in e11 else "unvalidated",
        "evaluation_card": e11.get("fanout_ge_10") or _unvalidated_card("fanout_ge_10"),
    })

    # 6. Behavior drift (early vs late timestamps)
    if len(timestamps) == len(parsed_edges) and len(timestamps) >= 4:
        mid = len(timestamps) // 2
        order = np.argsort(timestamps)
        amts_sorted = np.array([parsed_edges[i][2] for i in order], dtype=float)
        early_mean = float(np.mean(amts_sorted[:mid]))
        late_mean = float(np.mean(amts_sorted[mid:]))
        ratio = abs(late_mean - early_mean) / max(early_mean, 1e-9)
        drift_matched = ratio > 1.0
        results.append({
            "detector_name": "behavior_drift",
            "pattern_status": "matched" if drift_matched else "not_matched",
            "note": (
                f"Mean edge amount shifted from {early_mean:.4f} to {late_mean:.4f} (rel diff {ratio:.2f})."
                if drift_matched
                else NO_MATCH_NOTE
            ),
            "parameters": {"relative_shift_threshold": 1.0},
            "matched_structure": f"early_mean={early_mean:.4f}, late_mean={late_mean:.4f}",
            "confidence_qualifier": "heuristic_low" if drift_matched else "none",
            "truncated": False,
            "coinjoin_caution": COINJOIN_CAUTION,
            "validation_status": "unvalidated",
            "evaluation_card": _unvalidated_card("behavior_drift"),
        })
    else:
        results.append({
            "detector_name": "behavior_drift",
            "pattern_status": "not_evaluable",
            "note": "Requires >= 4 timestamped edges to compare early vs late windows.",
            "parameters": {"relative_shift_threshold": 1.0},
            "matched_structure": "not_evaluable",
            "confidence_qualifier": "none",
            "truncated": False,
            "coinjoin_caution": COINJOIN_CAUTION,
            "validation_status": "unvalidated",
            "evaluation_card": _unvalidated_card("behavior_drift"),
        })

    return {
        "graph_summary": {
            "node_count": len(nodes),
            "edge_count": len(parsed_edges),
            "caps": {"max_nodes": MAX_HEURISTIC_NODES, "max_edges": MAX_HEURISTIC_EDGES},
        },
        "detectors": results,
    }
