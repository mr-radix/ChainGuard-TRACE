"""UTXO clustering, flow-graph construction, concentration metrics, and fan-in/out detectors."""

from typing import Any

import networkx as nx
import numpy as np
import pandas as pd


class UnionFind:
    """Disjoint Set Union (DSU) data structure for UTXO address clustering."""

    def __init__(self) -> None:
        self.parent: dict[str, str] = {}
        self.rank: dict[str, int] = {}

    def find(self, item: str) -> str:
        if item not in self.parent:
            self.parent[item] = item
            self.rank[item] = 0
            return item
        root = item
        while self.parent[root] != root:
            root = self.parent[root]
        curr = item
        while curr != root:
            nxt = self.parent[curr]
            self.parent[curr] = root
            curr = nxt
        return root

    def union(self, item1: str, item2: str) -> None:
        root1 = self.find(item1)
        root2 = self.find(item2)
        if root1 == root2:
            return
        r1 = self.rank.get(root1, 0)
        r2 = self.rank.get(root2, 0)
        if r1 < r2:
            self.parent[root1] = root2
        elif r1 > r2:
            self.parent[root2] = root1
        else:
            self.parent[root2] = root1
            self.rank[root1] = r1 + 1

    def get_clusters(self) -> dict[str, str]:
        return {item: self.find(item) for item in self.parent}


def common_input_clustering(tx_inputs_df: pd.DataFrame) -> dict[str, str]:
    """UTXO common-input ownership heuristic (unvalidated; breaks under CoinJoin/PayJoin)."""
    uf = UnionFind()
    grouped = tx_inputs_df.groupby("tx_hash")["address"].apply(list)
    for addresses in grouped:
        if len(addresses) > 1:
            first_addr = str(addresses[0])
            for addr in addresses[1:]:
                uf.union(first_addr, str(addr))
    return uf.get_clusters()


def graph_to_dict(graph: nx.MultiDiGraph) -> dict[str, Any]:
    """Serialize a NetworkX MultiDiGraph into a JSON-friendly dictionary."""
    nodes = []
    for node, data in graph.nodes(data=True):
        node_entry: dict[str, Any] = {"id": str(node)}
        node_entry.update(data)
        nodes.append(node_entry)

    edges = []
    for u, v, k, data in graph.edges(keys=True, data=True):
        edge_entry: dict[str, Any] = {"source": str(u), "target": str(v), "key": k}
        edge_entry.update(data)
        edges.append(edge_entry)

    return {
        "nodes": nodes,
        "edges": edges,
        "summary": {
            "node_count": graph.number_of_nodes(),
            "edge_count": graph.number_of_edges(),
            "is_directed": graph.is_directed(),
            "is_multigraph": graph.is_multigraph(),
        },
    }


def build_flow_graph(tx_df: pd.DataFrame) -> nx.MultiDiGraph:
    """Build a directed multigraph from normalized transaction records."""
    graph = nx.MultiDiGraph()
    for _, row in tx_df.iterrows():
        from_addr = str(row["from_address"])
        to_addr = str(row["to_address"])
        graph.add_node(from_addr, type="address")
        graph.add_node(to_addr, type="address")
        graph.add_edge(
            from_addr,
            to_addr,
            amount=float(row.get("amount", 0.0)),
            timestamp=float(row.get("timestamp", 0.0)),
            chain=str(row.get("chain", "BTC")),
            tx_hash=str(row.get("tx_hash", "")),
        )
    return graph


def extract_trace_subgraph(graph: nx.MultiDiGraph, traces: list[dict[str, Any]]) -> nx.MultiDiGraph:
    """Extract the induced MultiDiGraph for a list of fund-flow trace step items."""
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
            depth=item.get("depth", 1),
        )
    return subgraph


def compute_gini_coefficient(amounts: list[float]) -> float:
    """Calculate the Gini coefficient (0.0 to 1.0) of transaction amounts."""
    if len(amounts) <= 1:
        return 0.0
    arr = np.array(sorted(amounts), dtype=np.float64)
    if float(np.mean(arr)) <= 0.0:
        return 0.0
    n = len(arr)
    index = np.arange(1, n + 1)
    return float((2 * np.sum(index * arr) - (n + 1) * np.sum(arr)) / (n * np.sum(arr)))


def compute_hhi_index(amounts: list[float]) -> float:
    """Calculate the Herfindahl-Hirschman Index (HHI) for flow concentration."""
    total = sum(amounts)
    if total <= 0.0:
        return 0.0
    shares = [a / total for a in amounts]
    return float(sum(s**2 for s in shares))


def detect_fan_out_fan_in(
    graph: nx.MultiDiGraph,
    min_fan_degree: int = 4,
    max_gini_threshold: float | None = None,
    include_subgraphs: bool = True,
) -> dict[str, list[dict[str, Any]]]:
    """Identify high out-degree fan-out and high in-degree fan-in nodes (unvalidated heuristic)."""
    fan_out_nodes: list[dict[str, Any]] = []
    fan_in_nodes: list[dict[str, Any]] = []

    for node in graph.nodes():
        out_degree = int(graph.out_degree(node))
        in_degree = int(graph.in_degree(node))

        if out_degree >= min_fan_degree and out_degree > 2 * max(in_degree, 1):
            out_edges = list(graph.out_edges(node, data=True))
            amounts = [float(d.get("amount", 0.0)) for _, _, d in out_edges]
            timestamps = [float(d.get("timestamp", 0.0)) for _, _, d in out_edges]
            gini = compute_gini_coefficient(amounts)
            if max_gini_threshold is None or gini <= max_gini_threshold:
                fo_entry: dict[str, Any] = {
                    "address": node,
                    "out_degree": out_degree,
                    "in_degree": in_degree,
                    "total_dispensed_amount": round(sum(amounts), 4),
                    "fan_ratio": round(out_degree / max(in_degree, 1), 2),
                    "gini_coefficient": round(gini, 4),
                    "hhi_index": round(compute_hhi_index(amounts), 4),
                    "time_span_seconds": round(max(timestamps) - min(timestamps), 2) if timestamps else 0.0,
                    "timestamp_std_seconds": round(float(np.std(timestamps)), 2) if len(timestamps) > 1 else 0.0,
                    "target_addresses": sorted({str(v) for _, v, _ in out_edges}),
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

        if in_degree >= min_fan_degree and in_degree > 2 * max(out_degree, 1):
            in_edges = list(graph.in_edges(node, data=True))
            amounts = [float(d.get("amount", 0.0)) for _, _, d in in_edges]
            timestamps = [float(d.get("timestamp", 0.0)) for _, _, d in in_edges]
            gini = compute_gini_coefficient(amounts)
            if max_gini_threshold is None or gini <= max_gini_threshold:
                fi_entry: dict[str, Any] = {
                    "address": node,
                    "in_degree": in_degree,
                    "out_degree": out_degree,
                    "total_consolidated_amount": round(sum(amounts), 4),
                    "fan_ratio": round(in_degree / max(out_degree, 1), 2),
                    "gini_coefficient": round(gini, 4),
                    "hhi_index": round(compute_hhi_index(amounts), 4),
                    "time_span_seconds": round(max(timestamps) - min(timestamps), 2) if timestamps else 0.0,
                    "timestamp_std_seconds": round(float(np.std(timestamps)), 2) if len(timestamps) > 1 else 0.0,
                    "source_addresses": sorted({str(u) for u, _, _ in in_edges}),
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
        "fan_in": sorted(fan_in_nodes, key=lambda x: x["in_degree"], reverse=True),
    }
