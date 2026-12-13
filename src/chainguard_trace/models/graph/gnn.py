"""Static GNN architectures (GCN, GraphSAGE, GAT), edge-direction utils, and neighbor sampling."""

import torch
import torch.nn.functional as F
from torch import nn


def prepare_edge_direction(edge_index: torch.Tensor, direction: str = "incoming") -> torch.Tensor:
    """Return edge_index configured for 'incoming', 'outgoing', or 'both' directions."""
    if edge_index.numel() == 0:
        return edge_index
    if direction == "incoming":
        return edge_index
    if direction == "outgoing":
        return torch.stack([edge_index[1], edge_index[0]], dim=0)
    if direction == "both":
        rev = torch.stack([edge_index[1], edge_index[0]], dim=0)
        return torch.cat([edge_index, rev], dim=1)
    raise ValueError(f"Unknown edge direction '{direction}'; expected 'incoming', 'outgoing', or 'both'.")


def sample_k_hop_neighbors(
    edge_index: torch.Tensor,
    seed_nodes: torch.Tensor,
    fanouts: list[int],
    num_nodes: int,
) -> tuple[torch.Tensor, torch.Tensor, torch.Tensor]:
    """
    Sample a k-hop induced neighborhood around seed_nodes for mini-batch GNN training.
    Returns (subset_node_ids, relabeled_edge_index, seed_mask_in_subset).
    """
    if edge_index.numel() == 0 or len(fanouts) == 0:
        subset = torch.unique(seed_nodes)
        seed_mask = torch.ones(subset.size(0), dtype=torch.bool, device=seed_nodes.device)
        empty_e = torch.empty((2, 0), dtype=torch.long, device=seed_nodes.device)
        return subset, empty_e, seed_mask

    device = seed_nodes.device
    visited = torch.zeros(num_nodes, dtype=torch.bool, device=device)
    frontier = torch.unique(seed_nodes)
    visited[frontier] = True

    src, dst = edge_index[0], edge_index[1]
    for fanout in fanouts:
        if frontier.numel() == 0:
            break
        mask = torch.isin(dst, frontier)
        cand_src = src[mask]
        if cand_src.numel() > fanout * frontier.numel():
            perm = torch.randperm(cand_src.numel(), device=device)[: fanout * frontier.numel()]
            cand_src = cand_src[perm]
        new_nodes = torch.unique(cand_src)
        new_nodes = new_nodes[~visited[new_nodes]]
        visited[new_nodes] = True
        frontier = new_nodes

    subset = torch.where(visited)[0]
    node_map = torch.full((num_nodes,), -1, dtype=torch.long, device=device)
    node_map[subset] = torch.arange(subset.size(0), dtype=torch.long, device=device)

    edge_mask = visited[src] & visited[dst]
    sub_edges = torch.stack([node_map[src[edge_mask]], node_map[dst[edge_mask]]], dim=0)
    seed_mask = torch.isin(subset, seed_nodes)
    return subset, sub_edges, seed_mask


class GraphSAGELayer(nn.Module):
    """GraphSAGE mean aggregator: ReLU(W_self x + W_neigh mean_{u in N(v)} x_u)."""

    def __init__(self, in_features: int, out_features: int) -> None:
        super().__init__()
        self.self_linear = nn.Linear(in_features, out_features)
        self.neigh_linear = nn.Linear(in_features, out_features)

    def forward(self, x: torch.Tensor, edge_index: torch.Tensor) -> torch.Tensor:
        n_nodes = x.size(0)
        out_self = self.self_linear(x)
        if edge_index.numel() == 0:
            return F.relu(out_self)

        src, dst = edge_index[0], edge_index[1]
        deg = torch.zeros(n_nodes, device=x.device, dtype=x.dtype)
        deg.scatter_add_(0, dst, torch.ones_like(dst, dtype=x.dtype))
        deg = torch.clamp(deg, min=1.0)

        neigh_x = x[src]
        agg = torch.zeros((n_nodes, x.size(1)), device=x.device, dtype=x.dtype)
        agg.scatter_add_(0, dst.unsqueeze(1).expand_as(neigh_x), neigh_x)
        agg = agg / deg.unsqueeze(1)
        return F.relu(out_self + self.neigh_linear(agg))


