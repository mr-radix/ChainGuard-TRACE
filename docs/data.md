# Data, Provenance, and Leakage Caveats

Raw datasets are not redistributed in this repository. Evaluation uses official external files verified by SHA-256 in [configs/data/dataset_manifest.json](../configs/data/dataset_manifest.json) and [docs/data/MANIFEST.md](data/MANIFEST.md).

## Datasets Used

| Dataset | Scale | Time Span | Licence | Repository Status |
|---|---|---|---|---|
| **Elliptic** | 203,769 transactions, 234,355 edges, 165 features, 49 steps | 2016-01 to 2017-10 | CC BY-NC-ND 4.0 | Indexed `txId`s in Benchmark Explorer; raw feature vectors withheld (`D-28`) |
| **Elliptic++ (Txs)** | 203,769 transactions, 234,355 edges, 182 features | 2016–2017 (blocks 391,200–487,975) | Unverified | Private research only; excluded from public web serving (`D-27`) |
| **Elliptic++ (Actors)** | 1,268,260 rows, 822,942 unique addresses, 55 features | 2016–2017 (49 steps) | Unverified | Private research only; excluded from public web serving (`D-27`) |
| **BitcoinHeist** | 2,916,697 rows, 2,631,095 unique addresses | 2011–2018 | CC BY 4.0 | Retired research-only (`D-1`); Engine W decayed to base rate |

## Label Semantics and Unknowns

- **Elliptic:** `4,545` illicit (`2.23%`), `42,019` licit (`20.62%`), and `157,205` unknown (`77.15%`).
- **Unknowns Policy:** Unknown/unlabeled nodes (`-1` / `unknown`) are **never** treated as licit during training, calibration, or evaluation.
- **Graph Integrity ([E0_DATA_AUDIT.md](data/E0_DATA_AUDIT.md)):** `0` duplicate `txId`s, `0` missing edge endpoints, `0` self-loops, `0` cross-step edges, and `0.000000e+00` max difference across the `165` shared features between Elliptic and Elliptic++.

## Known Leakage and Truncation Caveats

1. **Feature-Level Temporal Leakage (`D-26`):** Elliptic's local features include address-level aggregates computed at a single future reference time (block `575,059`). Chronological splits (`1..34` train, `35..39` val, `40..49` test) prevent row leakage, not upstream feature-construction leakage.
2. **Multi-Step Address Overlap:** In Elliptic++ Actors, `61,487` unique addresses appear across multiple time steps. Actor evaluation (`E13`) therefore uses an address-disjoint temporal split (`AP 0.2693`).
3. **1-Hop Neighborhood Truncation:** Elliptic provides 1-hop same-step edges only; full multi-hop Bitcoin UTXO history is truncated.
4. **Historical Era:** Data spans 2016–2017 (mostly pre-SegWit) and does not represent modern Bitcoin transaction patterns.

## Obtaining Data and Verifying Hashes

1. Download the official archives from Kaggle (Elliptic) and UCI (BitcoinHeist) as listed in [DATA_LICENSES.md](../DATA_LICENSES.md).
2. Place files under `Dataset/` (git-ignored).
3. Run `.venv/bin/python scripts/run_e0_data_audit.py` to verify SHA-256 hashes against `configs/data/dataset_manifest.json`.
