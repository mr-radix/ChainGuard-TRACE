import networkx as nx
import pandas as pd
import numpy as np
from typing import Dict, List, Any, Set, Tuple, Optional


class UnionFind:
    """Disjoint Set Union (DSU) data structure for UTXO address clustering."""

    def __init__(self):
        self.parent = {}

    def find(self, item: str) -> str:
        if item not in self.parent:
            self.parent[item] = item
            return item
        if self.parent[item] != item:
            self.parent[item] = self.find(self.parent[item])
        return self.parent[item]

    def union(self, item1: str, item2: str):
        root1 = self.find(item1)
        root2 = self.find(item2)
        if root1 != root2:
            self.parent[root2] = root1

    def get_clusters(self) -> Dict[str, str]:
        return {item: self.find(item) for item in self.parent}


def common_input_clustering(tx_inputs_df: pd.DataFrame) -> Dict[str, str]:
    """
    UTXO Common-Input Ownership Heuristic.
    Addresses co-signing inputs of the same transaction belong to the same entity.
    tx_inputs_df columns: [tx_hash, address]
    Returns mapping: address -> cluster_id
    """
    uf = UnionFind()

    grouped = tx_inputs_df.groupby('tx_hash')['address'].apply(list)
    for addresses in grouped:
        if len(addresses) > 1:
            first_addr = addresses[0]
            for addr in addresses[1:]:
                uf.union(first_addr, addr)

    return uf.get_clusters()


def graph_to_dict(G: nx.MultiDiGraph) -> Dict[str, Any]:
    """
    Serializes a NetworkX MultiDiGraph into a JSON-friendly dictionary representation
    containing explicit nodes, edges, and graph metadata.
    """
    nodes = []
    for node, data in G.nodes(data=True):
        node_entry = {"id": str(node)}
        node_entry.update(data)
        nodes.append(node_entry)

    edges = []
    for u, v, k, data in G.edges(keys=True, data=True):
        edge_entry = {
            "source": str(u),
            "target": str(v),
            "key": k
        }
        edge_entry.update(data)
        edges.append(edge_entry)

    return {
        "nodes": nodes,
        "edges": edges,
        "summary": {
            "node_count": G.number_of_nodes(),
            "edge_count": G.number_of_edges(),
            "is_directed": G.is_directed(),
            "is_multigraph": G.is_multigraph()
        }
    }


def extract_trace_subgraph(
    graph: nx.MultiDiGraph,
    traces: List[Dict[str, Any]]
) -> nx.MultiDiGraph:
    """
    Extracts the exact induced MultiDiGraph for a given list of fund-flow trace step items.
    """
    subgraph = nx.MultiDiGraph()
    for item in traces:
        u = str(item["from_address"])
        v = str(item["to_address"])
        subgraph.add_node(u, type=graph.nodes.get(u, {}).get("type", "address"))
        subgraph.add_node(v, type=graph.nodes.get(v, {}).get("type", "address"))
        subgraph.add_edge(
            u,
            v,
            amount=item.get("amount", 0.0),
            cumulative_amount=item.get("cumulative_amount", 0.0),
            flow_ratio=item.get("flow_ratio", 1.0),
            retained_flow_amount=item.get("retained_flow_amount", item.get("amount", 0.0)),
            timestamp=item.get("timestamp", 0.0),
            chain=item.get("chain", "BTC"),
            tx_hash=item.get("tx_hash", ""),
            depth=item.get("depth", 1)
        )
    return subgraph


def build_flow_graph(tx_df: pd.DataFrame) -> nx.MultiDiGraph:
    """
    Builds a directed multigraph from normalized transaction records.
    tx_df columns: [from_address, to_address, amount, timestamp, chain, tx_hash]
    """
    G = nx.MultiDiGraph()

    for _, row in tx_df.iterrows():
        from_addr = str(row['from_address'])
        to_addr = str(row['to_address'])
        amount = float(row.get('amount', 0.0))
        timestamp = float(row.get('timestamp', 0.0))
        chain = str(row.get('chain', 'BTC'))
        tx_hash = str(row.get('tx_hash', ''))

        G.add_node(from_addr, type='address')
        G.add_node(to_addr, type='address')
        G.add_edge(
            from_addr,
            to_addr,
            amount=amount,
            timestamp=timestamp,
            chain=chain,
            tx_hash=tx_hash
        )

    return G


