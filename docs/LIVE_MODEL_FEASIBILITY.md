# Track L0: Live Model Feasibility Spike

**Date:** 2026-12-11  
**Status:** Read-only spike complete — **STOPPED awaiting owner Go / No-Go decision** (`Decision D-24`).  
**Constraint:** No live-model training or serving may start until the owner approves this spike and freezes a dated `PROTOCOL.md` amendment with the pre-registered gates.

---

## 1. Identifier Mapping Audit (Dataset Files & Official Docs)

| Dataset | Identifier Column(s) | Maps to Real On-Chain Identifiers? | Evidence Observed |
|---|---|---|---|
| **Elliptic** (`Dataset/Elliptic/elliptic_txs_features.csv`) | `txId` (e.g. `230425980`, `5530458`) | **No / UNVERIFIED** | Integer IDs, not 64-char hex Bitcoin `txid`s. Features are 165 anonymized proprietary columns (`93` local + `72` aggregated). Official Elliptic paper (Weber et al., 2019, `arXiv:1908.02591`) does not publish a `txId -> txid` mapping. |
| **Elliptic++ Transactions** (`Dataset/Elliptic++ Dataset/txs_features.csv`) | `txId` (203,769 rows) | **No / UNVERIFIED** | Same 203,769 integer `txId`s as Elliptic (`docs/data/E0_DATA_AUDIT.md`), plus 17 interpretable tx features (`total_BTC`, `fees`, `size`, `num_input_addresses`, etc.) and `AddrTx_edgelist.csv` / `TxAddr_edgelist.csv` linking real input/output addresses to integer `txId`s. No official hex `txid` column is provided. |
| **Elliptic++ Actors / Wallets** (`Dataset/Elliptic++ Dataset/wallets_features.csv`, `wallets_classes.csv`) | `address` (822,942 unique addresses; 1,268,260 rows) | **Yes (Addresses + Block Heights)** | Real Base58Check Bitcoin addresses (e.g. `111112TykSw72ztDN2WJger4cynzWYC5w`) with real block heights (`first_block_appeared_in` min `391200`, `last_block_appeared_in` max `487975`, spanning ~2016–2017) and `55` interpretable wallet features. Labels: `14,266` illicit (`1`), `251,088` licit (`2`), `557,588` unknown (`3`). |
| **BitcoinHeist** (`Dataset/Bitcoin Heist Ransomware Address/BitcoinHeistData.csv`) | `address` (2,631,095 unique addresses) | **Yes (Addresses + Year/Day)** | Real Base58Check Bitcoin addresses (`111K8kZAEnJg245r2cM6y9zgJGHZtJPy6`, etc.) with `year`/`day` (2011–2018), `41,413` ransomware rows (`20,849` unique addresses), and `2,875,284` `white` rows (unlabeled, **not** verified licit). |

**Key Finding:**
- **Elliptic / Elliptic++ `txId`s** cannot be directly looked up on-chain from the official dataset files (**UNVERIFIED / ABSENT** in dataset & Weber et al. 2019).
  - *Third-party mapping note (`Decision D-26`):* A third-party public mapping from Elliptic `txId`s to real Bitcoin tx hashes (~99.5%) is reported by the DFRWS USA 2026 paper *"The Enemy of Reproducibility is Opacity"* (`https://dfrws.org/wp-content/uploads/2026/04/DFRWS_USA_2026_Camera_Ready_Paper_65.pdf`). Treat it as a derivative of Elliptic (`CC BY-NC-ND 4.0`), **do not redistribute**, licence **UNVERIFIED**; the authors' dataset builder is **GPL-3**, **do not copy its code**.
  - *Feature-level leakage & era caveats (`Decision D-26`):* The same paper reports that Elliptic local features include address-level aggregates computed at one future reference time (block `575,059`) and that train/test splits share addresses. Furthermore, Elliptic data spans `2016-01` to `2017-10` (mostly pre-SegWit).
- **Elliptic++ `wallets_features.csv`** *does* contain **822,942 real Bitcoin addresses** with real block heights (`391,200`–`487,975`), **however** those observations are from **2016–2017 (~9 years old in 2026)** and Elliptic++ has no verified repository licence (`Decision D-27`: private research use only). Transaction patterns, fee markets (SegWit, Taproot, RBF, Ordinals), and wallet software have shifted dramatically since 2017.

---

## 2. Raw Chain Data Acquisition & Cost Implications

If training/serving a Live Model on real Bitcoin identifiers:

