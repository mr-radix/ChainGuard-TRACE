# Phase 3 Evaluation Report: Graph & Temporal Models (E3, E6, E12)

**Git commit:** `9b68ebaf5ba594b59bbdb14b02769b87c3ef96e7` | **Device:** `cuda` | **Seeds:** `[42, 43, 44, 45, 46]`

## 1. E3: Static GNNs, Edge Direction & Depth Ablations (Elliptic)

| Variant | AP (Mean ± Std) | F1 (Mean ± Std) |
|---|---|---|
| `gcn_2layer_incoming` | 0.2883 ± 0.0297 | 0.3047 ± 0.0132 |
| `graphsage_2layer_incoming` | 0.3250 ± 0.0756 | 0.3472 ± 0.0713 |
| `gat_2layer_incoming` | 0.2871 ± 0.0380 | 0.3276 ± 0.0371 |
| `graphsage_2layer_outgoing` | 0.4174 ± 0.0164 | 0.4326 ± 0.0244 |
| `graphsage_2layer_both` | 0.4235 ± 0.0365 | 0.4441 ± 0.0289 |
| `graphsage_1layer_incoming` | 0.3335 ± 0.0113 | 0.4216 ± 0.0060 |
| `graphsage_3layer_incoming` | 0.3517 ± 0.0227 | 0.4020 ± 0.0137 |

## 2. E6: Hybrid Gated Model & Ablations (Elliptic)

| Variant | AP (Mean ± Std) | F1 (Mean ± Std) | Mean Gates |
|---|---|---|---|
| `hybrid_full` | 0.5248 ± 0.0533 | 0.5191 ± 0.0439 | `[0.7176, 0.1693, 0.113]` |
| `hybrid_no_graph` | 0.4770 ± 0.0439 | 0.4809 ± 0.0598 | `[0.6373, 0.3627]` |
| `hybrid_static_no_temporal` | 0.5246 ± 0.0499 | 0.5280 ± 0.0316 | `[0.8222, 0.1778]` |
| `hybrid_no_skip` | 0.4746 ± 0.0792 | 0.4519 ± 0.0899 | `[0.5161, 0.4839]` |
| `hybrid_fixed_gating` | 0.4366 ± 0.0207 | 0.4220 ± 0.0353 | `[0.3333, 0.3333, 0.3333]` |

## 3. E12: Elliptic++ Transaction Transfer (182 Features)

| Model | AP (Mean ± Std) | F1 (Mean ± Std) |
|---|---|---|
| `logistic_regression` | 0.2167 ± 0.0000 | 0.3623 ± 0.0000 |
| `random_forest` | 0.6615 ± 0.0030 | 0.7112 ± 0.0071 |
| `xgboost` | 0.6823 ± 0.0000 | 0.7139 ± 0.0000 |

## 4. Pre-Registered Hypothesis Decisions (PROTOCOL.md)

- **H1 (Graph > Tabular):** **Negative / Refuted (tabular XGBoost/RF matches or exceeds static GNNs)** (Best static GNN `graphsage_2layer_both` AP=0.4235 vs Phase 2 XGBoost AP=0.6728).
- **H2 (Temporal/Hybrid > Static GNN):** **Negative / Not Supported under Amendment A2 (beats static GNN on 4/4 windows; beats no-temporal ablation outside 1-std on 0/4 windows)** (`hybrid_full` AP=0.5248, best hybrid `hybrid_full` AP=0.5248).