class GCNLayer(nn.Module):
    """Symmetric normalized GCN layer with self-loops."""

    def __init__(self, in_features: int, out_features: int) -> None:
        super().__init__()
        self.linear = nn.Linear(in_features, out_features)

    def forward(self, x: torch.Tensor, edge_index: torch.Tensor) -> torch.Tensor:
        n_nodes = x.size(0)
        h = self.linear(x)
        self_loops = torch.arange(n_nodes, device=x.device).unsqueeze(0).repeat(2, 1)
        full_edges = torch.cat([edge_index, self_loops], dim=1) if edge_index.numel() > 0 else self_loops

        s, d = full_edges[0], full_edges[1]
        deg = torch.zeros(n_nodes, device=x.device, dtype=x.dtype)
        deg.scatter_add_(0, d, torch.ones_like(d, dtype=x.dtype))
        deg_inv_sqrt = torch.pow(torch.clamp(deg, min=1.0), -0.5)
        norm = deg_inv_sqrt[s] * deg_inv_sqrt[d]

        out = torch.zeros((n_nodes, h.size(1)), device=x.device, dtype=x.dtype)
        out.scatter_add_(0, d.unsqueeze(1).expand(-1, h.size(1)), h[s] * norm.unsqueeze(1))
        return F.relu(out)


class GATLayer(nn.Module):
    """Single-head Graph Attention Network layer with edge-wise softmax."""

    def __init__(self, in_features: int, out_features: int, negative_slope: float = 0.2) -> None:
        super().__init__()
        self.linear = nn.Linear(in_features, out_features, bias=False)
        self.attn_src = nn.Parameter(torch.empty(out_features))
        self.attn_dst = nn.Parameter(torch.empty(out_features))
        self.bias = nn.Parameter(torch.zeros(out_features))
        self.leaky_relu = nn.LeakyReLU(negative_slope)
        nn.init.xavier_uniform_(self.linear.weight)
        nn.init.xavier_uniform_(self.attn_src.unsqueeze(0))
        nn.init.xavier_uniform_(self.attn_dst.unsqueeze(0))

    def forward(self, x: torch.Tensor, edge_index: torch.Tensor) -> torch.Tensor:
        n_nodes = x.size(0)
        h = self.linear(x)
        self_loops = torch.arange(n_nodes, device=x.device).unsqueeze(0).repeat(2, 1)
        full_edges = torch.cat([edge_index, self_loops], dim=1) if edge_index.numel() > 0 else self_loops

        s, d = full_edges[0], full_edges[1]
        e_src = (h * self.attn_src).sum(dim=-1)
        e_dst = (h * self.attn_dst).sum(dim=-1)
        scores = self.leaky_relu(e_src[s] + e_dst[d])

        # Numerically stable segment softmax over dst nodes
        max_scores = torch.full((n_nodes,), -1e9, device=x.device, dtype=x.dtype)
        max_scores.scatter_reduce_(0, d, scores, reduce="amax", include_self=True)
        exp_scores = torch.exp(scores - max_scores[d])
        denom = torch.zeros(n_nodes, device=x.device, dtype=x.dtype)
        denom.scatter_add_(0, d, exp_scores)
        alpha = exp_scores / torch.clamp(denom[d], min=1e-12)

        out = torch.zeros((n_nodes, h.size(1)), device=x.device, dtype=x.dtype)
        out.scatter_add_(0, d.unsqueeze(1).expand(-1, h.size(1)), h[s] * alpha.unsqueeze(1))
        return F.elu(out + self.bias)


class ConfigurableGNN(nn.Module):
    """Configurable 1–3 layer GCN, GraphSAGE, or GAT model for depth/arch ablations."""

    def __init__(
        self,
        in_features: int,
        hidden_dim: int = 64,
        num_layers: int = 2,
        arch: str = "graphsage",
        dropout: float = 0.2,
    ) -> None:
        super().__init__()
        if num_layers < 1 or num_layers > 4:
            raise ValueError("num_layers must be between 1 and 4")
        layer_cls = {"gcn": GCNLayer, "graphsage": GraphSAGELayer, "gat": GATLayer}.get(arch)
        if layer_cls is None:
            raise ValueError(f"Unknown GNN arch '{arch}'")

        layers: list[nn.Module] = []
        in_dim = in_features
        for _ in range(num_layers):
            layers.append(layer_cls(in_dim, hidden_dim))
            in_dim = hidden_dim
        self.layers = nn.ModuleList(layers)
        self.norms = nn.ModuleList([nn.LayerNorm(hidden_dim) for _ in range(num_layers)])
        self.dropout = nn.Dropout(dropout)
        self.classifier = nn.Linear(hidden_dim, 1)

    def forward(self, x: torch.Tensor, edge_index: torch.Tensor) -> torch.Tensor:
        h = x
        for layer, norm in zip(self.layers, self.norms):
            h = self.dropout(norm(layer(h, edge_index)))
        return self.classifier(h).squeeze(-1)
