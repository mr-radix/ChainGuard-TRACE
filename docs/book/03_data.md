# Chapter 3: Data, Provenance, and Leakage Caveats

| Dataset | Scale | Time Span | Licence | Serving Status |
|---|---|---|---|---|
| **Elliptic** | 203,769 txs, 234,355 edges, 49 steps | 2016-01 to 2017-10 (mostly pre-SegWit) | CC BY-NC-ND 4.0 | Indexed `txId`s only; no raw feature vectors exposed (`D-28`) |
| **Elliptic++** | 203,769 txs (182 feats), 822,942 addresses | 2016–2017 (blocks 391,200–487,975) | UNVERIFIED | Excluded from public web serving (`D-27`) |
| **BitcoinHeist** | 2,916,697 rows (2,631,095 addresses) | 2011–2018 | CC BY 4.0 | Retired research-only (`D-1`) |

**DFRWS 2026 Feature-Level Leakage Caveat (`D-26`):** Elliptic local features include address-level aggregates computed at block `575,059`, and train/test splits share addresses. All Elliptic results are **chronological splits with feature-level leakage caveats**.

*Evidence: `A2_dataset_sha256.txt`, `docs/data/MANIFEST.md`, `docs/LIVE_MODEL_FEASIBILITY.md`, commit `fe53629`*