| Option | State / Storage | Compute & Latency | Cost & Licensing Notes |
|---|---|---|---|
| **Own Bitcoin Core (`txindex=1`) + Electrs / Esplora** | ~650–700 GB (Bitcoin blocks + chainstate) + ~150–300 GB (Electrs/Esplora RocksDB index) = **~850–1,000 GB NVMe SSD** | Initial sync + indexing: 2–5 days on 4+ cores / 16 GB RAM. Local queries: <5 ms. | Zero per-query API cost; requires dedicated VPS/host with >=1 TB NVMe. Open-source MIT/Apache software. |
| **Public Esplora REST Provider (e.g. Blockstream / Mempool.space)** | 0 GB local chain state | 100–500 ms/req; subject to strict public rate limits (typically ~1–10 req/s or IP throttling). | **Unsuitable for bulk training** (fetching 1-2 hop neighborhoods for 100k+ addresses would require millions of API calls and violate public rate limits). Suitable only for rate-limited **live inference** (`Live On-Chain Check`) with strict hop/pagination caps and caching. |
| **Bulk Historical Dumps (e.g. BigQuery Bitcoin public dataset / Academic UTXO dumps)** | Offline Parquet/CSV extract (10–100 GB for targeted time windows) | Batch SQL/Python extraction; zero live serving capability. | BigQuery free tier (1 TB/month scan) may cover targeted historical windows; requires separate Esplora/node for live serving, creating train/serve parity risk unless the exact same extractor consumes normalized JSON/UTXO schemas. |

---

## 3. Alternative / Supplemental Labeled Sources (Real Identifiers)

Because Elliptic++ addresses are from 2016–2017 and Elliptic `txId`s are anonymized, any live model that claims relevance to **recent** on-chain activity requires recent labeled sources:

1. **US Treasury OFAC SDN Digital Currency List** (official public sanctions list):
   - *Labeling quality:* High-precision positive labels for specifically sanctioned addresses; **not** a complete sample of illicit activity.
   - *Negative class:* **Positive-Unlabeled (PU)** — addresses not on OFAC are **unlabeled**, NEVER "licit" or "safe".
   - *Licence:* US Government public domain work.
2. **Ransomwhere (ransomwhe.re) / Published Ransomware Trackers**:
   - *Labeling quality:* Crowd-sourced + curated ransomware payment addresses with timestamps/amounts; medium-to-high precision for reported families, severe under-reporting bias.
   - *Negative class:* PU only (unlabeled != licit).
   - *Licence:* Must verify dataset terms at build time before any inclusion.
3. **Elliptic++ `wallets_classes.csv` (2016–2017)**:
   - *Labeling quality:* Provider-annotated (`14,266` illicit, `251,088` licit, `557,588` unknown).
   - *Limitation:* 2016–2017 distribution only; **cannot** justify an active validated horizon in 2026 without recent validation periods.

**Defensible Claims under PU / Historical Sources:**
- Only **ranking / investigative lead priority** relative to the labeled positive class within the validated time window, never "licit/safe" classification and never ground-truth attribution.

---

## 4. Live Feature Extractor Specification (Point-in-Time Correct at Time $T$)

One versioned Python module (`src/chainguard_trace/live/features.py`) will be used for **both** training and serving, consuming a normalized `ChainSnapshot` (block height / timestamp $T$, target tx/address, and bounded 1–2 hop neighborhood fetched with `block_height <= T` or `confirmed_time <= T`).

**Strict Invariant:** Features must **never** read transactions, spends, or balances occurring after $T$. Missing/truncated neighborhood fields must remain `NaN` (with explicit completeness flags) — **never** filled with zeros.

