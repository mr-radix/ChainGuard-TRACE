# Chapter 2: Background and Problem Context

## 2.1 Bitcoin UTXO Graph Structure
Unlike account-based ledgers, Bitcoin uses an **Unspent Transaction Output (UTXO)** model: each transaction consumes prior outputs (`inputs`) and creates new outputs (`outputs`). In transaction-graph benchmarks like Elliptic, transactions are nodes and directed UTXO flows between transactions are edges.

## 2.2 Why Temporal Shift & Label Sparsity Break Naive Models
| Challenge | Benchmark Observation | Impact on Naive Classifiers |
|---|---|---|
| **Severe Class Imbalance** | Elliptic positive rate is `2.23%` overall (`5.69%` on labeled test `40..49`) | Accuracy is misleading (>94% trivial); requires Average Precision (AP / PR-AUC) |
| **Positive-Unlabeled Sparsity** | `77.15%` of Elliptic nodes (`157,205 / 203,769`) are labeled `unknown` | Treating `unknown` as `licit` corrupts calibration and inflates false negatives |
| **Non-Stationary Regimes** | Elliptic collapses at step 43 (`0.8870` -> `0.0387`) | Random/k-fold CV hides regime collapse; chronological splits are mandatory |
| **Heuristic Ambiguity** | Common-input clustering breaks under CoinJoin, PayJoin, custodial batching | Structural heuristics cannot establish common ownership or intent |

*Evidence: `docs/CLAIMS.md`, `experiments/phase2_baselines/manifest.json`, commit `c0c80de`*
