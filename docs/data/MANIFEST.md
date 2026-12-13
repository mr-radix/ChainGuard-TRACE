# Dataset Manifest

> **Note:** Datasets are git-ignored under `Dataset/`. Checksums below were verified locally on 2026-12-10.

## 1. Elliptic Data Set

- **Source URL:** https://www.kaggle.com/datasets/ellipticco/elliptic-data-set
- **Terms / Licence:** UNVERIFIED, to be filled (research-only per `docs/DECISIONS.md` Decision D-10).
- **Scale:** 203,769 transaction nodes, 234,355 directed edges, 49 discrete time steps (166 feature columns + `txId`, `time_step`).
  - Labelled: 4,545 illicit (`1`), 42,019 licit (`2`), 157,205 unknown.

| File | Size (Bytes) | Rows (incl. header) | SHA-256 |
|---|---|---|---|
| `Dataset/Elliptic/elliptic_txs_features.csv` | 689,683,771 | 203,769 (no header) | `fd7f83573443c9e302e371d3f110e3b6224160f5d1ed8a287757936127800ff0` |
| `Dataset/Elliptic/elliptic_txs_classes.csv` | 3,305,144 | 203,770 | `93e2e7b2405c735ba752bf6ba06b947561deddd1f5a8fc91e46f6a4c0e439493` |
| `Dataset/Elliptic/elliptic_txs_edgelist.csv` | 4,470,584 | 234,356 | `a35053ba68a98e4382cae2ba65b9d9e36b23b6439e02dff084971b1b72a5156e` |

## 2. BitcoinHeist Ransomware Address Dataset

- **Source URL:** https://archive.ics.uci.edu/dataset/526/bitcoinheistransomwareaddressdataset
- **Terms / Licence:** UNVERIFIED, to be filled (research-only per `docs/DECISIONS.md` Decision D-10).
- **Scale:** 2,916,697 address-day rows (2,631,095 unique addresses; 41,413 ransomware rows across 20,849 unique addresses; 2,875,284 `white`).

| File | Size (Bytes) | Rows (incl. header) | SHA-256 |
|---|---|---|---|
| `Dataset/Bitcoin Heist Ransomware Address/BitcoinHeistData.csv` | 235,882,597 | 2,916,698 | `8ecc3744e444f35534a1bcabedc7a3b405fb5bbf41a752e51ee9a57987b8c438` |

## 3. Elliptic++ Dataset

- **Status:** **LOCAL** (verified on 2026-12-10; full SHA-256 manifest in `configs/data/dataset_manifest.json` and audit in `docs/data/E0_DATA_AUDIT.md`)
- **Directory:** `Dataset/Elliptic++ Dataset/` (git-ignored)
- **Source URL:** https://github.com/git-disl/EllipticPlusPlus
- **Terms / Licence:** Academic research release (non-commercial, research-only per `docs/DECISIONS.md` Decision D-10; raw data is never redistributed in git).

## 4. Repository License Alignment

- `LICENSE` (`Non-Commercial Personal & Educational Use License`) and `README.md` are aligned; no contradictory MIT claims remain.
