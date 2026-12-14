# Chapter 3: Data, Provenance, and Leakage Caveats

## 3.1 Dataset Overview & Provenance

| Dataset | Scale | Time Span | Licence | Serving Status |
|---|---|---|---|---|
| **Elliptic** | 203,769 txs, 234,355 edges, 49 steps | 2016-01 to 2017-10 (mostly pre-SegWit) | CC BY-NC-ND 4.0 | Indexed `txId`s only; no raw feature vectors exposed (`D-28`) |
| **Elliptic++ (Txs)** | 203,769 txs, 234,355 edges, 182 features | 2016–2017 (blocks 391,200–487,975) | UNVERIFIED | Excluded from public web serving (`D-27`) |
| **Elliptic++ (Actors)** | 1,268,260 rows (822,942 unique addresses, 55 features) | 2016–2017 (49 steps) | UNVERIFIED | Private research only (`E13`); excluded from public serving (`D-27`) |
| **BitcoinHeist** | 2,916,697 rows (2,631,095 unique addresses) | 2011–2018 | CC BY 4.0 | Retired research-only (`D-1`); Engine W decayed to base rate |

## 3.2 Label & Unknown Class Distribution (`E0` Audit)

| Dataset | Illicit / Positive | Licit / Negative | Unknown / Unlabeled | Missing Cells |
|---|---|---|---|---|
| **Elliptic (Txs)** | 4,545 (`2.23%`) | 42,019 (`20.62%`) | 157,205 (`77.15%`) | 0 |
| **Elliptic++ (Txs)** | 4,545 (`2.23%`) | 42,019 (`20.62%`) | 157,205 (`77.15%`) | 16,405 (in 17 new cols) |
| **Elliptic++ (Actors)** | 28,601 (`2.26%`) | 338,871 (`26.72%`) | 900,788 (`71.03%`) | 0 |
| **BitcoinHeist** | 41,413 (`1.42%`, 20,849 addrs) | 2,875,284 (`98.58%` `white`) | 0 (PU-labeled) | 0 |

- **Unknown Labels Policy:** Unlabeled/unknown nodes (`77.15%` of Elliptic) are **never** treated as licit during training or metric evaluation.
- **Graph Integrity (`E0`):** `0` duplicate `txId`s, `0` missing edge endpoints, `0` self-loops, `0` cross-step edges (1-hop same-step graph structure), and `0.000000e+00` max absolute difference across the `165` shared features between Elliptic and Elliptic++.
- **Multi-Step Address Overlap (`E0`):** `61,487` unique addresses in Elliptic++ Actors appear in `>1` time step, requiring an **address-disjoint temporal split** (`E13`).

## 3.3 Before vs. After Preprocessing & Leakage Remediation

| Benchmark / Experiment | Before (Pre-`849b901` / Legacy) | After (Clean-`HEAD` Manifests) | Root Cause of Change |
|---|---|---|---|
| **E13 Actor XGBoost (Elliptic++)** | `0.3358` | **`0.2693`** | Fixed median-imputation leakage (`preserve_nan=True`) + strict address-disjoint split |
| **E2 Logistic Regression (Native)** | `0.2103` | **`0.2086`** (`F1 0.3604`) | Strict train-only scaling & `preserve_nan=True` preprocessing (`7493c99`) |
| **E6 Hybrid Gated (Graph + Temporal)** | `0.4671` (prior draft) | **`0.5248 ± 0.0533`** | Phase 3 clean-HEAD rerun (`0/4` rolling windows outside 1-std; H2 Not Supported) |
| **Engine W (BitcoinHeist)** | In-sample CV optimistic | **`0.0318` PR-AUC** (vs `0.0256` base rate) | Chronological 2016–2017 held-out split revealed >96% false-alarm share; retired |

## 3.4 DFRWS USA 2026 Feature-Level Leakage Caveat (`Decision D-26`)
Per Safar et al. (DFRWS USA 2026), Elliptic local features include address-level aggregates computed at one future reference time (block `575,059`), and train/test splits share addresses. The dataset also spans `2016-01` to `2017-10` (mostly pre-SegWit). Because of these two constraints, **every Elliptic evaluation is reported as a chronological split with feature-level leakage caveats**.

## 3.5 SHA-256 Verified Dataset Checksums (`12/12` Local Files)
All `12` dataset files under `Dataset/` are verified against `configs/data/dataset_manifest.json` (`A2_dataset_sha256.txt`), including `elliptic_txs_features.csv` (`689,683,771` bytes), `elliptic_txs_classes.csv`, `elliptic_txs_edgelist.csv`, all `9` Elliptic++ CSVs, and `BitcoinHeistData.csv` (`235,882,597` bytes). Raw datasets are git-ignored and never redistributed.

*Evidence: `A2_dataset_sha256.txt`, `docs/data/MANIFEST.md`, `docs/data/E0_DATA_AUDIT.md`, `docs/CLAIMS.md`, `docs/LIVE_MODEL_FEASIBILITY.md`, commit `c0c80de`*