def trace_fund_flow(
    graph: nx.MultiDiGraph,
    seed_address: str,
    min_amount: float = 0.0,
    max_depth: int = 4,
    direction: str = "forward",
    enforce_temporal_order: bool = True,
    initial_balance: Optional[float] = None,
    include_subgraph: bool = False
) -> Any:
    """
    Advanced BFS traversal tracing fund flows from seed_address up to max_depth.
    Supports directional tracing (forward, backward, bidirectional), strict temporal
    consistency (t_{k+1} >= t_k), proportional flow decay accounting, and exact subgraph extraction.
    """
    if seed_address not in graph:
        if include_subgraph:
            empty_g = nx.MultiDiGraph()
            return {"traces": [], "subgraph": empty_g, "graph_dict": graph_to_dict(empty_g)}
        return []

    traces = []
    # Queue item tuple: (curr_node, depth, path, cumulative_amount, last_timestamp, retained_flow)
    seed_amount = initial_balance if initial_balance is not None else 0.0
    queue = [(seed_address, 0, [seed_address], 0.0, 0.0, seed_amount)]

    while queue:
        curr_node, depth, path, cumulative_amount, last_ts, retained_flow = queue.pop(0)

        if depth >= max_depth:
            continue

        if direction in ["forward", "bidirectional"]:
            out_edges = graph.out_edges(curr_node, data=True)
            total_out = sum(d.get('amount', 0.0) for _, _, d in out_edges)

            for u, v, data in out_edges:
                amt = data.get('amount', 0.0)
                ts = float(data.get('timestamp', 0.0))

                if amt < min_amount:
                    continue

                if enforce_temporal_order and depth > 0 and ts < last_ts:
                    continue  # Enforce temporal flow consistency

                flow_ratio = amt / total_out if total_out > 0 else 1.0
                curr_retained = retained_flow * flow_ratio if depth > 0 or initial_balance is not None else amt
                new_cumulative = cumulative_amount + amt
                new_path = path + [v]

                trace_item = {
                    "depth": depth + 1,
                    "direction": "forward",
                    "from_address": u,
                    "to_address": v,
                    "amount": amt,
                    "flow_ratio": round(flow_ratio, 4),
                    "retained_flow_amount": round(curr_retained, 4),
                    "cumulative_amount": new_cumulative,
                    "timestamp": ts,
                    "time_delta_seconds": round(ts - last_ts, 2) if depth > 0 else 0.0,
                    "chain": data.get('chain', 'BTC'),
                    "tx_hash": data.get('tx_hash', ''),
                    "path": new_path
                }
                traces.append(trace_item)

                if v not in path:
                    queue.append((v, depth + 1, new_path, new_cumulative, ts, curr_retained))

        if direction in ["backward", "bidirectional"]:
            in_edges = graph.in_edges(curr_node, data=True)
            total_in = sum(d.get('amount', 0.0) for _, _, d in in_edges)

            for u, v, data in in_edges:
                amt = data.get('amount', 0.0)
                ts = float(data.get('timestamp', 0.0))

                if amt < min_amount:
                    continue

                if enforce_temporal_order and depth > 0 and ts > last_ts and last_ts > 0:
                    continue

                flow_ratio = amt / total_in if total_in > 0 else 1.0
                curr_retained = retained_flow * flow_ratio if depth > 0 or initial_balance is not None else amt
                new_cumulative = cumulative_amount + amt
                new_path = path + [u]

                trace_item = {
                    "depth": depth + 1,
                    "direction": "backward",
                    "from_address": u,
                    "to_address": v,
                    "amount": amt,
                    "flow_ratio": round(flow_ratio, 4),
                    "retained_flow_amount": round(curr_retained, 4),
                    "cumulative_amount": new_cumulative,
                    "timestamp": ts,
                    "time_delta_seconds": round(last_ts - ts, 2) if depth > 0 else 0.0,
                    "chain": data.get('chain', 'BTC'),
                    "tx_hash": data.get('tx_hash', ''),
                    "path": new_path
                }
                traces.append(trace_item)

                if u not in path:
                    queue.append((u, depth + 1, new_path, new_cumulative, ts, curr_retained))

    if include_subgraph:
        subg = extract_trace_subgraph(graph, traces)
        return {
            "traces": traces,
            "subgraph": subg,
            "graph_dict": graph_to_dict(subg)
        }

    return traces


