"""Upgraded forensic heuristics with CoinJoin downgrade, taint policies, and validation status."""

from typing import Any

from src.chainguard_trace.schema.evidence import HeuristicHit


def detect_coinjoin_pattern(
    num_input_addresses: int,
    num_output_addresses: int,
    equal_output_count: int = 0,
) -> HeuristicHit:
    """
    Heuristic CoinJoin/mixer detector. When triggered, common-input-ownership
    clustering confidence MUST be downgraded.
    """
    is_coinjoin = num_input_addresses >= 3 and num_output_addresses >= 3 and equal_output_count >= 2
    return HeuristicHit(
        detector_name="coinjoin_heuristic",
        parameters={"min_inputs": 3, "min_outputs": 3, "min_equal_outputs": 2},
        matched_structure=f"inputs={num_input_addresses}, outputs={num_output_addresses}, equal_outputs={equal_output_count}"
        if is_coinjoin
        else "no_coinjoin_pattern",
        confidence_qualifier="heuristic_low" if is_coinjoin else "none",
        validation_status="unvalidated",
    )


def trace_taint_with_policy(
    edges: list[tuple[str, str, float]],
    source_node: str,
    policy: str = "haircut",
    max_hops: int = 3,
    max_degree_cap: int = 50,
) -> dict[str, Any]:
    """
    Bounded fund-flow taint trace with explicit policy ('poison', 'haircut', 'fifo')
    and degree-cap truncation flags. Outputs are hypotheses, not proof of control.
    """
    if policy not in ("poison", "haircut", "fifo"):
        raise ValueError(f"Unsupported taint policy '{policy}'")

    adj: dict[str, list[tuple[str, float]]] = {}
    for u, v, amt in edges:
        adj.setdefault(u, []).append((v, float(amt)))

    tainted: dict[str, float] = {source_node: 1.0}
    frontier = [source_node]
    truncated = False

    for _ in range(max_hops):
        next_frontier: list[str] = []
        for u in frontier:
            outs = adj.get(u, [])
            if len(outs) > max_degree_cap:
                outs = outs[:max_degree_cap]
                truncated = True
            total_out = sum(a for _, a in outs)
            for idx, (v, amt) in enumerate(outs):
                if policy == "poison":
                    share = tainted[u]
                elif policy == "haircut":
                    share = tainted[u] * (amt / total_out) if total_out > 0 else 0.0
                else:  # fifo
                    share = tainted[u] if idx == 0 else 0.0
                if share > 0 and v not in tainted:
                    tainted[v] = round(share, 6)
                    next_frontier.append(v)
        frontier = next_frontier
        if not frontier:
            break

    return {
        "policy": policy,
        "source": source_node,
        "tainted_nodes": tainted,
        "truncated": truncated,
        "validation_status": "unvalidated",
    }


def detect_monotonic_peel_chain(
    hop_amounts: list[float],
    max_peel_ratio: float = 0.15,
    min_hops: int = 3,
) -> HeuristicHit:
    """
    Detect peel chains requiring monotonic decay (a_{i+1} < a_i) and bounded peel ratio.
    """
    if len(hop_amounts) < min_hops + 1:
        matched = False
    else:
        matched = all(
            0 < hop_amounts[i + 1] < hop_amounts[i]
            and ((hop_amounts[i] - hop_amounts[i + 1]) / hop_amounts[i]) <= max_peel_ratio
            for i in range(len(hop_amounts) - 1)
        )

    return HeuristicHit(
        detector_name="monotonic_peel_chain",
        parameters={"max_peel_ratio": max_peel_ratio, "min_hops": min_hops},
        matched_structure=f"{len(hop_amounts)-1}-hop monotonic peel" if matched else "none",
        confidence_qualifier="heuristic_medium" if matched else "none",
        validation_status="unvalidated",
    )
