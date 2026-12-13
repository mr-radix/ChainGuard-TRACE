"""Temporal & Hybrid Gated Model (Rung 5 & Rung 6) with branch ablations."""

import torch
import torch.nn.functional as F
from torch import nn

from src.chainguard_trace.models.graph.gnn import GraphSAGELayer


class HybridGatedModel(nn.Module):
    """
    Hybrid model combining:
    - Graph branch (2-layer GraphSAGE)
    - Temporal branch (time-step-conditioned MLP + residual over normalized step)
    - Feature-preservation skip branch (tabular projection)
    - Learned per-node softmax gating over active branches (or fixed average)
    """

    def __init__(
        self,
        in_features: int,
        hidden_dim: int = 64,
        dropout: float = 0.2,
        use_graph: bool = True,
        use_temporal: bool = True,
        use_skip: bool = True,
        fixed_gating: bool = False,
        max_time_step: float = 49.0,
    ) -> None:
        super().__init__()
        if not (use_graph or use_temporal or use_skip):
            raise ValueError("At least one branch must be enabled")
        self.use_graph = use_graph
        self.use_temporal = use_temporal
        self.use_skip = use_skip
        self.fixed_gating = fixed_gating
        self.max_time_step = max_time_step
        self.dropout = nn.Dropout(dropout)

        if use_graph:
            self.g_conv1 = GraphSAGELayer(in_features, hidden_dim)
            self.g_conv2 = GraphSAGELayer(hidden_dim, hidden_dim)
            self.g_norm = nn.LayerNorm(hidden_dim)

        if use_temporal:
            self.t_fc1 = nn.Linear(in_features + 1, hidden_dim)
            self.t_fc2 = nn.Linear(hidden_dim, hidden_dim)
            self.t_norm = nn.LayerNorm(hidden_dim)

        if use_skip:
            self.s_fc = nn.Linear(in_features, hidden_dim)
            self.s_norm = nn.LayerNorm(hidden_dim)

        n_branches = int(use_graph) + int(use_temporal) + int(use_skip)
        self.n_branches = n_branches
        self.gate_net = nn.Linear(hidden_dim * n_branches, n_branches)
        self.classifier = nn.Linear(hidden_dim, 1)

    def forward_with_gates(
        self,
        x: torch.Tensor,
        edge_index: torch.Tensor,
        time_steps: torch.Tensor,
    ) -> tuple[torch.Tensor, torch.Tensor]:
        branches: list[torch.Tensor] = []

        if self.use_graph:
            hg = self.dropout(self.g_conv1(x, edge_index))
            hg = self.g_norm(self.g_conv2(hg, edge_index))
            branches.append(hg)

        if self.use_temporal:
            # Step-relative context (within-step L2 deviation norm, avoids OOD monotonic time extrapolation)
            rel_norm = torch.norm(x, dim=-1, keepdim=True) / max(float(x.size(-1)) ** 0.5, 1.0)
            xt = torch.cat([x, rel_norm], dim=-1)
            ht = F.relu(self.t_fc1(xt))
            ht = self.dropout(ht)
            ht = self.t_norm(F.relu(self.t_fc2(ht)))
            branches.append(ht)

        if self.use_skip:
            hs = self.s_norm(F.relu(self.s_fc(x)))
            branches.append(hs)

        if self.n_branches == 1:
            gates = torch.ones((x.size(0), 1), device=x.device, dtype=x.dtype)
            fused = branches[0]
        else:
            stacked = torch.stack(branches, dim=1)  # [N, B, H]
            if self.fixed_gating:
                gates = torch.full(
                    (x.size(0), self.n_branches),
                    1.0 / self.n_branches,
                    device=x.device,
                    dtype=x.dtype,
                )
            else:
                concat = torch.cat(branches, dim=-1)
                gates = F.softmax(self.gate_net(concat), dim=-1)
            fused = (stacked * gates.unsqueeze(-1)).sum(dim=1)

        logits = self.classifier(self.dropout(fused)).squeeze(-1)
        return logits, gates

    def forward(
        self,
        x: torch.Tensor,
        edge_index: torch.Tensor,
        time_steps: torch.Tensor | None = None,
    ) -> torch.Tensor:
        if time_steps is None:
            time_steps = torch.zeros(x.size(0), device=x.device, dtype=x.dtype)
        logits, _ = self.forward_with_gates(x, edge_index, time_steps)
        return logits