def detect_peel_chain(
    graph: nx.MultiDiGraph,
    start_node: str,
    min_length: int = 3,
    max_peel_ratio: float = 0.35,
    include_subgraph: bool = True
) -> List[Dict[str, Any]]:
    """
    Detects peel-chain patterns starting from start_node.
    Calculates multi-hop peel ratios, velocity time deltas, peeled totals,
    and returns exact peel chain subgraphs.
    """
    peel_chains = []
    if start_node not in graph:
        return peel_chains

    curr = start_node
    chain_hops = []
    peel_subgraph = nx.MultiDiGraph()
    visited_nodes = {start_node}

    while True:
        out_edges = list(graph.out_edges(curr, data=True))
        if len(out_edges) < 2:
            break

        total_out = sum(d.get('amount', 0.0) for _, _, d in out_edges)
        if total_out <= 0:
            break

        sorted_edges = sorted(out_edges, key=lambda e: e[2].get('amount', 0.0), reverse=True)
        main_edge = sorted_edges[0]
        peel_edge = sorted_edges[1]

        main_amt = main_edge[2].get('amount', 0.0)
        peel_amt = peel_edge[2].get('amount', 0.0)
        peel_ratio = peel_amt / total_out

        if peel_ratio <= max_peel_ratio:
            next_hop = main_edge[1]
            peel_dest = peel_edge[1]
            main_ts = float(main_edge[2].get('timestamp', 0.0))
            peel_ts = float(peel_edge[2].get('timestamp', 0.0))

            hop_time_delta = 0.0
            if chain_hops:
                prev_ts = chain_hops[-1].get("timestamp", 0.0)
                hop_time_delta = main_ts - prev_ts if main_ts >= prev_ts else 0.0

            hop_info = {
                "hop_index": len(chain_hops) + 1,
                "from_address": curr,
                "main_pass_to": next_hop,
                "main_amount": main_amt,
                "peeled_to": peel_dest,
                "peeled_amount": peel_amt,
                "peel_ratio": round(peel_ratio, 4),
                "timestamp": main_ts,
                "time_delta_seconds": hop_time_delta,
                "tx_hash": main_edge[2].get('tx_hash', '')
            }
            chain_hops.append(hop_info)

            # Add to peel subgraph
            peel_subgraph.add_node(curr, type="address")
            peel_subgraph.add_node(next_hop, type="address")
            peel_subgraph.add_node(peel_dest, type="address")
            peel_subgraph.add_edge(curr, next_hop, amount=main_amt, type="main_pass", timestamp=main_ts)
            peel_subgraph.add_edge(curr, peel_dest, amount=peel_amt, type="peeled_out", timestamp=peel_ts)

            curr = next_hop
            if curr in visited_nodes:
                break
            visited_nodes.add(curr)
        else:
            break

    if len(chain_hops) >= min_length:
        total_peeled = sum(h["peeled_amount"] for h in chain_hops)
        avg_peel_ratio = sum(h["peel_ratio"] for h in chain_hops) / len(chain_hops)
        start_ts = chain_hops[0]["timestamp"]
        end_ts = chain_hops[-1]["timestamp"]

        result_entry = {
            "start_address": start_node,
            "end_address": curr,
            "length": len(chain_hops),
            "total_peeled_amount": round(total_peeled, 4),
            "main_pass_end_balance": round(chain_hops[-1]["main_amount"], 4),
            "avg_peel_ratio": round(avg_peel_ratio, 4),
            "peel_velocity_seconds": round(max(0.0, end_ts - start_ts), 2),
            "peeled_addresses": [h["peeled_to"] for h in chain_hops],
            "hops": chain_hops
        }
        if include_subgraph:
            result_entry["peel_subgraph"] = peel_subgraph
            result_entry["graph_dict"] = graph_to_dict(peel_subgraph)

        peel_chains.append(result_entry)

    return peel_chains


def detect_all_peel_chains(
    graph: nx.MultiDiGraph,
    min_length: int = 3,
    max_peel_ratio: float = 0.35,
    include_subgraph: bool = True
) -> List[Dict[str, Any]]:
    """
    Scans the entire graph to discover all peel chains of at least min_length.
    Prevents redundant reporting of sub-chains by tracking visited backbone nodes.
    """
    all_chains = []
    evaluated_starts = set()

    for node in graph.nodes():
        if graph.out_degree(node) >= 2 and node not in evaluated_starts:
            chains = detect_peel_chain(
                graph,
                start_node=node,
                min_length=min_length,
                max_peel_ratio=max_peel_ratio,
                include_subgraph=include_subgraph
            )
            for c in chains:
                all_chains.append(c)
                # Mark intermediate backbone nodes to prevent duplicate sub-chain detection
                for h in c["hops"]:
                    evaluated_starts.add(h["from_address"])

    return all_chains


def compute_gini_coefficient(amounts: List[float]) -> float:
    """
    Calculates the Gini coefficient (0.0 to 1.0) of transaction amounts.
    0.0 = perfectly equal dispersion/consolidation.
    1.0 = maximal concentration.
    """
    if not amounts or len(amounts) <= 1:
        return 0.0
    arr = np.array(sorted(amounts), dtype=np.float64)
    n = len(arr)
    mean = np.mean(arr)
    if mean <= 0:
        return 0.0
    index = np.arange(1, n + 1)
    return float((2 * np.sum(index * arr) - (n + 1) * np.sum(arr)) / (n * np.sum(arr)))