| Family | Feature Name | Definition | Availability Time | Leakage Note |
|---|---|---|---|---|
| **Tx Structure** | `tx_in_count`, `tx_out_count` | Number of inputs and outputs in target tx | At tx confirmation $T$ | No future spend info used |
| **Tx Structure** | `tx_total_in_sats`, `tx_total_out_sats`, `tx_fee_sats`, `tx_fee_rate_sat_vb` | Sum of input/output values, fee, fee per vByte | At tx confirmation $T$ | Inputs' values come from prior creation txs ($\le T$) |
| **Tx Structure** | `tx_script_types` (p2pkh/p2sh/p2wpkh/p2wsh/p2tr counts) | Output/input scriptPubKey type distribution | At tx confirmation $T$ | Static tx bytes |
| **Tx Structure** | `tx_utxo_age_min_blocks`, `tx_utxo_age_median_blocks` | $T - \text{created\_block}$ of spent inputs | At tx confirmation $T$ | Strictly backward-looking |
| **Tx Structure** | `tx_rbf_signaled`, `tx_locktime_nonzero` | BIP-125 sequence `< 0xfffffffe`, `nLockTime > 0` | At tx confirmation $T$ | Static tx bytes |
| **Address Stats** | `addr_age_blocks` | $T - \text{first\_seen\_block}(\le T)$ | Up to $T$ | Must ignore any txs after $T$ |
| **Address Stats** | `addr_tx_in_count_T`, `addr_tx_out_count_T` | Count of receiving/spending txs $\le T$ | Up to $T$ | Filter `tx.block_height <= T` |
| **Address Stats** | `addr_balance_sats_T`, `addr_in_out_ratio_T` | Unspent balance at $T$; total received / total sent $\le T$ | Up to $T$ | Do **not** use current unspent status from $>T$ |
| **Address Stats** | `addr_burstiness_cv` | Coeff. of variation of inter-tx block gaps $\le T$ | Up to $T$ | Bounded to last $K$ txs $\le T$ |
| **1–2 Hop Neighborhood** | `nbr_1hop_in_deg`, `nbr_1hop_out_deg`, `nbr_1hop_mean_val_sats` | Bounded 1-hop counterparty tx/address aggregates ($\le T$, cap $M=50$ neighbors) | Up to $T$ | Hard cap $M$; never expand $>T$ |
| **1–2 Hop Neighborhood** | `nbr_2hop_tx_count_capped` | Bounded 2-hop tx count ($\le T$, cap $M_2=200$) | Up to $T$ | Hard cap $M_2$ |
| **Data Quality** | `dq_neighborhood_completeness` | Fraction of target's txs/neighbors fetched within caps | At fetch time | Explicit quality signal; triggers abstention if `< 0.80` |
| **Data Quality** | `dq_truncated` | Boolean (`1` if any pagination/hop cap was hit) | At fetch time | Passed to `AbstentionPolicy` |
| **Data Quality** | `dq_missing_fraction` | Fraction of `NaN` feature cells | At extraction | Triggers `insufficient_evidence` if `> max_missing_fraction` |

---

## 5. Proposed Pre-Registered Validation Gates (For Owner Approval)

Before enabling any live experimental score in the UI:

1. **Chronological Split on Real Timestamps:** Strict `train < validation < test` on real block timestamps/heights, plus >=3 rolling-origin windows.
2. **Minimum Ranking Performance:** Lower bound of the **time-block bootstrap 95% CI** of Average Precision (AP / PR-AUC) on the final test window must exceed **`3.0x` the test base rate** (proposed; prevents Engine W-style near-base-rate serving).
3. **Calibration:** Validation-fitted calibrator must achieve **Test ECE <= 0.05**.
4. **Operating Point & Workload:** Must meet declared **Precision >= 0.50** at **Recall >= 0.25** (or declared **Alerts per 1,000 <= 20**) on the final test window.
5. **Rolling-Window Stability:** No single rolling window may collapse below **`2.0x` its window base rate**; per-period metrics must be reported.
6. **Seeds & Labeling:** Minimum **5 seeds** (`[42..46]`) for stochastic models; **unknown/unlabeled identifiers are NEVER counted as licit** in metrics or calibration.
7. **Validated-Horizon Rule:** Live scores are shown **ONLY within $N = 12$ weeks** after the end of the training/validation window AND **only while the drift/period monitor is healthy** (`FeatureDriftDetector` and `ScoreDriftDetector` below threshold). Beyond $N$ weeks or on drift alert, the system returns **`model_stale`** and **no score**.

---

## 6. Go / No-Go Recommendation, Effort & Risks

- **Recommendation:** **CONDITIONAL GO (Two-Stage) — NO-GO on 2016–2017 Elliptic++ Live Serving Alone.**
  - Using 2016–2017 Elliptic++ address data alone **will fail** the 12-week validated-horizon gate in 2026 (it is ~9 years stale) and cannot ethically or scientifically produce live 2026 scores.
  - **Path A (Recommended if recent labels are available):** Approve Track L1/L2 *only* if we pair the point-in-time feature extractor with a **recent** labeled source (e.g. OFAC SDN + Ransomwhere with explicit PU evaluation and a local/archived Bitcoin index for training), and accept that **if gates fail, the Live Model stays disabled** and its failure is published honestly in Model Lab.
  - **Path B (Simpler / Lower Risk):** Defer Track L1/L2 training for now; ship the Live On-Chain Check with **on-chain facts + Pattern Status (validated heuristics) + Public Source Matches (OFAC)** and display `"Experimental live model: not enabled (no recent validated training corpus)"`.
- **Effort Estimate (if Path A approved):** ~3–5 engineering days (feature extractor + parity tests + training/calibration/abstention pipeline + Esplora/node snapshot builder), assuming a bulk/local source for training data is available without hitting public Esplora rate limits.
- **Key Risks:**
  1. Positive-unlabeled (PU) bias: OFAC/ransomware lists are tiny, biased subsets of illicit activity; calibration on PU data can misestimate true prevalence.
  2. Public Esplora rate limits during 1–2 hop expansion (`dq_truncated=1` triggering frequent abstention).
  3. Temporal shift / adversarial adaptation invalidating historical patterns rapidly.
