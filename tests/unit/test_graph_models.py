"""Unit & parity tests for GCN, GraphSAGE, GAT, neighbor sampling, and HybridGatedModel."""

import torch
import torch.nn.functional as F

from src.chainguard_trace.models.graph.gnn import (
    ConfigurableGNN,
    GATLayer,
    GCNLayer,
    GraphSAGELayer,
    prepare_edge_direction,
    sample_k_hop_neighbors,
)
from src.chainguard_trace.models.temporal.hybrid import HybridGatedModel


def test_gcn_layer_matches_dense_reference():
    torch.manual_seed(0)
    x = torch.randn(4, 5)
    edge_index = torch.tensor([[0, 1, 2], [1, 2, 3]], dtype=torch.long)

    layer = GCNLayer(5, 3)
    out = layer(x, edge_index)

    # Dense reference: A_hat = D^{-1/2} (A + I) D^{-1/2}
    adj = torch.eye(4)
    for s, d in zip(edge_index[0].tolist(), edge_index[1].tolist()):
        adj[d, s] += 1.0
    deg = adj.sum(dim=1)
    d_inv_sqrt = torch.pow(deg, -0.5)
    a_hat = d_inv_sqrt.unsqueeze(1) * adj * d_inv_sqrt.unsqueeze(0)
    ref = F.relu(a_hat @ layer.linear(x))

    assert torch.allclose(out, ref, atol=1e-5)


def test_graphsage_layer_matches_dense_reference():
    torch.manual_seed(1)
    x = torch.randn(4, 5)
    edge_index = torch.tensor([[0, 2, 1], [1, 1, 3]], dtype=torch.long)

    layer = GraphSAGELayer(5, 3)
    out = layer(x, edge_index)

    # Dense mean neighbor aggregation
    agg = torch.zeros_like(x)
    agg[1] = 0.5 * (x[0] + x[2])
    agg[3] = x[1]
    ref = F.relu(layer.self_linear(x) + layer.neigh_linear(agg))

    assert torch.allclose(out, ref, atol=1e-5)


def test_gat_and_configurable_gnn_and_sampler():
    x = torch.randn(10, 6)
    edge_index = torch.tensor([[0, 1, 2, 3, 4], [1, 2, 3, 4, 5]], dtype=torch.long)

    gat = GATLayer(6, 4)
    assert gat(x, edge_index).shape == (10, 4)

    for arch in ("gcn", "graphsage", "gat"):
        model = ConfigurableGNN(6, hidden_dim=8, num_layers=2, arch=arch)
        assert model(x, prepare_edge_direction(edge_index, "both")).shape == (10,)

    subset, sub_e, seed_mask = sample_k_hop_neighbors(
        edge_index, torch.tensor([5]), fanouts=[2, 2], num_nodes=10
    )
    assert 5 in subset.tolist()
    assert seed_mask.sum().item() == 1
    assert sub_e.shape[0] == 2


def test_hybrid_gated_model_and_ablations():
    x = torch.randn(12, 8)
    edge_index = torch.tensor([[0, 1, 2], [1, 2, 3]], dtype=torch.long)
    steps = torch.arange(1, 13, dtype=torch.float32)

    full = HybridGatedModel(8, hidden_dim=16)
    logits, gates = full.forward_with_gates(x, edge_index, steps)
    assert logits.shape == (12,)
    assert gates.shape == (12, 3)
    assert torch.allclose(gates.sum(dim=-1), torch.ones(12), atol=1e-5)

    for kwargs in (
        {"use_graph": False},
        {"use_temporal": False},
        {"use_skip": False},
        {"fixed_gating": True},
    ):
        abl = HybridGatedModel(8, hidden_dim=16, **kwargs)
        assert abl(x, edge_index, steps).shape == (12,)