def compute_hhi_index(amounts: List[float]) -> float:
    """
    Calculates the Herfindahl-Hirschman Index (HHI) for transaction flow concentration.
    Range: (0.0, 1.0]. Lower HHI indicates equal fan dispersion.
    """
    total = sum(amounts)
    if total <= 0:
        return 0.0
    shares = [a / total for a in amounts]
    return float(sum(s ** 2 for s in shares))


def detect_fan_out_fan_in(
    graph: nx.MultiDiGraph,
    min_fan_degree: int = 4,
    max_gini_threshold: Optional[float] = None,
    include_subgraphs: bool = True
) -> Dict[str, List[Dict[str, Any]]]:
    """
    Identifies high out-degree Fan-Out nodes (dispersion) and high in-degree Fan-In nodes (consolidation).
    Computes statistical metrics (Gini coefficient, HHI index, temporal burstiness variance)
    and attaches exact induced subgraphs for visualizers and analysis.
    """
    fan_out_nodes = []
    fan_in_nodes = []

    for node in graph.nodes():
        out_degree = graph.out_degree(node)
        in_degree = graph.in_degree(node)

        # 1. Fan-Out Node Detection
        if out_degree >= min_fan_degree and out_degree > 2 * max(in_degree, 1):
            out_edges = list(graph.out_edges(node, data=True))
            amounts = [d.get('amount', 0.0) for _, _, d in out_edges]
            timestamps = [d.get('timestamp', 0.0) for _, _, d in out_edges]
            total_dispensed = sum(amounts)

            gini = compute_gini_coefficient(amounts)
            hhi = compute_hhi_index(amounts)

            ts_span = max(timestamps) - min(timestamps) if timestamps else 0.0
            ts_std = float(np.std(timestamps)) if len(timestamps) > 1 else 0.0

            if max_gini_threshold is None or gini <= max_gini_threshold:
                fo_entry = {
                    "address": node,
                    "out_degree": out_degree,
                    "in_degree": in_degree,
                    "total_dispensed_amount": round(total_dispensed, 4),
                    "fan_ratio": round(out_degree / max(in_degree, 1), 2),
                    "gini_coefficient": round(gini, 4),
                    "hhi_index": round(hhi, 4),
                    "time_span_seconds": round(ts_span, 2),
                    "timestamp_std_seconds": round(ts_std, 2),
                    "target_addresses": list(set(v for _, v, _ in out_edges))
                }

                if include_subgraphs:
                    subg = nx.MultiDiGraph()
                    subg.add_node(node, type="fan_out_center")
                    for u, v, d in out_edges:
                        subg.add_node(v, type="fan_out_target")
                        subg.add_edge(u, v, **d)
                    fo_entry["fan_out_subgraph"] = subg
                    fo_entry["graph_dict"] = graph_to_dict(subg)

                fan_out_nodes.append(fo_entry)

        # 2. Fan-In Node Detection
        if in_degree >= min_fan_degree and in_degree > 2 * max(out_degree, 1):
            in_edges = list(graph.in_edges(node, data=True))
            amounts = [d.get('amount', 0.0) for _, _, d in in_edges]
            timestamps = [d.get('timestamp', 0.0) for _, _, d in in_edges]
            total_consolidated = sum(amounts)

            gini = compute_gini_coefficient(amounts)
            hhi = compute_hhi_index(amounts)

            ts_span = max(timestamps) - min(timestamps) if timestamps else 0.0
            ts_std = float(np.std(timestamps)) if len(timestamps) > 1 else 0.0

            if max_gini_threshold is None or gini <= max_gini_threshold:
                fi_entry = {
                    "address": node,
                    "in_degree": in_degree,
                    "out_degree": out_degree,
                    "total_consolidated_amount": round(total_consolidated, 4),
                    "fan_ratio": round(in_degree / max(out_degree, 1), 2),
                    "gini_coefficient": round(gini, 4),
                    "hhi_index": round(hhi, 4),
                    "time_span_seconds": round(ts_span, 2),
                    "timestamp_std_seconds": round(ts_std, 2),
                    "source_addresses": list(set(u for u, _, _ in in_edges))
                }

                if include_subgraphs:
                    subg = nx.MultiDiGraph()
                    subg.add_node(node, type="fan_in_center")
                    for u, v, d in in_edges:
                        subg.add_node(u, type="fan_in_source")
                        subg.add_edge(u, v, **d)
                    fi_entry["fan_in_subgraph"] = subg
                    fi_entry["graph_dict"] = graph_to_dict(subg)

                fan_in_nodes.append(fi_entry)

    return {
        "fan_out": sorted(fan_out_nodes, key=lambda x: x["out_degree"], reverse=True),
        "fan_in": sorted(fan_in_nodes, key=lambda x: x["in_degree"], reverse=True)
    }

