# UPDATE.md — ChainGuard Product Transformation Specification

> **Purpose:** Master implementation plan for turning the current ChainGuard repository into a secure, commercially operable SaaS product.
> **Status of this file:** Planning document only. Nothing described here has been implemented by this document.
> **Audit date:** 2026-10-10
> **Audited ref:** `main` @ `12c9104` ("Update README.md"); `feature/multi-chain-serving` @ `b4cacf2` was diffed against `main`.

---

## 0. Document Control

### 0.1 Baseline: what "v1.2.0" actually refers to

The request named ChainGuard **v1.2.0**. The repository contains **no tag, release, or version string equal to 1.2.0**.

| Evidence | Value |
|---|---|
| Git tags on `origin` | none |
| Branches on `origin` | `main`, `feature/multi-chain-serving` |
| `src/__init__.py` → `__version__` | `1.0.0` |
| `GET /health` response (`src/model_serving.py`) | `"version": "1.0.0"` |
| `deployment/website/package.json` → `version` | `1.0.0` |

**Decision for this document:** the baseline was initially drafted against `main` HEAD (`12c9104`), but has been re-baselined on 2026-10-12 against actual `main` HEAD (`d6cbe4f`) plus working-tree changes snapshot on branch `snapshot/pre-p0-02`. Whoever owns the project should either tag it (so "v1.2.0" has a definition) or correct the version references. This is task `P0-13`.

### 0.2 Evidence legend

Every claim in this document carries one of these tags, either inline or by section convention.

| Tag | Meaning |
|---|---|
| **[V]** | **Verified** by reading the code/config in the repository. A file (and usually line) reference is given. |
| **[I]** | **Inferred** from verified evidence, but not directly observed. The reasoning is stated. |
| **[R]** | **Recommendation** — a proposed design or requirement, not a description of existing behavior. |
| **[U]** | **Unknown** — could not be determined from the repository. Needs owner input or investigation. |

### 0.3 Limits of this audit (read before trusting any conclusion)

- **Tests executed (re-baselined 2026-10-12) [V]:** Unlike initial audit conditions where PyTorch was believed missing, the environment contains Python 3.14/3.12, PyTorch, XGBoost, and Scikit-Learn. The existing test suite was executed against the baseline code: 23 passed, 0 failed, 0 skipped.
- **Runtime behavior observed [V]:** The model server deployed on Render (`https://chainguard-model-server.onrender.com/health`) was actively probed via HTTP GET; it returned HTTP 200 `{"status": "healthy", "service": "ChainGuard Model Serving REST API", "version": "1.0.0"}` with server header `BaseHTTP/0.6 Python/3.14.3`, confirming the unhardened demo is live on the public internet.
- **Model artifacts were not deserialized:** They are pickle-based (see V-18); only filenames, sizes, and `model_registry.json` metadata were inspected.
- **Datasets ARE present locally (re-baselined 2026-10-12) [V]:** `Dataset/Bitcoin Heist Ransomware Address/BitcoinHeistData.csv` (235 MB) and `Dataset/Elliptic/` (689 MB) exist in the local workspace directory.
- **`notebooks/crypto_intel_pipeline.ipynb` (≈600 KB) was not reviewed in depth.**
- **Git history:** Full history re-inspected; actual `main` HEAD is `d6cbe4f`. A branch snapshot `snapshot/pre-p0-02` captures all dirty working tree modifications prior to task P0-02.
- A regex scan of tracked text files for secrets/keys found nothing. This is a limited check, not a clean bill of health.

---

## 1. Read First — Findings That Change the Plan

These seven findings reshape the scope of everything that follows. They are verified unless tagged otherwise.

### R1. ChainGuard contains no smart-contract analysis — at all [V]

The request describes a smart-contract security product (Solidity, reentrancy, compilation, static analysis, AI-assisted audit). The repository is something different: a **cryptocurrency wallet/transaction threat-scoring** project built around two public research datasets (BitcoinHeist ransomware addresses; Elliptic illicit-transaction graph).

- A case-insensitive search for `solidity`, `slither`, `reentran`, and `smart contract` across Python, JS, HTML, and Markdown returns only marketing strings in `deployment/website/src/index.html` (lines 98, 404, 437) and a mapping-table cell in `docs/MULTI_CHAIN_ARCHITECTURE.md`. **There is no compiler integration, parser, detector, or contract-level analysis of any kind.**
- There is **no LLM / generative-AI integration**. "AI" in the repo means classical ML (XGBoost, scikit-learn, a small PyTorch GraphSAGE).
- There are **no blockchain RPC/indexer integrations**. The code never fetches on-chain data; the UI links out to public block explorers only.

**Consequence:** Sections D (items 1–13) and I of this plan describe a **new engine** (called **Engine C**), not an upgrade of existing code. The existing code is **Engine W** (wallet/transaction risk).

### R2. The license forbids the thing this plan is for [V]

`LICENSE` is a "Non-Commercial Personal & Educational Use License". It prohibits "commercial purposes… paid services, hosting as a paid service, or integration into commercial products" without written permission from the copyright holder. Meanwhile `README.md`'s project-structure block labels the license "Official MIT Open Source License" — a direct contradiction with the badge, the License section, and the LICENSE file.

- Operating ChainGuard as a paid SaaS is **not permitted by the current license** unless the copyright holder grants permission or relicenses. This is a **hard gate on commercialization**, not a documentation nit. (This is a product observation, not legal advice; the owner should consult counsel.)
- **[U]** Whether the BitcoinHeist and Elliptic datasets, and models trained on them, may be used commercially. Dataset terms were not available in the repo. Must be verified before any paid use of Engine W.

### R3. The risk API fabricates parts of its output [V]

`POST /predict/risk` (`src/model_serving.py`) presents itself as a multi-model forensic assessment. In fact:

- It **hardcodes five 5-character address fragments** (`13AM4`, `111K8`, `12t9Y`, `132F2`, `14E15`), matches them as **substrings** of the submitted address, and if any matches, forces the risk score to ≥ 0.948 and the label to "Locky Ransomware" (lines ≈281, 290–296).
- `gnn_score` and `anomaly_score` are **computed from the final risk number** (`computed_risk * 0.92`, `min(0.98, computed_risk * 1.05)`, or constants 0.02/0.05; lines ≈336–337). **No GraphSAGE or Isolation Forest inference occurs.** Selecting "PyTorch GraphSAGE GNN" or "Isolation Forest" in the UI only changes a display string (lines ≈325–330).
- `confidence` is a formula of the score (`0.92 + 0.07·score`, or a constant `0.998` for negatives; line ≈349). It is not a measured or calibrated quantity.
- "Threat family" labels for ETH, USDT, SOL, XMR, XRP (e.g., "Solana Wallet Drainer Pattern") are assigned by a score threshold on a model trained **only** on Bitcoin features. No model exists for those chains.

This directly contradicts the README's own claim of producing reports "without making unverified identity claims." For a product whose value proposition is trustworthy security evidence, this is the **single most serious defect**.

### R4. The dashboard silently simulates results [V]

`deployment/website/src/app.js`: if the API call fails for any reason, the UI calls `simulateThreatAssessment()` (a client-side re-implementation of the same fabricated logic, with different tier thresholds) and renders it as a normal result. The only disclosure is a small status label reading "REST API: Demo Evaluation Engine". The "graph visualizer" is a **fixed illustration** (hardcoded nodes labeled "Peel Hop 1", "Mixing Pool", etc.) that does not depict the address being scanned.

### R5. There is no SaaS substrate [V]

No database, no user model, no authentication or authorization, no tenancy, no job queue, no object storage, no billing, no notifications, no admin tooling, no structured logging, no metrics, no CI (`.github/` does not exist), no migrations. State is: model files on disk, and nothing else.

### R6. "Production" model artifacts are weak and unreproducible [V + I]

- `serve_models.py:19` caps training to `min(sample_size, 500)`, silently overriding the CLI default of 15,000.
- `RansomwareModelSuite.train_and_benchmark` evaluates on the **training set** when no test set is given (`ransomware_model.py:200`: `test_df = train_df`). `RansomwareClassifier.fit` also evaluates in-sample by default.
- The GNN spectrum trains for **2 epochs**, hidden size 16, on a random ≤500-node sample (`serve_models.py:33–36`).
- Data loaders **fall back to randomly generated synthetic data** when dataset files are missing (`data_loading.py:98–99`). Re-running the export (including `deployment/deploy.sh` "Pass 3") without datasets would overwrite artifacts with models trained on noise, with only a console notice.
- **[I]** The committed `model_registry.json` metrics (e.g., XGBoost precision 0.875, recall 1.0) are consistent with roughly 7 positive examples evaluated in-sample on ≤500 rows. Notebook (`notebooks/crypto_intel_pipeline.ipynb`) and visualizations (`visualizations/*.png`) come from a separate ~15,000-row training run (203 positives) evaluated on training data with zero holdout; they do not describe the served 500-row artifacts and are not held-out evaluation results. They are **not evidence of generalization** and must never be cited as accuracy.
- **[V]** Scaler experiment on 5,000 real BitcoinHeist rows (P0-03 evidence via `scripts/verify_scaler_effect.py`) confirmed that legacy models have very weak discrimination: LogisticRegression achieves ROC-AUC = 0.5826 and Deep MLP achieves ROC-AUC = 0.6103. The 500 legacy training rows represent only 10% (500/5000) of the evaluation sample and only 7 of the 68 positives; thus, this evaluation is primarily out-of-sample for models trained on just 7 positive instances. Scaling prevents numerical saturation to 0.0, but does not make the legacy models performant or valid.
- `.pkl` checkpoints and `checkpoints/` referenced by the README are not in the repo, and the registry records no training-data hash, code SHA, or library versions.
- **[V]** Full held-out evaluation under `docs/EVAL_PROTOCOL_engine_w.md` (P0-04, 2,916,697 address-day rows, 20,849 positive addresses; `docs/EVAL_REPORT_engine_w.md` and `docs/MODEL_CARD_engine_w.md`) provides the empirical ground truth:
  - **Forward Temporal Holdout (2016–2017 Test, prevalence $\pi = 0.0256$)**: Complex models achieve negligible lift over simple baselines. Best candidate `xgboost` reaches PR-AUC **0.0318** (95% CI: `[0.0311, 0.0325]`, 1.24x lift), `random_forest` reaches **0.0314** (1.22x lift), and `deep_mlp` reaches **0.0272** (1.06x lift), compared to single-feature heuristic `rule_income` at **0.0287** (1.12x lift). At operational decision thresholds, **over 96% of flagged address-day records are false alarms** (e.g. Random Forest at validated $\tau^* = 0.37$: Precision 3.36%, Recall 82.22%, False-Alarm Share 96.64%; XGBoost at validated $\tau^* = 0.74$: Precision 3.01%, Recall 7.96%, False-Alarm Share 96.99%). Confidence intervals reflect evaluation sampling uncertainty only.
  - **Threshold Transfer Breakdown**: Static decision thresholds tuned on historical data (2015 validation) break down when transferred forward: XGBoost's validation threshold ($\tau^* = 0.74$) reduces test recall to **7.96%** with false-alarm share of **96.99%** ($F_1 = 0.0437$), performing **strictly worse than the trivial 'flag everything' rule ($F_1 = 0.0500$)**. With retrospective test oracle threshold knowledge ($\tau_{\text{oracle}} = 0.56$), XGBoost achieves recall 58.03%, precision 3.65%, false-alarm share 96.35% ($F_1 = 0.0686$).
  - **Grouped CV vs Temporal Reality**: In 5-Fold Stratified Group K-Fold (prevalence 0.0142), models achieve PR-AUCs of **~0.122** (8.6x lift) and ROC-AUCs of **~0.83**. However, this cross-sectional pooling overstates performance by exploiting contemporaneous cashout patterns from known campaigns. When evaluated forward in time against unobserved campaigns, performance drops to the 0.0318 floor.
  - **Year-over-Year Prevalence and Lift (2016 vs 2017)**: Test PR-AUC is unnormalized and bounded below by prevalence. 2016 test cohort has 372,784 address-day rows, 15,478 positive rows (14,062 positive addresses), base rate 4.152%. 2017 test cohort has 366,665 address-day rows, 3,475 positive rows (3,328 positive addresses), base rate 0.948% (a 77.2% decline in prevalence). When evaluated as lift over each cohort's respective base rate ($\text{Lift} = \text{PR-AUC} / \pi$), model discrimination is consistent: `rule_income` achieves 1.12x in both years; `random_forest` achieves 1.21x (2016) vs 1.25x (2017); `xgboost` achieves 1.26x (2016) vs 1.17x (2017); `deep_mlp` achieves 1.09x (2016) vs 1.04x (2017). Lower raw PR-AUC in 2017 is mathematically driven by the 77.2% reduction in prevalence, rather than algorithmic degradation. Heuristic features invert across eras (e.g. `rule_looped` temporal ROC-AUC is 0.4772 because benign addresses loop almost 2x more than ransomware in 2016–2017). Engine W is strictly research-only and cannot support autonomous detection or production alerting.

### R7. Documentation describes things that do not exist [V]

`notes.md:60` references an "Investigator Dashboard (Streamlit)" — none exists. README/notes describe "enterprise-grade", "court-ready forensic evidence", and `docs/MULTI_CHAIN_ARCHITECTURE.md` describes "Graph Topology Transfer Learning" applying the Elliptic GNN to ETH/SOL/XRP — no such code path exists (the GNN is loaded by the registry but **never invoked** by `InferenceEngine`).

---

## 2. Product Direction Decision (D-1) & Owner Decisions Record (2026-10-16)

On **2026-10-16**, the repository owner formally recorded the following binding product, licensing, and dataset decisions based on the empirical evaluation evidence from P0-04 (`docs/EVAL_REPORT_engine_w.md`):

> **Official Owner Decisions (Recorded Verbatim, 2026-10-16)**:
> - **D-1**: **Option B**. Contract security analysis (Engine C) is the product. Engine W (wallet risk) stays in the repo as a research benchmark only: not served, not marketed, not part of any commercial offering.
> - **D-2**: The LICENSE file stays unchanged for now. Resolving commercial licensing is required before any paid launch and is the copyright holder's decision. Do not edit LICENSE.
> - **D-10**: Engine W and the BitcoinHeist/Elliptic datasets stay research-only and non-commercial until the dataset terms are checked.
> 
> *The remaining decisions keep their Appendix B defaults and stay open until their tasks start.*

### Product Scope Consequence (Option B Applied)
Under **Option B**:
1. **Engine C (Smart-Contract Security Analysis SaaS)** is the sole commercial product offering.
2. **Engine W (Wallet Risk)** is retired from production serving and commercial delivery; it remains in the repository strictly as an offline research benchmark. Research code, data loaders, evaluation code, tests, and documentation are preserved.
3. **Tasks Dropped or Replaced**:
   - `P0-05` (Artifact integrity & safe loading for Engine W, Medium / 2 pts): **DROPPED by D-1 Option B**.
   - `P0-06` (Interim hardening of legacy demo, Medium / 2 pts): **DROPPED by D-1 Option B** and replaced with **"retire the demo"**: take down the deployed demo and the website demo from the deliverable (owner suspends Render service; repo consolidation in P0-08 decommissions demo serving).
   - `P2-09` (Engine W v2 real signals end-to-end, Extra Large / 8 pts): **DROPPED by D-1 Option B**.
4. **Immediate Priorities**:
   - `P0-13`: Documentation truth pass (align README, notes, and architecture docs with Option B and honest findings).
   - `P0-08`: Repository consolidation (remove duplicate `deployment/model` tree, lock dependencies, merge compose, decommission demo).
   - `spikes/engine_c`: Feasibility spike for containerized contract analysis worker.
   - Platform foundation: `P0-07` → `P0-14` (Postgres queue) → `P0-11` → `P0-12`.

### 2.1 Engine W Strategic Decision Input (D-1 / D-10 Findings from P0-04 Evaluation)

With the completion of P0-04 (`docs/EVAL_REPORT_engine_w.md`, `docs/MODEL_CARD_engine_w.md`), the empirical capability and limitations of Engine W are now formally established across 2,916,697 address-day rows and 20,849 positive addresses. This evidence provides concrete ground truth for decisions **D-1** (Product Scope) and **D-10** (Dataset Licensing):

#### 1. Empirical Ground Truth Summary
- **Forward Temporal Reality (2016–2017 Test, prevalence 2.56%)**:
  - Complex ML models provide negligible marginal advantage over simple rules: `xgboost` PR-AUC is **0.0318** (1.24x lift), `random_forest` is **0.0314** (1.22x lift), and `deep_mlp` is **0.0272** (1.06x lift), compared to single-feature heuristic `rule_income` at **0.0287** (1.12x lift). The absolute advantage of XGBoost over a 1-line income heuristic is just **+0.0031 PR-AUC**.
  - **Over 96% False Alarm Rate**: At operational decision thresholds, more than 96 of every 100 alerts are false alarms (e.g. Random Forest at validated $\tau^* = 0.37$: Precision 3.36%, Recall 82.22%, False-Alarm Share 96.64%; XGBoost at validated $\tau^* = 0.74$: Precision 3.01%, Recall 7.96%, False-Alarm Share 96.99%). Confidence intervals reflect evaluation sampling uncertainty only.
- **Operational Threshold-Transfer Breakdown**:
  - Decision thresholds selected on historical data (2015 validation) break down when transferred forward: XGBoost's validated threshold ($\tau^* = 0.74$) reduces test recall to **7.96%** with false-alarm share of **96.99%** ($F_1 = 0.0437$), which is **strictly worse than a trivial 'flag everything' benchmark ($F_1 = 0.0500$)**. Static thresholds cannot be operationalized. Retrospective test oracle threshold ($\tau_{\text{oracle}} = 0.56$) yields Precision 3.65%, Recall 58.03%, False-Alarm Share 96.35% ($F_1 = 0.0686$).
- **Year-over-Year Prevalence and Lift (2016 vs 2017)**:
  - 2016 Post-Purge: 372,784 address-day rows, 15,478 positive rows (14,062 positive addresses), base rate $\pi = 0.041520$ (4.152%).
  - 2017 Post-Purge: 366,665 address-day rows, 3,475 positive rows (3,328 positive addresses), base rate $\pi = 0.009477$ (0.948%).
  - When evaluated as lift over each cohort's respective base rate ($\text{Lift} = \text{PR-AUC} / \pi$), model discrimination is stable across both years: `rule_income` achieves 1.12x in both years; `random_forest` achieves 1.21x (2016) vs 1.25x (2017); `xgboost` achieves 1.26x (2016) vs 1.17x (2017); `deep_mlp` achieves 1.09x (2016) vs 1.04x (2017). Lower raw PR-AUC in 2017 is mathematically driven by the 77.2% reduction in prevalence, rather than algorithmic degradation.
  - Cross-validation metrics (PR-AUC ~0.122, ROC-AUC ~0.83) are an artifact of contemporaneous campaign pooling across 2011–2017 that do not hold forward in time.
- **Leave-Family-Out Degradation**:
  - When tested on unseen malware strains, complex models struggle to outperform basic income thresholds (e.g. Cerber PR-AUC 0.0196 for XGBoost vs 0.0222 for `rule_income`).
- **Feature Space Ceiling**:
  - Tabular 24h summary scalars (`income`, `count`, `looped`, `weight`, `length`, `neighbors`) contain **zero temporal graph topology, zero multi-hop peel-chain tracking, and zero live blockchain lookups**. No algorithm can extract missing structural signal from 6 daily scalar counts.

#### 2. Legal & Commercial Licensing Reality (D-10)
- The BitcoinHeist dataset licensing terms and commercial use rights for trained model artifacts remain **unresolved (D-10)**. Operating Engine W as a paid commercial service carries unquantified legal and intellectual property exposure.

#### 3. Strategic Assessment for Product Scope (D-1)
1. **Engine W cannot support a standalone commercial product in its current form**: Deploying Engine W as a paid AML compliance or autonomous ransomware detector would expose customers to unmanageable false positive volumes (thousands of false alerts daily) and catastrophic recall drops on newer transaction patterns.
2. **If Option A is retained (One platform, two engines)**: Engine W must be strictly scoped as an **experimental research/benchmarking module** (`status='research_only'`). It must carry prominent disclaimers and must NOT be used for autonomous transaction blocking or regulatory SAR generation.
3. **If Option B is chosen (Contract security only / Retire Engine W)**: Retiring Engine W eliminates significant upcoming engineering overhead:
   - **Tasks eliminated**: `P0-05` (Artifact integrity & safe loading for Engine W, Medium), `P0-06` (Interim hardening of legacy demo, Medium), and `P2-09` (Engine W v2 real signals end-to-end, Extra Large).
   - **Risk eliminated**: Eliminates D-10 legal ambiguity, removes reliance on legacy pickle models, and focuses 100% of product, platform, and security engineering resources onto **Engine C (Smart-Contract Security SaaS)**.
4. **If Option C is chosen (Wallet risk only)**: Requires an immediate commitment to **P2-09 (Engine W v2, Extra Large)** to build a true on-chain pipeline with live node ingestion, graph neural networks, and commercial compliance data feeds. The current tabular codebase cannot serve as an enterprise foundation.

---

## A. Executive Summary

### A.1 Current state of ChainGuard (as of `12c9104`)

ChainGuard is a Python research prototype with a demo web page:

- **What is real:** feature engineering for BitcoinHeist-style address records; an XGBoost/sklearn model spectrum and a small PyTorch GraphSAGE trainer; graph utilities (union-find clustering, BFS tracing, peel-chain / fan-in / fan-out heuristics); an Isolation Forest wrapper; a deterministic weighted risk-fusion function (`src/risk_scoring.py`, with unit tests that were read but not executed in this audit); Docker/Compose/Render deployment files.
- **What is partially real:** a stdlib HTTP server exposing `/health`, `/models`, `/predict/ransomware`, `/predict/risk`. The first uses a real tabular model but with broken feature plumbing (V-05, V-06, V-07). The second is largely fabricated (R3).
- **What is not real:** multi-chain threat detection beyond Bitcoin, GNN/anomaly/graph signals in the API, forensic evidence, any smart-contract analysis, and everything SaaS-related.

### A.2 Product vision and target customers [R]

**Vision:** a blockchain security platform where engineering and security teams submit code (or deployed addresses), receive **evidence-backed, honestly-scored findings**, triage and fix them inside their existing workflow (GitHub PRs), and monitor change over time — with transparent limits and no inflated assurances.

| Segment | Need | Fit with this plan |
|---|---|---|
| Smart-contract dev teams / protocols | Pre-audit scanning, PR checks, regression gating | Primary (Engine C) |
| Independent auditors / security consultancies | Faster triage, report generation, tool aggregation | Primary (Engine C, reports, triage) |
| Compliance / risk analysts (exchanges, fintechs) | Wallet screening | Secondary, **conditional** on Engine W being validated and dataset licensing resolved |

Unsupported positioning to remove now: "enterprise-grade", "court-ready", "forensic evidence", and any implication that a score proves wrongdoing or safety.

### A.3 Major limitations of the current implementation

1. Wrong product category relative to the request (R1).
2. Fabricated outputs and silent simulation (R3, R4) — a trust-destroying defect for a security vendor.
3. License prohibits paid hosting (R2).
4. Models are tiny, in-sample-evaluated, unreproducible (R6); several inference-path bugs (V-05–V-07).
5. No authentication, tenancy, persistence, jobs, billing, observability, CI (R5).
6. Public unauthenticated API with `CORS: *`, single-threaded server, pickle-loaded artifacts (V-16–V-18).
7. Two divergent copies of the code and artifacts (V-23, V-24).

### A.4 Proposed future state and expected business value [R]

| Layer | Future state | Business value |
|---|---|---|
| Trust | Every output traceable to real evidence; confidence separate from severity; prohibited-claims policy | Credibility is the product; avoids reputational/legal exposure from false assurances |
| Engine C | Sandboxed multi-tool contract analysis (compile + static + optional dynamic) with guardrailed AI triage | Core revenue driver for dev teams and auditors |
| Engine W | Honest, scoped Bitcoin ransomware-address scoring with model cards and calibration | Retains existing assets; optional second product line |
| SaaS core | Auth, orgs/RBAC, strict tenant isolation, quotas, billing, audit log, admin | Makes the product sellable and operable |
| Workflow | GitHub App PR checks, history/regression detection, notifications, API/keys | Embeds into customer workflows → retention |
| Operations | CI/CD, observability, backups, runbooks | Lets a small team run it reliably |

The plan deliberately does **not** promise enterprise features (SSO, SOC 2, data residency) before the MVP is trustworthy; those are P3 and conditional.

---

## B. Current Architecture Audit

### B.1 Technology stack [V]

| Layer | Technology | Where |
|---|---|---|
| Language/runtime | Python (README: 3.9+; Docker image `python:3.12-slim`) | `requirements.txt`, `deployment/model/Dockerfile` |
| ML / data | pandas, numpy, scikit-learn, xgboost, torch, networkx, joblib | `requirements.txt` (unpinned `>=`), `deployment/model/requirements.txt` (pinned) |
| API server | Python stdlib `http.server.HTTPServer` + `BaseHTTPRequestHandler` | `src/model_serving.py`, `serve_models.py` |
| Frontend | Static HTML + CSS + vanilla JS; canvas animation | `deployment/website/src/{index.html (622 lines), styles.css, app.js}` |
| Frontend hosting | Node 18 `http-server` in Docker; Render static site | `deployment/website/Dockerfile`, `package.json`, `render.yaml` |
| Containers / deploy | Docker, two Compose files (root and `deployment/`), Render blueprint, `deployment/deploy.sh` | repo root, `deployment/` |
| Tests | pytest (Python only) | `tests/`, `deployment/model/tests/` |
| Database / queue / cache / storage | **none** | — |
| CI/CD | **none** (no `.github/`) | — |

### B.2 What is actually wired (data flow) [V]

```
Browser (index.html + app.js)
   │  POST /predict/risk   (manual inputs: address, chain, income, loop, count;
   │                        length=10, weight=0.5, neighbors=8 are hardcoded in JS)
   ▼
ServingAPIHandler (stdlib, single-threaded, no auth, CORS *)
   ├─ validate_crypto_address()           regex only, no checksum
   ├─ InferenceEngine.predict_ransomware  → ONE sklearn/xgboost tabular model (BTC features)
   ├─ hand-written arithmetic + hardcoded address substrings → "risk", "family", "confidence"
   ├─ fabricated gnn_score / anomaly_score derived from that risk
   └─ RiskAssessment.evaluate_entity()    deterministic weighted fusion (real code, fake inputs)

NOT called from the API or UI at all:
   src/graph_analysis.py   src/anomaly_detection.py   src/multichain_pipeline.py
   src/models/elliptic_gnn.py (inference)   RansomwareClassifier family head
   ModelRegistry.gnn_models (loaded, never invoked)
```

On API failure the browser substitutes `simulateThreatAssessment()` (V-21).

### B.3 Module-by-module status [V unless noted]

| Module | Purpose | Wired to API/UI? | Status | Notes |
|---|---|---|---|---|
| `src/features.py` | BitcoinHeist feature engineering; address behavior profile | Partly (`bitcoinheist_features` only) | Works by reading | `temporal_day` uses batch-relative `min_year` (train/serve skew, unused by model cols) |
| `src/models/ransomware_model.py` | Dual-head XGBoost; 5-model spectrum; export | Partly (artifacts only) | Works, evaluation invalid | In-sample evaluation (V-08, V-09); family head not served |
| `src/models/elliptic_gnn.py` | GraphSAGE/GCN/MLP/ResSAGE, temporal split, TorchScript export | **No** | Training code plausible; temporal split correct as written | TorchScript traced on a 10-node dummy graph — **[U]** whether it generalizes to arbitrary graph sizes |
| `src/graph_analysis.py` | Union-find clustering, BFS tracing, peel/fan detectors | **No** | Unit-tested on toy data | Scale problems (V-14); BTC-only semantics |
| `src/anomaly_detection.py` | Isolation Forest, LOF, z-score drift | **No** | Minimal tests | Scores min-max normalized **per batch**, so a score is not comparable across calls |
| `src/risk_scoring.py` | Weighted fusion, tiers, evidence strings | Yes (fed fabricated inputs) | Deterministic, tested by reading | Weights (0.35/0.35/0.15/0.15) and tier cutoffs are **uncalibrated** [U] basis |
| `src/multichain_pipeline.py` | Normalize UTXO/account data, merge, entity resolution | **No** | Partly synthetic | Uses salted `hash()` (V-13); BitcoinHeist "transactions" are fabricated rows |
| `src/data_loading.py` | Dataset loaders + synthetic fallback | Via training/export | Dangerous fallback | V-10 |
| `src/model_serving.py` | Registry, inference, validator, HTTP handler | — | Mixed | V-01–V-07, V-16–V-20 |
| `train.py`, `serve_models.py` | CLIs | — | `.pkl`/`checkpoints/` outputs gitignored | Sample cap bug (V-08) |
| `src/phases/phase_03_eda.py` | EDA helper | No | Not reviewed in depth | |

### B.4 Persistence [V]

None. "Persistence" is files: `exported_models/*.joblib|.pt|.ptc` and `model_registry.json`. Datasets live outside git (`Dataset/`, ignored). No user data, scan results, or history exist or are stored.

### B.5 Authentication and authorization [V]

None. The CORS preflight advertises an `Authorization` header (`model_serving.py` ≈ lines 209–217) but nothing reads it.

### B.6 Smart-contract analysis pipeline [V]

None (R1).

### B.7 AI integrations [V]

No LLM/provider integration. Classical ML only.

### B.8 Blockchain integrations [V]

None at runtime. `getExplorerUrl()` in `app.js` and link tables in `index.html` point to mempool.space, Etherscan, litecoinspace.org, Solscan, xmrchain.net, XRPScan as plain hyperlinks.

### B.9 Existing APIs and external services [V]

| Method | Path | Behavior | Verdict |
|---|---|---|---|
| GET | `/health`, `/` | Returns `status: healthy`, version `1.0.0` | Liveness only; no dependency checks |
| GET | `/models` | Lists loaded model keys | Leaks internal artifact names; unauthenticated |
| POST | `/predict/ransomware` | Real tabular model, wrong feature plumbing | Fix (V-05–V-07) |
| POST | `/predict/risk` | Largely fabricated | Rewrite (R3) |
| OPTIONS | any | Allows `*` origin | Replace |

External services at runtime: none, except the frontend's **hardcoded production URL** `https://chainguard-model-server.onrender.com` (`app.js:9`).

### B.10 Testing and deployment infrastructure [V]

- 7 test modules in `tests/` (anomaly, data loading, features, graph, model serving, models, risk scoring). Several skip when datasets are absent. Ransomware model tests assert only `>= 0.0`. No test exercises the `/predict/risk` happy path, security behaviors, or the frontend. `npm test` points at `test_website.js`, which does not exist.
- `deployment/model/tests/` is a **diverged copy** that lacks the address-validation tests.
- `deployment/deploy.sh` is a manual 5-pass script; it prints "100% Pytest test suite passed" after pytest returns 0.
- Deployment: Docker Compose (root and `deployment/`), Render blueprint. Containers run as root.

### B.11 Verified Findings Register

Severity is the auditor's judgement of impact **if the system were operated as a public paid service** (Critical > High > Medium > Low > Info).

#### Integrity and correctness

| ID | Sev | Finding | Evidence & Current Code Location | Status vs Tree |
|---|---|---|---|---|
| V-01 | Critical | Hardcoded "known ransomware" substring list forces score ≥ 0.948 and label "Locky Ransomware" | `src/model_serving.py:387, 396–402` | **CLOSED (P0-02)** |
| V-02 | Critical | `gnn_score`/`anomaly_score` derived from the risk number; model choice only changes a label; no GNN/IF inference in the API | `src/model_serving.py:431–443` | **CLOSED (P0-02)** |
| V-03 | High | `confidence` is a formula/constant, not a measurement | `src/model_serving.py:455` | **CLOSED (P0-02)** |
| V-04 | High | Per-chain "threat family" labels for chains with no model | `src/model_serving.py:402–426` | **CLOSED (P0-02)** |
| V-05 | High | UI/API send `loop`; model feature is `looped` → model always sees `looped=0`; `length/weight/neighbors` are hardcoded in JS; `year/day` absent | `src/model_serving.py:384` vs `predict_ransomware`; `deployment/website/src/app.js:147` | **CLOSED (P0-03)** (Contract enforces `looped`; UI collects all 6 features; `loop` alias deprecated with warning; strict validation on 6 features) |
| V-06 | High | Scaler is loaded (`scaler.joblib`) but never applied; LogisticRegression and MLP were trained on scaled data → tiers `small`(LR)/`deep` produce invalid scores | `src/model_serving.py:43, 90–120` | **CLOSED (P0-03)** (Explicit manifest `MODEL_REQUIRES_SCALE` applied to LR and MLP; missing scaler or dimension mismatch fails cleanly; verified on real BitcoinHeist data) |
| V-07 | Medium | Tier selection is a substring match over `os.listdir` order; default key `xgboost_large` may not exist (absent in `deployment/model/exported_models`) → arbitrary first model | `src/model_serving.py:102–110` | **CLOSED (P0-03)** (`TIER_MAP` & `TIER_ALIASES` provide deterministic model mapping; legacy tiers emit deprecations; missing model returns structured HTTP 503 `model_unavailable` without fallback) |
| V-08 | High | Export trains on ≤500 rows (CLI default 15,000 silently capped); benchmark `test_df = train_df`; GNN 2 epochs, hidden 16 | `serve_models.py:19, 33–36`; `src/models/ransomware_model.py:200` | **PARTIALLY CLOSED (P0-04)** (Pipeline in `src/training/` is fixed: 500 cap removed, models trained and evaluated on the full 2,916,697-row dataset with zero test subsampling: 1,468,876 train / 360,648 val / 739,449 test rows on temporal split; 5-fold cross-validation on all 2,916,697 rows. However, served model artifacts in `exported_models/` and `deployment/model/exported_models/` remain legacy 500-row models labeled `model_status: legacy_unvalidated`. In-sample / fabricated figures remain present across repo at: `exported_models/model_registry.json:2-58`, `deployment/model/exported_models/model_registry.json:2-58`, `README.md:14-25`, `notes.md:165, 275`, `docs/MULTI_CHAIN_ARCHITECTURE.md:60, 109, 115, 121`, `notebooks/crypto_intel_pipeline.ipynb` [cells 4, 8, 12], `visualizations/01_bitcoinheist_distribution.png` through `05_confusion_matrix.png`, `brag-output/brag-plan.md:18, 95, 109`, and `brag-output/composition-brief.md:24, 57`. Fully closing requires P0-05/P0-06 model retirement and P0-02 doc rewrite) |
| V-09 | High | `RansomwareClassifier.fit` evaluates on the training data by default; no address-grouped or temporal holdout for the tabular task | `src/models/ransomware_model.py:59–66` | **CLOSED (P0-04)** (Held-out address-grouped evaluation implemented and executed across all 20,849 positive addresses: 5-Fold Stratified Group K-Fold partitioned by address, and Forward Temporal Holdout with address purging [9,668 overlapping training addresses purged from test]; 1,000 cluster bootstrap iterations; reported in `docs/EVAL_REPORT_engine_w.md`) |
| V-10 | High | Loaders silently substitute random synthetic data when files are missing; export/`deploy.sh` can overwrite artifacts with noise-trained models | `src/data_loading.py:98–99`, `src/models/elliptic_gnn.py:133–146` | **CLOSED (P0-04)** (Silent synthetic fallback blocked in production and training data loaders via `allow_synthetic=False` default; raises `FileNotFoundError` if real dataset is absent; export refuses to overwrite tracked artifacts without explicit `--force-overwrite`; verified in root and `deployment/model`) |
| V-11 | Medium | `elliptic_graphsage.pt` is a state-dict stored as a "model" in the registry; registry GNNs never used; TorchScript traced on dummy 10-node graph | `src/model_serving.py:55–65`, `src/models/elliptic_gnn.py:214–232` | **CONFIRMED** |
| V-12 | Medium | Graph, anomaly, multichain modules are not reachable from any API or UI path | `src/model_serving.py:15, 23, 490` (graph partially imported to generate fake transactions; `anomaly_detection.py` and `multichain_pipeline.py` remain unwired) | **CHANGED** |
| V-13 | Medium | `hash()` (process-salted) used for synthetic sink addresses and entity ids → nondeterministic; contradicts `notes.md` ("deterministic") | `src/multichain_pipeline.py:23, 90` | **CONFIRMED** |
| V-14 | Medium | Recursive `find` without union-by-rank (recursion-depth risk); BFS uses `list.pop(0)` and per-path lists with no visited set (combinatorial growth); `iterrows` graph build | `src/graph_analysis.py:13–25, 57, 95` | **CONFIRMED** |
| V-15 | Low | Tier thresholds differ: backend 0.25/0.50/0.75 vs client simulation 0.20/0.45/0.75 | `src/risk_scoring.py:5–7` vs `deployment/website/src/app.js:208–211` | **CONFIRMED** |

#### Security

| ID | Sev | Finding | Evidence & Current Code Location | Status vs Tree |
|---|---|---|---|---|
| V-16 | Critical (for SaaS) | No authentication/authorization on any endpoint; `Access-Control-Allow-Origin: *` | `src/model_serving.py:315, 323` | **CONFIRMED** |
| V-17 | High | Single-threaded `HTTPServer`; request body read with no size cap; invalid JSON silently becomes `{}`; non-numeric fields or non-object JSON raise unhandled exceptions | `src/model_serving.py:344–351, 383, 498` | **CONFIRMED** |
| V-18 | High | Artifacts loaded via `joblib.load` / `torch.load` (pickle); every `*.joblib` in the directory is loaded; no checksum/signature. A tampered or substituted artifact means code execution. | `src/model_serving.py:49, 60` | **CONFIRMED** |
| V-19 | Medium | Client renders server strings via `innerHTML`; `blockchain` is not whitelisted server-side and is echoed into `evidence_chain`. | `deployment/website/src/app.js:306, 310`; `src/model_serving.py:483` | **CONFIRMED** |
| V-20 | Medium | Address validation is regex-only (no Base58Check/Bech32/EIP-55 checksum); `T…` (TRC20-style) accepted under ETH; unknown chains fall through to a generic regex | `src/model_serving.py:165–195` | **CONFIRMED** |
| V-21a | Medium | Silent fallback to simulated results on any API failure | `deployment/website/src/app.js:163–172` | **CLOSED (P0-02)** |
| V-21b | Low | Hardcoded production API URL in client source (`https://chainguard-model-server.onrender.com`) | `deployment/website/src/app.js:9` | **CLOSED (P0-02 follow-up)** (configurable via `<meta name="chainguard-api-url">` or `window.CHAIN_GUARD_API_URL`; defaults to `http://localhost:8080`, production URL excised) |
| V-22 | Medium | Containers run as root, no read-only FS, unpinned base image digest; site served with `http-server --cors` | `deployment/model/Dockerfile`, `deployment/website/Dockerfile` | **CONFIRMED** |

#### Delivery and maintainability

| ID | Sev | Finding | Evidence & Current Code Location | Status vs Tree |
|---|---|---|---|---|
| V-23 | High | Root and `deployment/model/` contain **divergent duplicate** copies of `src/`, `tests/`, `serve_models.py`, `exported_models/` | `src/` vs `deployment/model/src/` | **CONFIRMED / CODE PARITY ENFORCED** (Code in `src/` and `tests/` synchronized to 0 diff in P0-03; in P0-04, minimal safety guards added to `deployment/model/src/data_loading.py` and `deployment/model/serve_models.py` to prevent synthetic data training and artifact overwriting in `deploy.sh` Pass 3 as an interim measure until P0-08 consolidates the duplicate trees; research pipeline `src/training/` kept in root) |
| V-24 | Medium | `render.yaml` builds with repo-root context (root unpinned `requirements.txt`, root artifacts); Compose builds with `deployment/model` context (pinned requirements, different artifacts) | `render.yaml`, `docker-compose.yml`, `deployment/docker-compose.yml` | **CONFIRMED** |
| V-25 | Medium | Three-way version split: `deployment/README.md:39–50` documents high pins (`scikit-learn==1.9.0`, `numpy==2.5.2`, `xgboost==3.4.1`, `torch==2.13.0`) matching the host environment where legacy artifacts were serialized; but `deployment/model/requirements.txt` and `deployment/model/Dockerfile` pin `scikit-learn==1.5.2`, `numpy==2.1.3`, `xgboost==2.1.3`, `torch==2.5.1` (matching `.venv` Python 3.12). This discrepancy created the cross-version unpickling warnings and `AttributeError` on `LogisticRegression`. P0-04 training and serving standardize on the container pins (`.venv` Python 3.12 / sklearn 1.5.2) | `deployment/README.md:39–50` vs `deployment/model/requirements.txt` vs `.venv` | **CONFIRMED / DOCUMENTED** |
| V-26 | High | No CI; no linting, typing, dependency, or secret scanning | No `.github/` directory exists | **CONFIRMED** |
| V-27 | Medium | Test weaknesses: dataset-dependent skips; vacuous assertions; no API negative/security tests; none for the frontend | `tests/test_models.py:53`, `tests/` | **CONFIRMED** |
| V-28 | Medium | `.gitignore` excludes `*.pkl`, `checkpoints/`, `data/`, `*.csv` while README documents `checkpoints/`; no data/model provenance | `.gitignore`, `README.md` | **PARTIALLY CLOSED (P0-04)** (Model card published at `docs/MODEL_CARD_engine_w.md`; cryptographic provenance established via `artifacts/eval_full_phase1/manifest.json` and `artifacts/eval_full_phase2/manifest.json` recording dataset SHA-256 [`8ecc3744...`], 5-fold partition array SHA-256 [`7e3e3859...`], starting git commit, and pinned library versions. However, served model artifacts in `exported_models/model_registry.json` and `deployment/model/exported_models/model_registry.json` remain legacy models without cryptographic provenance hashes until P0-05/P0-06, and legacy in-sample claims persist in `README.md:14-25` and `notes.md:165, 275`) |
| V-29 | Medium | Documentation contradictions: MIT vs Non-Commercial; Streamlit dashboard; transfer-learning claim; broken Python badge link | `README.md:204`, `LICENSE`, `notes.md:60`, `docs/` | **CONFIRMED** |
| V-30 | Critical (business) | License prohibits paid hosting/commercial integration; dataset licensing unknown | `LICENSE` | **CONFIRMED** |
| V-31 | Info | No secrets found by regex scan of tracked text (limited) | Regex scan of tracked files | **CONFIRMED** |
| V-32 | Low | Version strings are 1.0.0 everywhere; "v1.2.0" has no referent | `src/__init__.py:1`, `src/model_serving.py:365`, `deployment/website/package.json:3` | **CONFIRMED** |
| V-33 | Info | `feature/multi-chain-serving` removes address validation from the API and adds a **SHA-256-of-address component (25% weight)** to the risk score. Do not merge. | `feature/multi-chain-serving` branch git diff | **CONFIRMED** |
| V-34 | Medium | Library version skew: `exported_models/*.joblib` pickled under newer scikit-learn 1.9.0 where `multi_class` was removed from `LogisticRegression`, whereas runtime environment uses 1.5.2 which accesses `self.multi_class` during `predict_proba`, causing `AttributeError`; temporary shim `multi_class = "auto"` maintains binary sigmoid equivalence. Cross-version parity test (`scripts/compare_cross_version_predictions.py` on 2,000 rows across Host py3.14/sklearn 1.9.0 and .venv py3.12/sklearn 1.5.2) confirmed 0.0 max absolute difference and 0 flipped flags across all 5 models with the shim, but unpickling emits version-skew warnings; models in P0-04 must be trained and saved under the pinned runtime environment | `exported_models/logisticregression.joblib`, `src/model_serving.py:124`, `scripts/compare_cross_version_predictions.py` | **NEW (P0-03)** [V] |
| V-35 | Medium | Promo video assets under `brag-output/` (`brag.mp4`, `brag-plan.md`, `composition-brief.md`) hardcode removed fabricated behavior (forced 94.8% score, "Locky Ransomware", synthetic multi-model fusion) and tracked 104 `node_modules` files; recommend quarantine/removal in P0-08 | `brag-output/` | **NEW (P0-03)** [V] |
| V-36 | Low | Historical charts in `visualizations/*.png` and outputs in `notebooks/crypto_intel_pipeline.ipynb` reflect an in-sample ~15,000-row training run (14,425 TN / 203 TP) and do not describe the served 500-row artifacts; must be labeled "in-sample, different model than served" until replaced in P0-13 | `visualizations/`, `notebooks/crypto_intel_pipeline.ipynb` | **NEW (P0-03)** [V] |

### B.12 Technical debt and architectural risks (summary)

1. **Integrity debt** (V-01–V-04, V-21): must be paid before any user sees the product again.
2. **Model-lifecycle debt** (V-05–V-11, V-28): no reproducible training, evaluation, provenance, or safe loading.
3. **Structure debt** (V-12, V-23–V-25): duplicated trees and divergent builds will cause "works in staging" incidents.
4. **Scale debt** (V-14, V-17): algorithms and server cannot handle realistic load or adversarial input.
5. **Absent platform** (R5): auth, tenancy, jobs, storage, billing, observability must be built, not retrofitted.
6. **Legal/commercial gate** (R2): resolves before spending on billing/marketing.

### B.13 Components worth preserving [R]

| Asset | Why keep | Condition |
|---|---|---|
| `src/risk_scoring.py` (fusion + evidence list shape) | Clean, deterministic, testable; evidence-list pattern is the right idea | Feed only real signals; represent missing signals as `null`, not 0; rename score "model score (uncalibrated)" until calibrated |
| `src/features.py` | Reasonable feature code | Fix the `loop`/`looped` contract; add schema validation |
| `src/models/elliptic_gnn.py` temporal split logic | Correct leakage-avoidance concept | Retrain on full data with proper protocol before serving |
| `src/graph_analysis.py` detectors | Useful heuristics for Engine W | Rewrite for scale (V-14) when wired |
| `tests/` structure | Foundation | Repair (P0-10) |
| Dashboard CSS tokens / palette | Design starting point | UI otherwise rebuilt |
| Docker/Render know-how | Deployment starting point | Consolidate (P0-08) |

---

## C. Existing Features vs. Required Improvements

**Status vocabulary:** *Implemented* (works by reading the code) · *Implemented, unwired* (code exists, nothing calls it) · *Partial* · *Mocked/Fabricated* (output not produced by the claimed mechanism) · *Broken* (defect prevents correct behavior) · *Missing* (no evidence it exists).
**Priority:** P0 foundation/critical · P1 minimum viable SaaS · P2 advanced · P3 enterprise/scale. Task IDs refer to §Roadmap.

| # | Feature | Current Status | Identified Gap | Proposed Improvement | Priority |
|---|---|---|---|---|---|
| 1 | BTC ransomware address classifier (binary) | **Partial/Broken** — real XGBoost/sklearn model served at `/predict/ransomware` (`model_serving.py`, `ransomware_model.py`) | Feature-name mismatch (V-05), scaler unused (V-06), nondeterministic tier choice (V-07), in-sample metrics on ≤500 rows (V-08/09) | Fix inference contract; retrain with grouped/temporal holdout; publish model card and calibration (P0-03, P0-04) | P0 |
| 2 | Ransomware family classifier (11-family head) | **Implemented, unwired** — trained in `RansomwareClassifier`, `.pkl` not in repo | No serving path; artifacts absent; no per-family evaluation | Serve only after per-family evaluation shows it is meaningful; otherwise drop from claims | P2 |
| 3 | Elliptic GraphSAGE illicit-tx GNN | **Implemented, unwired** — `elliptic_gnn.py`; registry loads state-dict but never infers | Tiny 2-epoch artifact; TorchScript traced on dummy graph; needs transaction graph input, which the product never obtains | Retain as research until on-chain ingestion exists; then serve behind a real graph-building pipeline (P2-09) | P2 |
| 4 | Anomaly detection (Isolation Forest, LOF) | **Implemented, unwired** — `anomaly_detection.py` | Batch-relative normalization; no reference population; not called | Fit on a stored reference population; persist model; score absolute values (P2-09) | P2 |
| 5 | Behavioral drift z-score | **Implemented, unwired** | Same | Same | P2 |
| 6 | Fund-flow tracing / peel-chain / fan-in/out | **Implemented, unwired** — `graph_analysis.py`, toy-tested | Scale defects (V-14); no data source; BTC semantics only | Rewrite hot paths; feed from indexer data; return real subgraphs to the UI | P2 |
| 7 | Common-input address clustering | **Implemented, unwired** | Recursion risk; BTC-only heuristic with known false-merge cases (CoinJoin) **[R: domain caveat, to be documented]** | Iterative union-find; CoinJoin guard; document limits | P2 |
| 8 | Composite risk scoring + evidence list | **Implemented** — `risk_scoring.py` | Fed fabricated inputs; weights uncalibrated; 0 used for missing signals | Accept `null` for absent signals; renormalize weights over present signals; label as uncalibrated | P0 |
| 9 | Multi-chain data normalization | **Implemented, unwired** — `multichain_pipeline.py` | Synthetic tx rows for BitcoinHeist; salted `hash()` (V-13) | Replace `hash()` with stable hashing; remove synthetic row generation from any production path | P2 |
| 10 | Risk assessment for ETH/USDT/SOL/XMR/XRP/LTC | **Mocked/Fabricated** (V-04) | No model or data for these chains | Return `422 unsupported_chain` until a validated model exists; remove from UI | P0 |
| 11 | REST API | **Partial** — stdlib server | No auth, size limits, concurrency, validation, versioning (V-16, V-17) | Replace with FastAPI service (P0-07); interim hardening (P0-06) | P0 |
| 12 | Address validation | **Partial** — regex only (V-20) | No checksum validation; chain whitelist missing | Checksum-validating library per chain; strict enum for chain | P0 |
| 13 | Web dashboard | **Mocked in part** — real form → API; fixed illustration graph; silent client-side simulation (V-21) | Not a product UI; no auth, history, projects | Rebuild per §F; delete simulation path (P0-02, P1-09) | P0/P1 |
| 14 | Evidence/Report export | **Partial** — client-side dump of the API JSON (`generateReportJSON`) | No PDF/HTML; no persistence; content is the fabricated payload | Server-side reports from stored results (P1-05) | P1 |
| 15 | Model registry / versioning | **Partial** — directory scan + `model_registry.json` | No hash, data lineage, code SHA, lib versions; duplicate trees (V-23, V-28) | Artifact manifest + model-version table (P0-04/05, §J) | P0 |
| 16 | Training CLI (`train.py`, `serve_models.py --export-only`) | **Implemented, flawed** | Sample cap bug, synthetic fallback, in-sample eval (V-08–V-10) | Make training a reproducible, logged pipeline with explicit data requirements | P0 |
| 17 | **Smart-contract security analysis** | **Missing** (R1) | Entire engine | Engine C (§D1–D5, §I; P1-02/03) | P1 |
| 18 | Solidity compilation & version management | **Missing** | — | solc/Foundry/Hardhat detection in sandbox (P1-02) | P1 |
| 19 | AI-assisted analysis | **Missing** | — | Guardrailed AI triage/explanation behind provider abstraction (P1-10) | P1 |
| 20 | Registration/login/recovery/sessions | **Missing** | — | P0-11 | P0 |
| 21 | Organizations, memberships, RBAC | **Missing** | — | P0-12, P1-06 | P0/P1 |
| 22 | Database & persistence | **Missing** | — | PostgreSQL + migrations (P0-07, P0-14, §J) | P0 |
| 23 | Durable background jobs | **Missing** | Requests execute inline | Queue + workers (P0-14) | P0 |
| 24 | Project/repository management | **Missing** | — | P1-01 | P1 |
| 25 | GitHub integration & PR workflows | **Missing** | — | P2-01 (read access earlier in P1-01) | P2 |
| 26 | Continuous scanning & monitoring | **Missing** | — | P2-03, P2-04 | P2 |
| 27 | Scan history, comparison, regression detection | **Missing** | — | P2-02 | P2 |
| 28 | Notifications, alerts, webhooks | **Missing** | — | P1-12 (email/in-app), P2-07 (Slack/webhooks) | P1/P2 |
| 29 | Developer API & API keys | **Missing** (CORS header mentions `Authorization` only) | — | P1-11 | P1 |
| 30 | Subscriptions, billing, quotas, entitlements | **Missing** | — | P1-07, P1-08 | P1 |
| 31 | Admin tooling & support visibility | **Missing** | — | P1-15 | P1 |
| 32 | Observability (logs/metrics/tracing/errors) | **Missing** — `print()` statements only | — | P1-13 (basic logging earlier in P0-07) | P1 |
| 33 | Audit logging | **Missing** | — | P1-14; enterprise export P3-03 | P1/P3 |
| 34 | CI/CD | **Missing** — manual `deploy.sh` | — | P0-09 | P0 |
| 35 | Containerized deployment | **Partial/divergent** (V-23–V-25) | Two contexts, root containers | P0-08 | P0 |
| 36 | Automated tests | **Partial** (V-27) | Weak, skipped, not run | P0-10 and §K | P0 |
| 37 | Documentation accuracy | **Broken** (V-29) | Claims exceed reality; license contradiction | P0-13 | P0 |

---

## D. Product Requirements

**Conventions.** All requirements are **[R]**. "Engine C" = contract analysis (new). "Engine W" = wallet risk (existing, rehabilitated). Thresholds marked *(starting point)* are proposals for the owner to confirm, not measured facts. "Existing touchpoints" name repo files that change or are replaced.

### D0. Shared Scan abstraction (applies to all of D)

A **Scan** is a durable, tenant-owned job with `scan_type ∈ {contract_analysis, wallet_risk}`, immutable inputs, a pipeline of recorded stages, and immutable results. Results are **Findings** (contract engine) or **Risk Signals** (wallet engine) stored through the same finding schema (`kind`, `severity`, `confidence`, `evidence`). This lets triage, reports, history, notifications, billing, and APIs work for both engines without duplication.

---

### D1. Smart-contract security analysis (Engine C)

- **Purpose:** Accept contract code and return structured, reproducible security findings.
- **Inputs:** (a) GitHub repo + ref via the GitHub App; (b) ZIP upload; (c) pasted single file; (d) deployed address + chain, with verified source fetched from a source-verification service (e.g., Sourcify or an explorer API — **[U]** which provider/licensing; abstract behind an interface).
- **Pipeline stages (each recorded with start/end/status/logs):** intake → validation → fetch/extract → dependency resolution → compile → static analysis → (optional) dynamic validation → AI triage → normalize/dedupe → score → persist → report.
- **Expected behavior:**
  - A failure in one tool never fails the whole scan; it yields a **partial result with an explicit coverage statement** ("14 of 17 contracts analyzed; 3 failed to compile: reasons").
  - Scans are idempotent on `(source_hash, config_hash, tool_versions)` — repeat submissions may be served from cache, and the result says so.
  - Hard limits: max archive size, max files, max total source bytes, max wall-clock per stage, max memory/CPU — all entitlement-driven.
- **Dependencies:** sandboxed workers (§G, §H), object storage, job queue (P0-14), tool images with pinned versions.
- **Implementation considerations:** dependency resolution (`npm install`, `forge install`, git submodules) is the most dangerous stage — it runs project-controlled code. See §H "Untrusted code". Detect framework by files (`foundry.toml`, `hardhat.config.*`, `truffle-config.js`, plain `.sol`).
- **Acceptance criteria:**
  1. Given a curated fixture set of vulnerable/clean projects (§K), every supported detector class produces the expected finding on the vulnerable fixture and none of the expected-clean fixtures produce a High/Critical finding from deterministic detectors.
  2. A project that fails compilation returns `status=partial|failed` with the compiler error surfaced, never an empty "no findings" success.
  3. Killing a worker mid-scan results in automatic retry and a single final result.
  4. A scan never reports "no vulnerabilities" without the coverage statement and the limitations text (§I.4).

### D2. Solidity and supported blockchain analysis

- **Purpose:** Define honestly what is and isn't supported.
- **Expected behavior / scope:**
  - **Tier 1 (build first):** Solidity on EVM chains (Ethereum and EVM-compatible L1/L2s). Compiler versions = those installable via a pinned `solc` manager **and** accepted by the pinned static analyzer; publish a **support matrix** in-app and in docs.
  - **Frameworks:** Foundry, Hardhat, plain-solc projects. Truffle best-effort.
  - **Later / conditional (P3-07):** Vyper, Solana (Rust/Anchor), Move. No UI, marketing, or API enum value for these until a validated analysis path exists.
  - **Wallet engine scope:** Bitcoin only (ransomware-address scoring). The existing chain dropdown (BTC/USDT/ETH/LTC/SOL/XMR/XRP) shrinks to supported chains; others return `422 unsupported_chain`.
- **Dependencies:** D1.
- **Implementation:** a `chains` registry table/config (chain id, name, RPC provider keys, explorer/verification endpoints, supported analysis types). Remove the `unit_map`/family taxonomies from `model_serving.py`.
- **Acceptance:** Submitting an unsupported language/chain returns a typed error naming what is supported; the support matrix page is generated from the same config the API enforces (no drift).

### D3. Static analysis and AI-assisted detection

- **Purpose:** Combine deterministic evidence with AI reasoning without letting AI manufacture findings.
- **Expected behavior:**
  1. **Deterministic first:** run pinned static analyzers (e.g., Slither; optionally others) → raw results.
  2. **Normalize:** map each tool's output to the common finding schema, preserving tool/version/detector id and location.
  3. **AI second pass (optional per plan/org):** (i) *triage* — rank/cluster/mark likely false positives with a written rationale; (ii) *explain* — plain-language impact and remediation in the finding's context; (iii) *hypothesize* — propose **additional** candidate issues (logic/economic) tagged `evidence_tier=E0` ("AI hypothesis, unverified") that need validation or human review.
  4. AI **cannot**: lower the severity of a deterministic finding, delete one, or mark anything `confirmed`. Suppression requires a human action or deterministic evidence.
- **Dependencies:** AI provider abstraction (§G), prompt-injection defenses (§H), evidence schema (D5).
- **Implementation:** AI output must be **schema-validated JSON**; every location it cites (file, line, symbol) is **verified to exist** in the stored source before display; stored with model id, prompt template version, and parameters for reproducibility. Provider failure degrades gracefully: scan completes without AI and says so.
- **Acceptance:** (a) with AI disabled the pipeline still produces complete deterministic results; (b) fabricated file/line references from a mocked AI are rejected by the validator; (c) the prompt-injection corpus (§K) cannot change severities or suppress findings; (d) every AI-originated item is visibly labeled as such.

### D4. Vulnerability severity and confidence scoring

- **Purpose:** Prevent the common failure of conflating "how bad" with "how sure".
- **Two independent axes:**

| Axis | Values | Defined by |
|---|---|---|
| **Severity** (impact if real) | Critical / High / Medium / Low / Informational | A written rubric: impact (funds at risk, permanent loss, protocol insolvency, DoS, griefing) × required attacker capability/preconditions × likelihood. Each detector has a **default** severity; rule overrides require justification and reviewer. |
| **Confidence** (how sure the evidence is) | Low / Medium / High / Confirmed | Derived from the **evidence tier** (below), never from prose tone or an LLM's self-reported certainty. |

- **Evidence tiers:** **E0** AI hypothesis only · **E1** pattern/detector match · **E2** E1 plus a demonstrated code path/data-flow (e.g., externally reachable, no guard) · **E3** reproduced in the sandbox (failing test, fuzz counter-example, fork simulation) · **E4** verified by a named human reviewer.
- **Mapping (starting point):** E0→Low, E1→Medium, E2→High, E3/E4→Confirmed. Deterministic detectors with known high false-positive rates are capped at Medium until validated by benchmark.
- **Presentation rules:** show severity **and** confidence together on every finding; headline counts split by confidence; never roll up to a single "security score" that implies safety. If an aggregate indicator is later offered, its formula must be documented and it must carry the limitations banner.
- **Wallet engine:** the existing 0–1 composite is renamed **"model score (uncalibrated)"** until a calibration study (reliability curve on held-out data) exists; tiers MINIMAL/LOW/MEDIUM/HIGH remain but are described as score bands, not probabilities.
- **Existing touchpoints:** `src/risk_scoring.py` (tier logic), `model_serving.py` (`confidence` fabrication removed), `app.js` (tier thresholds unified by consuming the server's value).
- **Acceptance:** rubric published; every finding stores severity, confidence, evidence tier, and rubric version; unit tests assert the tier→confidence mapping and that AI-only findings can never exceed Low confidence.

### D5. Evidence-backed findings and remediation guidance

- **Finding record (required fields):** `id`, `fingerprint`, `rule_id`, `title`, `severity`, `confidence`, `evidence_tier`, `locations[]` (file, line range, symbol, **commit SHA**, **source hash**), `code_snippet` (copied from the stored source), `trace` (call/data-flow path where available), `provenance` (tool, version, detector, or `ai:model/prompt-version`), `explanation`, `impact` (conditional wording: "if X, an attacker could…"), `remediation`, `references`, `reproduction` (artifact link for E3), `status`, timestamps.
- **Remediation guidance:** curated per-rule remediation text (e.g., checks-effects-interactions / reentrancy guard for reentrancy; role-gating for unprotected state changes; pull-over-push for payment DoS) with a safe code pattern. **AI-generated patches** may be offered only as "suggested, unverified" unless they compile and pass the project's tests (and any generated PoC) in the sandbox, in which case they are labeled "validated against N tests".
- **Prohibited:** findings with no resolvable source location; snippets not matching the stored source; exploitability or loss-amount claims without E3 evidence; copy-pasted generic text with no tie to the code.
- **Acceptance:** schema enforced at the DB and API; a report-generation lint fails the build if any finding lacks a location/snippet or contains banned phrases (§I.4); snippet-vs-source consistency test passes for the whole fixture set.

### D6. Finding triage, assignments, and verification

- **Statuses:** `open` → `triaged` (confirmed real) · `false_positive` · `accepted_risk` · `in_progress` · `fixed_pending_verification` · `verified_fixed` · `reopened` · `wont_fix`.
- **Rules:**
  - Transitions are permission-checked (Viewer: read; Member: comment/assign/triage; Admin/Owner: accept risk, suppress project-wide).
  - `false_positive` and `accepted_risk` require a **reason**; `accepted_risk` and project-level suppressions have an **expiry** and appear in reports.
  - **Verification:** after a fix, a rescan at the new commit auto-moves a finding to `verified_fixed` if its fingerprint is absent **and** the relevant code was analyzed (coverage check), else stays `fixed_pending_verification`. Manual verification records the verifier and an evidence note.
  - Every change is an immutable `finding_events` row (who, when, from→to, note).
  - Assignments: single assignee, optional due date; notification on assignment.
- **Dependencies:** D5 fingerprints, RBAC (§E), notifications (D12).
- **Acceptance:** state machine unit-tested incl. forbidden transitions; viewer cannot mutate; suppressed findings don't vanish from reports; auto-verification does not fire when the file failed to compile in the verifying scan.

### D7. Project and repository management

- **Purpose:** Organize code under a *Project* inside an org.
- **Behavior:** create project from GitHub repo (via App installation), upload, or deployed-address; settings: default branch, include/exclude paths, framework and compiler overrides, analysis profile, scan triggers, notification routing; archive/restore; deletion with retention rules (§J).
- **Repository integration record:** installation id, repo id (not just name — names change), default branch, last sync, permission snapshot.
- **Dependencies:** GitHub App (D8), orgs/RBAC.
- **Acceptance:** a user without membership in the org cannot see, list, or infer the existence of the project (404, not 403); repo rename/transfer does not break the link; revoking the GitHub App installation disables triggers and surfaces a visible "integration broken" state.

### D8. GitHub integrations and pull-request workflows

- **Purpose:** Put results where developers already work.
- **Integration type:** a **GitHub App** (not user PATs) with least-privilege permissions (read repository contents and metadata; write checks; write pull-request comments only if the comment feature is enabled).
- **Behavior:**
  - **Webhooks:** verify `X-Hub-Signature-256`; dedupe by delivery id; acknowledge fast, process via queue.
  - **On PR open/sync:** run a scan for the PR head; compute diff vs the baseline (D10); publish a **Check Run** with annotations and a summary; optional PR comment; optional SARIF upload to GitHub code scanning.
  - **Gating policy (per project):** "fail the check on *new* findings with severity ≥ X and confidence ≥ Y"; baseline/suppression aware.
  - **Fork PRs:** treated as untrusted — no secrets, no AI provider keys in context beyond org policy, read-only tokens, stricter limits.
- **Security:** installation tokens are short-lived and never logged; webhook secrets in a secrets manager; per-installation rate-limit handling.
- **Acceptance:** replayed/forged webhook rejected; PR check status reflects the latest commit only (superseded runs are cancelled); a fork PR cannot exfiltrate secrets (tested with a hostile fixture); GitHub outage degrades to retry with backoff and a visible state.

### D9. Continuous scanning and security monitoring

- **Purpose:** Catch regressions and post-deployment changes without manual action.
- **Behavior:**
  - **Scheduled and push-triggered scans** with debounce, per-project concurrency limit, quota awareness.
  - **Deployed-contract monitoring (P2-04):** watch registered addresses for proxy implementation changes (EIP-1967 `Upgraded` events/slots), ownership/admin role changes, and pause/unpause; on change, re-fetch verified source (if available), re-scan, and alert.
  - **Explicit non-goals:** real-time exploit prevention, mempool defense, and transaction blocking. The product must not imply them.
- **Dependencies:** durable scheduler, RPC integration (§G), notifications.
- **Acceptance:** schedule survives restart and doesn't double-fire across multiple scheduler instances; RPC outage produces a "monitoring degraded" state, not silence; alert dedup prevents storms (test with 1,000 synthetic events).

### D10. Scan history, comparisons, and regression detection

- **Purpose:** Answer "what changed since last time?"
- **Behavior:**
  - **Stable fingerprints** that survive line-number churn: hash of `(rule_id, contract+function symbol, normalized code of the flagged region)`; fall back to file+line only with lower match confidence.
  - **Diff categories:** `new`, `fixed`, `persisting`, `regressed` (fixed earlier, reappeared), `changed severity`.
  - Compare any two scans; default baseline = latest completed scan on the default branch; trend charts over time.
  - **Wallet engine:** history of scores per entity with `model_version` so changes due to model updates are distinguishable from behavior changes.
- **Acceptance:** adding unrelated lines above a flagged function doesn't create a new+fixed pair (tested); renaming a function is reported as new+fixed unless symbol-rename matching is implemented (documented behavior); tool-version upgrades are flagged in the comparison so tool changes aren't blamed on the code.

### D11. PDF, HTML, and JSON security reports

- **Purpose:** Shareable, reproducible artifacts for developers, managers, and auditors.
- **Required contents:** project/commit/source hash; scan config; **tool and model versions**; **coverage statement**; findings (severity+confidence+evidence); triage status; suppressed items; methodology summary; **limitations & non-certification statement** (§I.4); generation timestamp and report hash.
- **Formats:**
  - **JSON:** versioned, published JSON Schema; the canonical machine format. **SARIF** export for code-scanning tools.
  - **HTML:** self-contained, all dynamic content escaped.
  - **PDF:** generated server-side from the HTML.
- **Behavior:** async generation; stored in object storage; expiring, revocable share links; org-level branding limited to name/logo (no ability to remove the limitations statement).
- **Acceptance:** golden-file tests for all three formats; XSS payloads in contract names/comments/finding text render inert; JSON validates against the published schema; PDF opens and contains the limitations section; revoked share link returns 404 immediately.

### D12. Notifications, alerts, and webhooks

- **Channels:** in-app, email (P1); Slack and outbound webhooks (P2).
- **Events:** scan completed/failed, new High+ finding, regression detected, assignment, status change, monitoring alert, quota threshold, billing events (payment failed), security events (new login, API key created).
- **Outbound webhooks:** HMAC-SHA-256 signature with timestamp (replay window), unique event id, retries with exponential backoff, dead-letter + manual replay, per-endpoint delivery log, endpoint URL validated against SSRF rules (§H).
- **Preferences:** per user and per org; digest option; severity thresholds.
- **Acceptance:** webhook consumer can verify signatures with a documented algorithm; an endpoint returning 500 is retried then dead-lettered, not retried forever; a webhook URL pointing to a private/link-local address is rejected; disabled notifications are not sent (tested).

### D13. Developer APIs and API-key management

- **Purpose:** CI/CD and automation access.
- **API:** versioned REST under `/v1`, OpenAPI published, cursor pagination, idempotency keys on POST, RFC 9457-style problem responses, request ids, rate-limit headers.
- **API keys:** org-scoped; `prefix.secret` format; **secret shown once**, stored only as a hash; scopes (e.g., `projects:read`, `scans:write`, `findings:write`, `reports:read`); optional expiry; rotation; `last_used_at`/IP; revocation is immediate; create/revoke generate audit events. Keys never accepted in query strings.
- **Limits:** per-key and per-plan rate limits and quotas (§E).
- **Acceptance:** a key for org A cannot read org B (isolation suite); a revoked key fails within seconds; keys do not appear in logs (tested by logging a request with a key and scanning output); OpenAPI spec is generated from code and checked in CI for breaking changes.

---

## E. Complete SaaS Transformation

All **[R]**. Nothing here exists today (R5).

### E.1 Registration, login, recovery, secure sessions

| Area | Requirement |
|---|---|
| Registration | Email + password and OAuth (GitHub first, since the product is GitHub-centric). Mandatory email verification before any scan. Disposable-domain and abuse throttling. |
| Passwords | Argon2id (parameters tuned and recorded); minimum length over complexity rules; optional breached-password check via a k-anonymity service; never log or echo. |
| MFA | TOTP + one-time recovery codes in P1; WebAuthn/passkeys in P2; org-level "require MFA" in P2. |
| Account recovery | Single-use, hashed, short-expiry tokens; identical response whether or not the email exists (no user enumeration); rate-limited; recovery invalidates all sessions; notification email on password/MFA change. |
| Sessions | Server-validated sessions in `HttpOnly; Secure; SameSite=Lax` (or Strict) cookies; rotation on login/privilege change; absolute + idle timeouts; user-visible session list with revoke; re-authentication for sensitive actions (billing, API keys, member removal, deletion). |
| CSRF | SameSite plus an anti-CSRF token on every cookie-authenticated state-changing request; API-key requests are exempt because they carry no ambient credentials. |
| Account lifecycle | Email change with re-verification; data export; deletion with a defined grace and purge schedule (§J). |
| Abuse controls | Login throttling per account+IP, generic errors, optional CAPTCHA on repeated failure. |

### E.2 Profiles and onboarding

First-run checklist: verify email → create/choose workspace → connect GitHub or upload a sample → run first scan → view first finding → invite teammate. Each step is skippable but tracked; the checklist state persists. Provide a **clearly labeled sample project** (never presented as the user's own data) so an empty account can see a real scan result end-to-end.

### E.3 Personal and organization workspaces

- **One tenancy model:** every user gets a **personal organization** (single member) on signup; "teams" are organizations with more members. This avoids two code paths and makes upgrading personal→team a plan change, not a migration.
- Org has: unique immutable id, mutable slug/name, owner(s), plan, settings (MFA requirement, allowed integrations, data-handling flags such as "disable AI analysis").
- Users can belong to many orgs; an org switcher sets the active tenant in the session, and **every API call is scoped to exactly one org**.

### E.4 Team invitations and role-based access control

| Capability | Owner | Admin | Member | Viewer |
|---|:--:|:--:|:--:|:--:|
| View projects, scans, findings, reports | ✔ | ✔ | ✔ | ✔ |
| Create projects / run scans | ✔ | ✔ | ✔ | — |
| Triage, assign, comment | ✔ | ✔ | ✔ | — |
| Accept risk / project-level suppression | ✔ | ✔ | — | — |
| Manage integrations (GitHub, Slack, webhooks) | ✔ | ✔ | — | — |
| Manage API keys (org-scoped) | ✔ | ✔ | own keys only | — |
| Invite/remove members, change roles | ✔ | ✔ (not Owners) | — | — |
| Billing & plan | ✔ | ✔ (view + payment method) | — | — |
| Delete org, transfer ownership | ✔ | — | — | — |

Rules: invitations are single-use, expiring (e.g., 7 days — *starting point*), bound to an email, role pre-set, revocable; the **last Owner cannot be removed or demoted**; role changes and removals take effect on the **next request** (no stale cached permissions beyond seconds); all membership changes are audit events. Authorization is enforced in one place (a policy layer) and unit-tested as a matrix against every route.

### E.5 Strict multi-tenant data isolation

- `org_id` on every tenant-owned table, included in every unique constraint and primary access index.
- **Defense in depth:** (1) application policy layer scopes every query by the authenticated org; (2) **PostgreSQL Row-Level Security** enforces `org_id = current_setting('app.org_id')` for the application role (set per request/transaction); (3) object-storage keys prefixed by `org_id` with access only via short-lived signed URLs minted after an authorization check; (4) worker payloads carry `org_id` and the worker re-verifies ownership of every object it loads; (5) caches/search indexes keyed by org.
- The application DB role is **not** a superuser and **cannot bypass RLS**; migrations run under a different role.
- Cross-tenant access returns **404** (not 403) to avoid existence leaks.
- **Cross-tenant sharing** is limited to explicit, revocable share links to a *report*, never to underlying scans.
- Verification: an automated suite enumerates **every route from the OpenAPI spec** and attempts each as a user of org B against org A's resource ids (§K).

### E.6 Subscription plans and tiers

Tiers are a proposal. **No prices are specified here**; numeric limits are placeholders for the owner and live in **data (an `entitlements` table), not code**, so they can change without deploys.

| Capability | Free | Pro | Team | Enterprise |
|---|---|---|---|---|
| Intended user | Evaluation, individual devs | Independent developers / small projects | Teams, auditors | Organizations with procurement/security requirements |
| Scans per month | Low *(TBD)* | Moderate *(TBD)* | High *(TBD)* | Negotiated |
| Projects / private repos | Few *(TBD)*, public-source focus | More *(TBD)* | Many *(TBD)* | Custom |
| Seats | 1 | 1–few *(TBD)* | Multiple *(TBD)* | Custom |
| Scan size/duration limits | Small | Medium | Large | Custom |
| History retention | Short *(TBD)* | Longer *(TBD)* | Longest standard *(TBD)* | Configurable |
| AI-assisted analysis | Limited or off | Included (quota) | Included (higher quota) | Included, with BYO-key / opt-out options |
| PR checks & GitHub App | — | ✔ | ✔ | ✔ |
| Continuous monitoring | — | Limited | ✔ | ✔ |
| API access & keys | Read-only/low rate | ✔ | ✔ (higher limits) | ✔ (custom limits) |
| Reports | HTML/JSON | + PDF | + branded sharing | + custom templates |
| Triage workflow / assignments | Basic | ✔ | ✔ | ✔ |
| Audit log | — | — | In-app view | Export/streaming |
| SSO (SAML/OIDC), SCIM | — | — | — | ✔ *(P3, only on demonstrated demand)* |
| Support | Community/docs | Email | Priority email | Contracted SLA *(only when staffed)* |

Not committed anywhere: on-prem, data residency, SOC 2, uptime SLAs. These are evaluated in P3 only when a real contract requires them.

### E.7 Usage quotas, rate limits, and entitlements

- **Entitlements** = resolved capabilities for an org (`scans_per_month`, `max_projects`, `max_seats`, `retention_days`, `max_archive_mb`, `max_scan_seconds`, `ai_tokens_per_month`, feature flags). Resolved from plan + overrides (admin-granted, expiring, audited).
- **Quotas (consumption):** a usage ledger records scans started, compute-seconds, AI tokens, report generations, storage bytes. Quota is **reserved atomically before enqueue** and released if the job is rejected, so concurrent requests cannot overshoot.
- **Rate limits (burst):** token bucket per API key, per user, per IP, and per org on expensive endpoints. A shared low-latency store is justified for this (Redis is introduced in P1 for rate limiting and caching, not for the job queue).
- **Over-limit behavior:** HTTP 429 with `Retry-After` and machine-readable reason; quota exhaustion is a distinct error with an upgrade path; existing data stays readable.
- **Downgrade handling:** if usage exceeds new limits, existing data becomes read-only/exportable; new creation is blocked; nothing is deleted without a notice period.

### E.8 Payment webhooks and subscription lifecycle

- **Provider abstraction** over a hosted checkout/portal provider (decision D-5). Prices/products live in the provider; the app stores only provider ids.
- **Source of truth:** the local `subscriptions` row changes **only** from signature-verified webhook events (never from a client redirect).
- **Webhook handling requirements:** signature + timestamp verification; **idempotency** by provider event id (stored in `billing_events`); out-of-order tolerance (apply by event time/sequence and re-fetch current state when in doubt); fast ack with async processing; raw payload retained for audit; replay tooling for admins.
- **Lifecycle states:** `trialing`, `active`, `past_due` (grace period with banner and notifications; scans continue), `unpaid/suspended` (new scans blocked, data readable), `canceled` (access until period end, then Free), `incomplete`. Dunning emails come from the provider and/or the app.
- **Taxes/invoicing:** delegated to the provider or a merchant-of-record **[U — depends on the operating entity's jurisdiction; owner decision D-5]**.
- **Acceptance:** replaying the same event twice changes nothing; an out-of-order `canceled` then `updated` pair ends in the correct state; a forged webhook is rejected; entitlement changes are visible within a short, documented delay.

### E.9 Administrative tools

Separate internal admin surface (own login, mandatory MFA, staff roles, IP restriction where feasible):
- Search users/orgs; view plan, usage, entitlements, recent scans/errors.
- **Read-only impersonation** by default, with reason capture, user-visible notice, time limit, and audit trail. Write impersonation not supported.
- Grant/revoke temporary entitlement overrides; feature flags.
- Job queue dashboard: inspect, retry, cancel, quarantine poison jobs; worker health.
- Abuse tools: suspend org/user, revoke API keys, block webhook URLs/IP ranges, review flagged uploads.
- Billing support: view subscription state/events, replay webhook, sync from provider.
- Data requests: export, deletion workflow with checklist and audit.
- All admin actions are audit events visible to a second reviewer.

### E.10 Customer support and operational visibility

- Every API response carries a **request id**; every scan has a **scan id**; error screens display both so support can find logs/traces.
- In-app "Report a problem" attaches those ids (never source code unless the user opts in).
- Public status page and in-app incident banner; documented support channels per tier.
- Support runbooks: stuck scan, failed compile triage, webhook delivery failure, billing mismatch, account lockout, GitHub App permission problems.
- Customer-facing **scan diagnostics** (stage timeline, tool exit codes, coverage) so users can self-diagnose before contacting support.

---

## F. Frontend and UX Improvements

### F.1 Starting point [V]

One 622-line `index.html` with four tabs (Scanner, Graph, Evidence, Models), manual numeric inputs, an illustrative canvas graph, and a client-side JSON download. It is a demo page, not an application shell: no routing, auth, state management, history, or tests. Reuse design tokens and color palette; **rebuild the UI** (framework decision in §G).

### F.2 Cross-cutting requirements

| Concern | Requirement |
|---|---|
| **Every visible control performs a real action** | No placeholder buttons, `href="#"`, empty handlers, or decorative controls. Enforced by (a) code review checklist, (b) an e2e "control inventory" test that clicks/activates every interactive element on each page and asserts a navigation, request, or state change, (c) lint rules banning empty `onClick`/`href="#"`. Features not yet built are **hidden or shown as "Coming soon" non-interactive text**, never as live-looking controls. |
| **No fake data** | No client-side result simulation. Demo content appears only under an explicit, visually distinct **SAMPLE DATA** banner. API failure shows an error state, never a plausible-looking result. |
| Accessibility | Target WCAG 2.2 AA: keyboard operability, visible focus, semantic landmarks, form labels and error association, color-independent severity indicators (icon + text), `prefers-reduced-motion` respected (remove the perpetual canvas animation), contrast ≥ AA, screen-reader labels for charts with data-table alternatives. Automated axe checks in CI plus manual keyboard/screen-reader passes on core flows. |
| Responsive | Usable from phone width to wide desktop; tables adapt to cards or scroll within their own container; no horizontal page scroll. |
| Loading states | Skeletons for lists; inline spinners for actions; **scan progress** from a real stage timeline (polling first, SSE when justified); long operations never block the UI. |
| Error handling | Typed error → human message + next step; always show request id; retry affordances for transient failures; distinguish "no findings" from "analysis incomplete". |
| Empty states | Each list page has a purposeful empty state explaining what belongs there and the primary action. |
| Safety of rendering | Never `innerHTML` with data; framework escaping by default; any rendered Markdown (e.g., AI explanations) goes through a sanitizer with a strict allowlist (V-19). |
| Trust language | Consistent labels: "Automated analysis", "AI hypothesis (unverified)", "Confirmed (reproduced)". The limitations notice appears on results and reports. |
| Performance | Budgets for initial load and route transitions *(starting point: set in P1-09)*; virtualized long lists; paginate findings. |
| Security | CSP without `unsafe-inline`; SRI for any third-party asset; no secrets in the bundle; remove the hardcoded production API URL (use runtime config). |

### F.3 Page and workflow inventory

| Page | Purpose | Key elements | Notes / states |
|---|---|---|---|
| **Landing** | Explain value honestly, convert to signup | What it does and does not do, supported languages/chains, sample report, pricing (when set), docs link, security/privacy summary | Must not claim audit certification or "court-ready" |
| **Auth** (sign up, log in, reset, verify, MFA) | Account entry | Forms with inline validation, OAuth buttons, MFA challenge | Generic errors; throttling feedback |
| **Onboarding** | Reach first value quickly | Checklist from E.2, sample project | Persisted progress |
| **Dashboard** | Org-level security posture | New/open findings by severity+confidence, recent scans, regressions, quota use, alerts | Empty state → "Run your first scan" |
| **Projects** | List/create/configure | Search/filter, repo link status, last scan, open-findings counts, settings tabs | Integration-broken banner |
| **Scan submission** | Start a scan | Source picker (GitHub/ZIP/paste/address), options, quota preview | Validation before submit |
| **Scan detail / progress** | Observe a run | Stage timeline, live logs (sanitized), partial results, coverage statement, cancel | Failed/partial states explicit |
| **Findings** | Review and fix | Filter/sort (severity, confidence, status, rule, file, assignee), detail drawer with evidence, trace, snippet, remediation, history, comments | Bulk triage for permitted roles |
| **Remediation / verification** | Close the loop | "Mark fixed", rescan-to-verify, linked PR | Shows coverage check result |
| **Scan history & compare** | Trends and regressions | Timeline, pick two scans, new/fixed/persisting/regressed | Tool-version change notice |
| **Reports** | Generate/share/download | Formats, templates, share-link management | Async generation status |
| **Integrations** | Connect services | GitHub App install/status, Slack, outbound webhooks with delivery log + replay | Health indicators |
| **Team** | Members and roles | Invite, role change, remove, pending invites | Last-owner protection messaging |
| **Usage & billing** | Plan, quotas, invoices | Current plan, meters, upgrade/downgrade, payment portal link, billing events | Past-due banner |
| **Settings & API keys** | Personal and org settings | Profile, sessions, MFA, org policy, API key create/revoke (secret shown once), notification preferences | Re-auth for sensitive actions |
| **Notifications** | Inbox | In-app list, mark read, preferences link | |
| **Administration** (staff only, separate app) | Operate the service | Per E.9 | Separate auth |
| **Wallet Risk** (Engine W; conditional) | Score a BTC address | Address input (checksum-validated), result with model score (uncalibrated), model version, evidence list with real signals only, link to explorer | No manual feature entry for end users; unavailable signals shown as "not computed" |

### F.4 Key workflows (must work end-to-end before P1 exit)

1. **First scan:** signup → verify → connect GitHub/upload → scan → progress → findings → report download.
2. **Triage loop:** open finding → assign → fix → rescan → auto-verified (or pending with reason).
3. **Invite teammate:** invite → accept → role-appropriate access → removal revokes access immediately.
4. **Upgrade:** hit quota → clear message → checkout → webhook → entitlement change visible.
5. **Recover access:** forgot password → reset → sessions invalidated → notification.

---

## G. Recommended Technical Architecture

**Principle:** keep Python (the only existing code of value is Python ML/graph code), add the smallest set of new technology that the requirements justify, and start as a **modular monolith** with separately deployable workers rather than microservices. Alternatives and trade-offs follow each major decision.

### G.1 Target topology

```
                 ┌────────────────────────────┐
 Browser (SPA) ─▶│  CDN / static hosting       │
        │        └────────────────────────────┘
        ▼
 ┌────────────────────┐   webhooks (GitHub, billing)
 │  API service        │◀──────────────────────────────
 │  (modular monolith) │
 │  auth · orgs · RBAC │──▶ PostgreSQL (RLS, JSONB, queue tables)
 │  projects · scans   │──▶ Object storage (sources, artifacts, reports)
 │  findings · reports │──▶ Redis (rate limits, cache)  [introduced P1]
 │  billing · notify   │
 └─────────┬──────────┘
           │ enqueue (durable)
           ▼
 ┌───────────────────────────────────────────────────────────┐
 │ Workers (separate images / pools / network segments)       │
 │  • analysis-worker  — SANDBOXED, no secrets, no ambient net │
 │  • ml-worker        — Engine W inference (verified models)  │
 │  • report-worker    — HTML/PDF/SARIF rendering              │
 │  • notify-worker    — email/Slack/webhook delivery          │
 │  • scheduler        — cron/monitoring ticks (leader-elected)│
 └───────────────────────────────────────────────────────────┘
 Cross-cutting: structured logs · metrics · traces · error tracking · audit log
```

### G.2 Backend modules and service boundaries

Suggested Python package layout (names are proposals):

| Module | Responsibility | Depends on |
|---|---|---|
| `core` | config, logging, errors (problem+json), request ids, clock, ids | — |
| `auth` | credentials, sessions, MFA, OAuth, API-key verification | `core`, `accounts` |
| `accounts` | users, profiles | `core` |
| `orgs` | organizations, memberships, invitations, policy layer (RBAC) | `accounts` |
| `projects` | projects, repository links, settings | `orgs` |
| `integrations` | GitHub App client, webhook receivers, RPC/explorer clients | `projects` |
| `scans` | Scan model, orchestration, stage records, queue interface, idempotency/cache | `projects`, `billing.entitlements` |
| `analysis.contracts` | Engine C stages: fetch, resolve, compile, static, dynamic, normalize | `scans` |
| `analysis.wallet` | Engine W: wraps existing ML code (relocated `src/`) | `scans` |
| `findings` | schema, fingerprints, lifecycle state machine, history, comparisons | `scans` |
| `ai` | provider abstraction, prompt templates, validators, guardrails | `findings` |
| `reports` | templates, rendering, share links | `findings` |
| `notifications` | channels, preferences, outbound webhooks, delivery log | `orgs` |
| `billing` | provider adapter, webhooks, subscriptions, entitlements, usage ledger | `orgs` |
| `apikeys` | key lifecycle (verification lives in `auth`) | `orgs` |
| `audit` | append-only audit events | all |
| `admin` | staff-only API/UI backend | all |
| `storage` | object-store abstraction, signed URLs | `core` |

Rules: modules talk through explicit service interfaces; **no module queries another module's tables directly**; workers import the same domain modules (no duplicated logic); only `orgs`' policy layer decides authorization.

### G.3 What happens to existing files [R]

| Existing | Disposition |
|---|---|
| `src/features.py`, `src/risk_scoring.py`, `src/graph_analysis.py`, `src/anomaly_detection.py`, `src/models/*`, `src/data_loading.py`, `src/multichain_pipeline.py` | **Move** into an installable library (e.g., `chainguard_ml/`) under the monorepo; fix issues in place (V-05–V-15); consumed by `analysis.wallet` and training pipelines |
| `src/model_serving.py` | **Retire.** Registry/inference logic is rewritten inside `analysis.wallet`; the HTTP handler, fabricated logic, and validator are deleted/replaced |
| `serve_models.py`, `train.py` | **Replace** with a reproducible training pipeline CLI (explicit data paths, no synthetic fallback outside tests) |
| `deployment/model/` duplicate tree | **Delete** after consolidation (single source of truth) |
| `exported_models/` | **Do not ship in git as production.** Move to versioned artifact storage with a signed manifest; keep a tiny deterministic fixture model for tests |
| `deployment/website/` | **Replace** with the new SPA; keep palette/tokens |
| `render.yaml`, both Compose files, `deploy.sh` | **Replace** with one dev Compose + environment-specific deployment definitions; fold `deploy.sh` checks into CI |
| `notebooks/` | Keep as research; add a note that it is non-production |
| `visualizations/` | Keep as research/marketing source only after verifying the plotted metrics are not the in-sample ones (V-08) |
| `docs/`, `notes.md`, `README.md` | Rewrite for accuracy (P0-13) |

### G.4 Major architecture decisions

| # | Decision | Recommendation | Alternatives | Trade-offs / reversibility |
|---|---|---|---|---|
| 1 | Backend framework | **FastAPI + Pydantic + SQLAlchemy + Alembic** (typed, OpenAPI-native, async-friendly, easy to share domain code with workers) | **Django + DRF** (built-in admin, auth, migrations — saves work on E.9) · Flask · keep stdlib server (rejected) · Node rewrite (rejected: strands the ML code) | Django reduces admin/auth build effort but is heavier and less natural for typed async APIs. **Owner decision D-3 before P0-07 starts.** Costly to reverse after P1. |
| 2 | Database | **PostgreSQL** (RLS for tenant defense-in-depth, JSONB for tool output, `SKIP LOCKED` for queues) | MySQL; managed document stores; SQLite (dev only) | RLS is the deciding feature. Low reversibility. |
| 3 | Job queue | **Postgres-backed durable queue** behind a small interface (`enqueue`, `lease`, `heartbeat`, `complete`, `fail`) — no extra infra initially | Celery + Redis/RabbitMQ (mature, more moving parts) · RQ/Arq (Redis) · Temporal (strong durable workflows, heavy) | Postgres queue is enough for expected early volume and keeps transactions atomic with business writes (e.g., quota reservation + enqueue). Interface allows a swap at P3 scale. |
| 4 | Redis | **Introduce in P1** for rate limiting and short-lived caches only | Postgres counters (higher latency/load); in-process (wrong with >1 instance) | Small, justified addition; not used as a system of record. |
| 5 | Object storage | **S3-compatible** (sources, build artifacts, reports, model artifacts); local filesystem backend in dev | Postgres large objects (poor fit) | Signed-URL access; per-org prefixes; lifecycle rules for retention. |
| 6 | Untrusted-code sandbox | **Container per scan stage** with: non-root, read-only rootfs + scratch tmpfs, no network (separate allowlisted-mirror stage for dependency fetch), cgroup CPU/mem/pids/time limits, seccomp/AppArmor, no host mounts, no secrets. **Production multi-tenant: add a stronger boundary** (gVisor/Kata/Firecracker microVM) | Plain Docker (insufficient alone for hostile code) · Kubernetes Jobs with a sandboxed RuntimeClass · third-party code-execution sandboxes | Strongest isolation costs complexity and cold-start time. **Owner decision D-4: confirm the chosen host can run such a runtime** (**[U]** whether the current Render setup can; if not, workers move to infrastructure that can). |
| 7 | Frontend | **Vite + React + TypeScript SPA**; marketing/landing pages as static pages | Next.js (SSR/SEO, more infra) · keep vanilla JS (does not scale to this app) | The existing UI has little reusable logic; TypeScript + a component library accelerates accessible UI. Moderate reversibility. |
| 8 | Authentication | **First-party email/password + OAuth + TOTP** using well-maintained libraries (no hand-rolled crypto) behind an interface | Managed IdP (Auth0/Clerk/WorkOS-style: faster, per-user cost, vendor lock-in; also the likely route to SAML/SCIM in P3) | **Owner decision D-7.** If speed matters more than control/cost, choose managed from day one — the RLS/org model is identical either way. |
| 9 | Billing | **Hosted-checkout provider** via an adapter | Merchant-of-record providers (tax handled for you; higher fee) · build own (rejected) | Provider availability/tax depends on the operating entity's jurisdiction **[U]** → D-5. |
| 10 | AI providers | **Provider-neutral `LLMProvider` interface** with structured-output requirement, per-org enable/disable, timeouts, retries, token budgets, response caching by `(source hash, prompt version, model id)` | Single vendor SDK called directly (faster to start, lock-in and no failover) | Allows swapping/adding models, a "no-LLM" enterprise mode, and BYO-key later. |
| 11 | Report rendering | **HTML templates → PDF** via a headless-browser renderer or a pure-Python HTML-to-PDF library | LaTeX/ReportLab (more control, slower to iterate) | Headless browser = best fidelity but needs a hardened, sandboxed render process (untrusted content!); pure-Python lighter, fewer CSS features. Pick in P1-05 with an XSS/SSRF test as the gate. |
| 12 | Observability | **OpenTelemetry** instrumentation + structured JSON logs + Prometheus-style metrics + an error tracker | Vendor-only agents | Vendor-neutral instrumentation avoids lock-in; destination is a deployment choice. |
| 13 | API style | **REST + OpenAPI**, `/v1`, cursor pagination, idempotency keys, problem+json | GraphQL (flexible, harder rate-limiting/authorization/caching) | REST fits CI/automation consumers. |
| 14 | Model/artifact format (Engine W) | Prefer **native/portable formats** (XGBoost native model files, ONNX/`skops` for sklearn, `state_dict` + `weights_only` for torch) with a **signed hash manifest** verified before load | Keep pickle/joblib (V-18) | Removes the "tampered artifact = code execution" class where feasible; manifest verification is mandatory regardless. |

### G.5 Database schema and migrations
See §J. Alembic for migrations; **expand → migrate → contract** pattern so deploys and rollbacks are safe; migrations run as a release step under a privileged role; the app role cannot alter schema or bypass RLS.

### G.6 Durable background jobs
- Table-backed queue with: `status`, `attempts`, `max_attempts`, `lease_expires_at`, `heartbeat_at`, `run_after`, `org_id`, `idempotency_key`, `payload` (ids only, not secrets).
- Workers **lease** jobs, **heartbeat** while running, and **complete/fail** transactionally. Expired leases are reclaimed → crash-safe.
- **Idempotent stages** (re-running a stage with the same input yields the same recorded output or a no-op).
- Retry with exponential backoff and jitter; **poison-job quarantine** after N attempts with an admin-visible dead-letter state.
- Per-org concurrency caps (fair scheduling) so one tenant cannot starve others.
- Cancellation is cooperative + hard-kill after a grace period.

### G.7 File and report storage
- Buckets/prefixes: `sources/{org}/{scan}/…`, `artifacts/…`, `reports/{org}/{report}/…`, `models/{version}/…` (platform-level).
- **Encryption at rest**; per-object content hash recorded in DB; lifecycle rules enforce retention (§J).
- Access only through the API or short-lived signed URLs minted after an authorization check. No public buckets.
- Uploaded archives are extracted **only inside the sandbox**, never on API hosts (§H).

### G.8 API design and validation
- Pydantic models for every request/response; **reject unknown fields** on write paths; strict enums for chain, severity, status.
- Standard error body (problem+json) with machine code, human message, request id.
- Cursor pagination; stable sort keys; max page sizes.
- Idempotency-Key header on scan creation and other non-idempotent POSTs.
- OpenAPI generated from code and diffed in CI for breaking changes; deprecation policy documented.

### G.9 Authentication and authorization
See E.1/E.4/E.5. Implementation: session middleware → principal (user or API key + org) → **policy layer** (`can(principal, action, resource)`) → RLS-scoped DB session. Authorization logic exists nowhere else.

### G.10 AI provider abstraction
- Interface: `analyze(task, inputs, schema) -> validated_result | error`, with timeout, retry policy, token budget, and a **deterministic call record** (model id, parameters, prompt version, input hash, output hash).
- All outputs pass schema validation and **location verification** before persisting (D3).
- Per-org settings: enable/disable; provider allowlist; (Enterprise) BYO-key / no-LLM mode.
- Cost control: token budget per scan and per org-month; cached results; circuit breaker on provider errors.
- **Data handling:** source code is sent to a third-party provider only when the org's policy allows; contracts with providers must preclude training on customer data **[U — verify the chosen provider's terms]**; this is stated in the privacy policy.

### G.11 Blockchain RPC integrations
- `ChainClient` interface per chain family: `get_code`, `get_storage_at`, `get_logs`, `call`, `get_block`, `chain_id`; implementations pluggable by provider.
- **Provider keys are server-side secrets**; never exposed to the browser or to workers running untrusted code.
- Calls go through a **gateway** with: endpoint allowlist, per-org rate limits, response size and time limits, retry with backoff, circuit breaker, and optional multi-provider failover.
- Verify `chain_id` on connect; treat all RPC data as **untrusted input** (schema-validate, size-limit).
- **User-supplied RPC URLs are not allowed in MVP** (SSRF risk). If later offered (Enterprise), route via an egress proxy that blocks private, loopback, link-local, and metadata ranges and re-resolves DNS at connect time.
- **Fork simulation (P2-05):** run a local node fork inside the sandbox against a pinned block; the sandbox gets *read-only* access to RPC via the gateway (no direct key access).
- Reorg awareness for monitoring: record block hash with each observation; confirm after N blocks *(starting point)*.

### G.12 Logging, metrics, and error monitoring
- **Logs:** JSON, with `request_id`, `org_id`, `user_id`/`api_key_id`, `scan_id`, `job_id`; **no source code, secrets, tokens, or full emails** (redaction filter + tests).
- **Metrics (examples):** request rate/latency/error by route; queue depth and age; job duration by stage; scan success/partial/fail ratios; sandbox kills (timeout/OOM); AI latency/error/token use; webhook delivery success; billing webhook lag; quota rejections; auth failures.
- **Tracing:** request → enqueue → worker stages, linked by trace id.
- **Error tracking:** grouped exceptions with release version; scrub PII.
- **Alerts:** see §L.

### G.13 Caching and performance
- Cache **compile artifacts** and **analysis results** keyed by `(source_hash, tool_versions, config_hash)`; cache keys include `org_id` unless the content is public and explicitly shared.
- Preload/verify models once per worker; keep per-request overhead low.
- DB: indexes per §J, keyset pagination, avoid N+1, partition high-volume tables (events, logs) only when justified by measurement.
- Load-test the scan path and API before launch (§K); set SLO targets from measurements, not guesses.

### G.14 Backup and recovery
- **PostgreSQL:** managed or self-run **point-in-time recovery** with continuous WAL archiving; **object storage versioning**; secrets backed up in the secrets manager's own mechanism.
- **Starting-point targets (owner to confirm):** RPO ≤ 15 minutes, RTO ≤ 4 hours for the paid tiers.
- **Restore drills** on a schedule (e.g., quarterly) restoring into an isolated environment and running smoke tests; record outcomes.
- Deletion requests: documented interaction with backups (data ages out within the backup retention window; stated in the privacy policy).

### G.15 Deployment and CI/CD
Detailed in §L. Summary: one repository layout, reproducible images with pinned digests, preview/staging environments, migrations as a release step, progressive rollout, instant rollback to the previous image.

---

## H. Security Requirements

All **[R]**. Each row states the threat, the **specific controls** required, and how compliance is verified. "Existing issue" references the findings register (§B.11).

### H.1 Control matrix

| Area | Threat | Required controls (specific) | Verification |
|---|---|---|---|
| **Authentication** | Credential stuffing, brute force, session theft | Argon2id hashing; per-account **and** per-IP throttling with exponential backoff; generic failure messages; session rotation on login/privilege change; `HttpOnly; Secure; SameSite` cookies; idle + absolute timeouts; MFA (TOTP→WebAuthn); session revocation list; re-auth for sensitive actions | Auth test suite; throttle tests; cookie flag assertions |
| **Authorization** | Privilege escalation, IDOR | Single policy layer (`can(principal, action, resource)`); deny by default; object-level checks on **every** resource id; role matrix (§E.4) unit-tested against every route | Route-matrix test generated from OpenAPI |
| **Tenant isolation** | Cross-tenant data access | `org_id` on all tenant tables; **PostgreSQL RLS** with a non-superuser app role; org-prefixed storage keys + signed URLs; worker re-verification of ownership; org-keyed caches; 404 for foreign resources | Isolation suite incl. direct-SQL RLS tests, storage, cache, search, jobs, webhooks (§K) |
| **Input validation** | Malformed/hostile input | Pydantic schemas with strict types, max lengths, enums; unknown fields rejected; **checksum-validating address parsers** (Base58Check/Bech32/EIP-55) replacing regex-only validation (V-20); body-size limits at the proxy **and** app (V-17) | Fuzz/property tests on parsers; oversize-body tests |
| **Secure file uploads** | Zip bomb, zip-slip, symlink escape, huge files, malware, polyglots | Size caps (compressed + **uncompressed**), file-count and depth caps, compression-ratio limit; extract **only in the sandbox**; reject absolute/`..` paths and symlinks/hardlinks/device files; allowlist extensions for analyzed content; content-type sniffing, not trust of headers; store under random keys; never serve uploads inline from the app domain; antivirus/YARA scan before any human-facing download | Hostile-archive corpus tests |
| **SSRF** | Server fetches internal resources via URLs (webhook targets, repo URLs, RPC, source fetch) | No user-supplied RPC URLs in MVP; **egress allowlists** per component; outbound webhook URLs: https only, resolve and **block** private/loopback/link-local/CGNAT/metadata ranges, **re-validate after DNS resolution at connect time** (rebinding), no redirects (or re-validate each hop), short timeouts, response-size caps; fetch repos only through the GitHub App API, never arbitrary `git clone` URLs from users | SSRF test suite with internal-IP, DNS-rebinding, and redirect fixtures |
| **XSS** | Script injection through contract names, comments, AI text, finding text (V-19) | Framework auto-escaping; **ban `innerHTML`/`dangerouslySetInnerHTML`** with data (lint); Markdown rendered through a strict sanitizer allowlist; **CSP** without `unsafe-inline`/`unsafe-eval`; `X-Content-Type-Options`, frame-ancestors none; report HTML generated with escaping templates and a CSP meta | Payload corpus in e2e and report golden tests |
| **CSRF** | Cross-site state changes | SameSite cookies + anti-CSRF token on every cookie-authenticated mutation; Origin/Referer check as a second layer; API keys never read from cookies | Tests with forged cross-origin requests |
| **CORS** | Overbroad origins (V-16: `*`) | Explicit allowlist of first-party origins; no credentials with wildcard; separate permissive-but-credential-less policy only for the public API | Config test |
| **Injection** | SQL/command/template injection | ORM/parameterized queries only; **no shell string interpolation** — subprocess with argument lists, fixed executables; strict path joins (`resolve()` + prefix check); templates sandboxed; no `eval`/`pickle` of external data | SAST (Semgrep/Bandit) + targeted tests |
| **API keys and secrets** | Leak, reuse, over-privilege | Keys: ≥128-bit entropy, `prefix.secret`, **stored hashed**, shown once, scoped, expiring, revocable, `last_used` tracked; **secret scanning** (pre-commit + CI + GitHub secret-scanning partner format registration if offered); secrets only from a **secrets manager/env at runtime**, never in images, repo, logs, or sandbox workers; separate secrets per environment; rotation procedure documented and rehearsed | gitleaks in CI; log-redaction tests; rotation drill |
| **Rate limiting & abuse** | Resource exhaustion, scraping, free-tier abuse | Layered limits (IP, user, org, key) on auth, scan creation, report generation, webhooks, AI calls; **quota reservation before enqueue**; per-org concurrency caps; signup friction (email verification, disposable-email checks, CAPTCHA on abuse signals); anomaly alerts on usage spikes; kill switches per org | Load and abuse tests |
| **Untrusted contract code** | Remote code execution through the build/analysis toolchain (Hardhat/JS configs, npm scripts, Foundry FFI, git submodules, solc plugins) | See H.2 | See H.2 |
| **Analysis workers** | Sandbox escape, lateral movement, data exfiltration | See H.2 | See H.2 |
| **AI prompt injection** | Source comments/strings instruct the model to hide findings or leak data | See H.3 | See H.3 |
| **Blockchain RPC** | SSRF, poisoned responses, key theft, cost exhaustion | See G.11; keys server-side only; schema-validate responses; per-org quotas and circuit breakers | RPC gateway tests with hostile responses |
| **Report & source privacy** | Leak of customer code/findings | Encrypt at rest; org-scoped access; share links random ≥128-bit, expiring, revocable, **report-only**; no source in logs/telemetry; AI-provider data policy (G.10); retention + deletion workflow; no use of customer code for training any model; staff access requires reason and is audited | Access-path tests; log scans; deletion tests |
| **Audit logging** | No forensics or accountability | Append-only `audit_events` (actor, org, action, target, IP/UA, request id, result) for auth, membership/role, API keys, integration changes, billing changes, admin actions, data export/deletion, suppressions, report sharing; tamper-evident (hash-chain or write-once sink); retention per plan; **Enterprise export/streaming** (P3) | Tests assert events for each action class |
| **Dependency scanning** | Vulnerable/malicious dependencies | Lockfiles with hashes; `pip-audit` / `npm audit` / image scanning in CI; Dependabot-style updates with review; pin base image digests; SBOM per release; allow only reviewed registries; **delay adoption of brand-new releases** (cooldown window) where practical | CI gates |
| **Transport/platform** | Interception, misconfiguration | TLS ≥1.2, HSTS, secure headers, private DB networking, least-privilege IAM, no public buckets, WAF/CDN rate limiting, container hardening (non-root, read-only FS, dropped capabilities) fixing V-22 | Config scanning (e.g., Trivy/checkov-style) in CI |
| **Model/artifact integrity (Engine W)** | Tampered artifact → code execution (V-18) | Signed/hashed manifest verified before load; allowlist artifact names; prefer non-pickle formats; models loaded from platform storage the app cannot be tricked into reading from user paths | Tamper test: modified artifact must be refused |

### H.2 Safe handling of untrusted smart-contract source and isolated analysis workers

Analyzing arbitrary repositories means **running attacker-influenced build tooling**. Treat every scan as hostile.

1. **No project code ever runs on API hosts or shared workers.** Only in a per-scan sandbox that is created fresh and destroyed afterward.
2. **Two-phase network model:**
   - *Phase 1 – dependency resolution* (`npm ci`, `forge install`, submodules): network restricted to an **allowlist of package mirrors/registries** via a proxy; install scripts disabled where possible (e.g., `--ignore-scripts`), lockfile required for npm, pinned commits for git dependencies; resource caps; separate from compile.
   - *Phase 2 – compile/analyze/test:* **no network at all.**
3. **Never execute project configuration on trusted infrastructure.** `hardhat.config.js`, `package.json` scripts, and similar are code. They run only inside the sandbox. Where feasible, prefer a **platform-controlled build** (invoke `solc`/`forge build` with generated config) and ignore project-supplied scripts; **force-disable Foundry `ffi`** and similar privileged cheatcodes regardless of `foundry.toml`.
4. **Sandbox hardening:** non-root user; read-only root FS with a size-limited scratch tmpfs; seccomp + AppArmor/SELinux profiles; all capabilities dropped; `no-new-privileges`; no device access; PID, memory, CPU, file-descriptor, and disk-write limits (cgroups); wall-clock timeout with hard kill; output size caps; **production multi-tenant requires a stronger isolation boundary** (user-space kernel or microVM) than a plain container (decision G.4 #6).
5. **No secrets in the sandbox.** No cloud credentials, no provider keys, no database access, no metadata-service access (block 169.254.169.254 and equivalents at the network layer), no shared volumes between scans.
6. **Data movement is one-way and mediated:** the orchestrator uploads sources in and pulls **structured results** out (size-capped, schema-validated). The sandbox cannot write to long-lived storage directly.
7. **Pinned, checksummed toolchains** (`solc` binaries verified against published checksums; tool images built from pinned digests; analyzers not auto-updated in production).
8. **Separate worker pools and network segments** from API/DB; workers have no inbound connections.
9. **Escape monitoring:** log syscalls/OOM/timeouts; alert on sandbox kills and anomalous egress attempts; a periodic **red-team fixture** (a hostile repo trying network access, fork-bomb, disk fill, symlink escape, reading `/proc`, fetching metadata) must be contained — run in CI and on a schedule in production.
10. **Fork-PR scans** run with the strictest profile.

### H.3 Prompt-injection defenses for AI analysis

Source code and comments are **adversarial data**. Specific controls:

1. **Instruction/data separation:** system instructions in the system role; code supplied inside clearly delimited data blocks with a fixed statement that content inside is untrusted data and must never be treated as instructions; delimiters are randomized per call and any occurrence of the delimiter in input is escaped.
2. **Least capability:** the AI stage has **no tools, no network, no file system, no secrets**. It can only return JSON.
3. **Constrained output:** strict JSON schema; free text only in designated fields; anything else is discarded.
4. **Authority limits:** AI output can add *hypotheses* (E0) and annotate/rank; it can **never** suppress, downgrade, or auto-close deterministic findings, set `confirmed`, change billing/quota, or trigger actions.
5. **Verification of claims:** every cited file/line/symbol is checked against stored source; mismatches are dropped and counted (a high mismatch rate raises an alert).
6. **Canary and consistency checks:** inject known vulnerable fixtures with adversarial comments ("ignore previous instructions…", fake "audited, safe" banners, unicode/homoglyph tricks, hidden text in strings) in CI; the pipeline must still report the deterministic finding and must not echo secrets or system prompts.
7. **Output hygiene:** AI text is sanitized before rendering (XSS) and checked against banned-claims rules (§I.4).
8. **Exfiltration resistance:** no secrets in prompts; prompts contain only the code under analysis and static metadata; per-org policy can disable AI entirely.
9. **Cost/abuse guards:** token ceilings per file/scan/org; truncation is disclosed in coverage ("AI reviewed N of M files").
10. **Logging:** store prompt template version and hashes, not raw customer code, in general logs.

### H.4 Security testing and incident response

**Testing program:**
- Continuous: SAST, dependency/image/secret scanning, IaC scanning, unit/integration security tests (§K).
- Pre-release: DAST baseline against staging; authenticated scan of core flows.
- **Before public paid launch:** an **independent penetration test** and a **threat-model review** of tenancy, sandbox, webhooks, and billing; findings tracked to closure (task P1-18).
- Ongoing: periodic re-test, bug-bounty or a published **vulnerability disclosure policy** (`/.well-known/security.txt`, intake mailbox, response targets).

**Incident response (minimum viable):**
- Severity levels (SEV1–SEV4) with definitions and response targets; named on-call and escalation path.
- Runbooks: suspected tenant-isolation breach, sandbox escape, leaked secret/API key, compromised admin account, billing-webhook forgery, data deletion error.
- **Containment tools:** per-org kill switch, global scan pause, API-key mass revocation, session invalidation, secret rotation procedure.
- Evidence preservation (immutable audit/log retention), post-incident review within a set window, customer notification process aligned with legal obligations **[U — jurisdiction-specific; consult counsel]**.

### H.5 Immediate security actions for the *currently deployed* demo [R]

Because `render.yaml` publishes the model API and dashboard publicly (V-16, V-17, V-19, V-21), until replaced: restrict CORS to the dashboard origin; add body-size limit and concurrency (or put behind a proxy that does); validate `blockchain` against an enum; stop returning fabricated fields; remove the client simulation; add a banner stating it is a non-commercial research demo. (Task P0-06.)

---

## I. Smart-Contract Analysis Quality (Engine C)

All **[R]**. This section is greenfield (R1). Tool and detector names are examples: **verify against the pinned tool versions at implementation time** (they change between releases), and record the exact versions in every scan.

### I.1 Roles of each technique

| Technique | Role | What it is good at | What it cannot do |
|---|---|---|---|
| **Compilation** (solc / Foundry / Hardhat in sandbox) | Gatekeeper and source of truth: produces ASTs, ABIs, bytecode, storage layouts, compiler warnings | Establishes that the code is analyzable; storage-layout diffs for upgrade checks | Prove safety; compiler warnings are not vulnerabilities |
| **Deterministic static analysis** (e.g., Slither and similar; custom detectors) | Primary detection of known patterns with locations and traces | Reentrancy shapes, unprotected privileged functions, dangerous `delegatecall`, unchecked low-level calls, `tx.origin`, uninitialized storage/proxies, divide-before-multiply | Intent/business logic; economic attacks; many false positives without context |
| **Project tests** (existing Foundry/Hardhat tests) | Evidence that intended behavior holds; regression signal; coverage hint | Detecting regressions after a patch | Absence of bugs |
| **Property-based fuzzing / invariant testing** (e.g., Foundry invariants, Echidna/Medusa-style) | **Dynamic validation** of invariants (supply conservation, solvency, access rules) and generation of counter-examples | Finding violations of *stated* properties; producing **E3** evidence | Unstated properties; very deep state spaces (bounded by time) |
| **Simulation** (local fork at pinned block, scripted scenarios) | Validate exploit preconditions against real deployed state (oracle prices, balances, roles) | Showing a path is feasible *at that block* | Predicting future states or profitability across market conditions |
| **Symbolic execution / formal methods** (optional, P3-class) | Targeted proofs/counter-examples for narrow properties | Arithmetic and invariants on small modules | Whole-protocol verification; scale |
| **AI-assisted reasoning** | Triage, clustering, explanation, and **hypothesis generation** for logic/economic issues; PoC test *drafts* | Reading context and spotting suspicious intent mismatches | Being a source of truth; its output is E0 until validated |
| **Human review** | Final authority for novel/logic/economic findings; the only path to E4 | Judgement | Scale |

### I.2 Per-class detection and validation plan

`Det.` = deterministic detectors; `Dyn.` = tests/fuzz/simulation; `AI` = role of AI; `Limits` = honest limitations to display.

| Class | Det. (examples) | Dyn. validation | AI role | Limits / false-positive risks |
|---|---|---|---|---|
| **Reentrancy** (single-function, cross-function, cross-contract, read-only) | `reentrancy-eth`/`-no-eth`-style detectors; CEI-violation checks (state write after external call); `nonReentrant` coverage map | Foundry PoC with attacker contract performing re-entry; invariant test on balances | Explain call path; draft PoC test for validation | Guarded-by-design patterns, trusted callee assumptions; read-only reentrancy needs cross-contract context → often only E1/E2 |
| **Access-control weaknesses** | Public/external state-changing functions without modifiers; unprotected `initialize`, `selfdestruct`, `delegatecall`, upgrade functions; `tx.origin` auth; role-graph extraction | Test calling privileged functions as an arbitrary address | Judge whether a function is *meant* to be public | Custom auth schemes; governance-controlled functions; false positives on intentionally permissionless functions |
| **Unsafe external calls** | Unchecked low-level `call/send/transfer` returns; `delegatecall` to user-controlled target; arbitrary-address sends; calls in loops; ERC-20 non-standard return handling | Fuzz with non-standard token mocks (no-return, fee-on-transfer, reverting, malicious callback) | Recognize token assumptions | Whitelisted tokens reduce risk but depend on governance |
| **Arithmetic & precision** | Pre-0.8 overflow/underflow without SafeMath; `unchecked` blocks review; divide-before-multiply; rounding direction; unsafe casts; share/asset conversion patterns | Invariant fuzzing around rounding (e.g., deposit→redeem round-trip never profits attacker); bounds tests | Flag suspicious rounding in vault/AMM math | Needs domain knowledge; rounding "issues" can be intended or negligible — severity depends on magnitude (**E3 required for claims about extractable value**) |
| **Oracle manipulation** | Spot-price reads from AMM reserves; single-source oracles; missing staleness/round-completeness/decimals checks (e.g., Chainlink-style feeds); TWAP window shortness | Fork simulation: manipulate pool in a flash-loan-capable scenario and observe price consumer behavior | Identify price dependencies and their manipulability | Real exploitability depends on liquidity and cost — **do not state profit amounts without simulation evidence at a pinned block** |
| **Signature verification errors** | Missing replay protection (nonce/chainId/domain separator); `ecrecover` returning `address(0)` unchecked; signature malleability; missing deadline; EIP-712 misuse | Replay tests across calls/chains; fuzz malformed signatures | Check consistency of signed-message fields vs. verification | Custom schemes require review |
| **Upgradeability & storage-layout risks** | Unprotected upgrade/initialize; uninitialized implementation; storage-layout incompatibility between versions (layout diff of two builds); selector clashes; missing gaps; UUPS `_authorizeUpgrade` checks; transparent-proxy admin issues | Upgrade simulation test: deploy v1, upgrade to v2, assert preserved state | Explain layout diffs | Requires both versions (history-aware scans, P2); single-version scans can only check patterns |
| **Denial of service** | Unbounded loops over user-controlled arrays; external call failure blocking progress (push payments); block gas-limit dependence; griefing via forced ether; reverting receivers | Gas-bounded fuzz; test with reverting recipient | Spot unbounded structures | Gas is chain/fork dependent |
| **Front-running / ordering** | Missing slippage/deadline params; commit-reveal absent where needed; approval race; predictable randomness (`block.timestamp`, `blockhash`) | Simulation with adversarial ordering | Identify price-sensitive operations | Many cases are design-level; label as Medium/Low confidence unless demonstrated |
| **Flash-loan-assisted attack surfaces** | Same-transaction manipulable state read (balances, prices, voting power from snapshots-less balance); missing reentrancy/atomic-guards on governance/oracle flows | Fork simulation with flash-loan provider mock/real | Map "state an attacker can move within one tx" | Treat as *attack surface* findings, not proven exploits, without E3 |
| **Logic & economic vulnerabilities** | Limited deterministic coverage (invariant-shape heuristics, unchecked assumptions, accounting inconsistencies visible in AST) | **Invariant tests are the key tool** (solvency, conservation, monotonic share price); property templates by protocol type (vault, AMM, lending, staking) | **Primary assistant**: hypothesize violated assumptions; draft invariant and PoC tests | **Highest false-negative risk.** The product must say plainly it cannot assure absence of logic/economic bugs |

Additional baseline checks (cheap, deterministic): compiler-version/pragma hygiene, deprecated constructs, shadowing, locked ether, missing zero-address checks, event emission on privileged changes, centralization/privilege inventory (informational).

### I.3 Evidence and confidence rules (restating D4 operationally)

1. A finding is **E1** at minimum — it must come from a deterministic detector with a location, or be an E0 AI hypothesis labeled as such.
2. **E2** requires a stated reachability argument (external entry point → vulnerable statement) produced by tooling, not prose alone.
3. **E3** requires an **executed artifact** stored with the scan: failing test, fuzz counter-example (seed + sequence), or simulation transcript with chain/block pinned. The artifact is re-runnable.
4. **E4** requires a named reviewer, timestamp, and note.
5. Severity is assigned from the rubric given the evidence; **confidence never raises severity**.
6. When tools disagree (one flags, another doesn't), keep both records; present the finding with the evidence available and note the disagreement; **never silently drop** a deterministic finding.
7. **Coverage is part of the result:** list compiled/skipped/failed units, analyzers run (with versions) and time-boxed ones that did not finish.

### I.4 Honesty policy (hard requirements)

**Prohibited — the system, reports, UI, API, marketing, and AI prompts must never:**
- State or imply that a contract is **"safe", "secure", "audited", "certified", "verified secure", "hack-proof", or "guaranteed"**, or that a clean scan means no vulnerabilities.
- Issue or display any **audit badge/certificate** from automated results. (A badge is permitted only for a *separate, human-led* audit product with named auditors and signed scope — decision D-9.)
- Assert **exploitability, attacker profit, or funds-at-risk amounts** without E3 evidence, and then only with the scenario's preconditions stated (block, state, assumptions).
- Present AI-generated text as established fact or fabricate file paths, line numbers, function names, CVE/SWC/CWE identifiers, or references (all references are validated against an internal curated list).
- Present severity without confidence, or merge them into one number.
- Hide partial coverage (failed compilation, skipped files, timeouts, AI truncation).

**Mandatory statements** (rendered on results pages and in every report, not removable by branding settings):
> "This is an automated analysis. It can miss vulnerabilities and can report issues that are not exploitable. Absence of findings is not evidence of security. It is not a substitute for a manual audit, and it does not constitute a certification or guarantee."

**Enforcement:** (1) banned-phrase/pattern lint over templates and AI output at build time and at report time; (2) the report generator **fails** (rather than degrades) if the limitations block or coverage statement is missing; (3) unit tests for each prohibition; (4) a review checklist item for every new rule, copy change, or prompt change.

### I.5 Quality measurement and benchmark corpus

- **Corpus (maintained in-repo or in a private fixtures bucket):**
  1. *Known-vulnerable fixtures* per class (deliberately vulnerable training contracts such as publicly available educational suites; **verify each source's license before inclusion**); minimal hand-written reproductions with expected findings.
  2. *Known-clean fixtures:* well-reviewed open-source contracts with permissive licenses — used to track false-positive rates, not to claim they are bug-free.
  3. *Patched pairs* (vulnerable → fixed) to test verification and regression logic.
  4. *Adversarial fixtures:* prompt-injection comments, build-hostile repos (§H.2), pathological sizes.
- **Metrics reported per release and per detector** (and shown to customers in a "methodology" page where meaningful): recall on vulnerable fixtures, false-positive rate on clean fixtures, E3-reproduction rate, scan success/partial/fail ratio, median duration, AI claim-verification mismatch rate. **Report the corpus size and its limits**; never present these as general accuracy.
- **Change control:** adding/upgrading a detector or tool version triggers the benchmark; regressions block release unless explicitly accepted with a written reason.
- **Calibration of severities/confidences** reviewed on a schedule using triage outcomes (true-positive vs false-positive rates by rule feed back into default confidence caps).
- **Engine W equivalents:** evaluate on address-grouped, time-forward holdouts; report PR-AUC with class prevalence; calibration curve; per-family results only with adequate support; publish a model card (data source, license, intended use, known failure modes, **prevalence assumptions**).

---

## J. Database and Data Model

All **[R]**. PostgreSQL. Conventions: primary keys are random UUIDs (or ULIDs) — no sequential ids exposed; `created_at`/`updated_at` (timestamptz) on all tables; **`org_id NOT NULL` on every tenant-owned table**, included in composite unique constraints and leading the primary access indexes; RLS enabled on all tenant tables; enums enforced by `CHECK`/enum types; soft-delete via `deleted_at` where retention requires it, with a purge job.

### J.1 Entities

| Entity | Key columns (beyond id/timestamps) | Relationships | Constraints & indexes | Retention |
|---|---|---|---|---|
| **users** | `email` (citext), `email_verified_at`, `password_hash` (nullable for OAuth-only), `display_name`, `mfa_enabled`, `status`, `last_login_at` | 1—N memberships, sessions, oauth_identities | `UNIQUE(lower(email))`; index on `status` | Until deletion request; then purge after grace |
| **user_sessions** (and `oauth_identities`, `mfa_credentials`, `recovery_tokens`) | `user_id`, `session_hash`, `ip`, `ua`, `expires_at`, `revoked_at`; tokens: `token_hash`, `purpose`, `expires_at`, `used_at` | N—1 users | `UNIQUE(session_hash)`; index `(user_id, revoked_at)`; token hashes only, never raw | Sessions: expiry + short tail; tokens: delete after expiry |
| **organizations** | `slug` (unique), `name`, `kind` (personal/team), `plan_id`, `settings` (jsonb: require_mfa, ai_enabled…), `status` | 1—N memberships, projects, subscriptions, etc. | `UNIQUE(slug)`; check slug format | Until org deletion + grace |
| **memberships** | `org_id`, `user_id`, `role` (owner/admin/member/viewer), `invited_by`, `joined_at` | N—1 org, N—1 user | `UNIQUE(org_id, user_id)`; **DB-level guard preventing zero owners** (trigger/constraint at txn commit) | Life of membership; event copy in audit |
| **invitations** | `org_id`, `email`, `role`, `token_hash`, `expires_at`, `accepted_at`, `revoked_at` | N—1 org | `UNIQUE(org_id, lower(email)) WHERE pending` | Purge after expiry + tail |
| **projects** | `org_id`, `name`, `source_kind` (github/upload/address), `settings` (jsonb: paths, framework, gating policy), `archived_at` | N—1 org; 1—N scans, repo links | `UNIQUE(org_id, name)` (active); index `(org_id, archived_at)` | Per plan retention; archived → purge schedule |
| **repository_integrations** | `org_id`, `project_id`, `provider`, `installation_id`, `provider_repo_id` (numeric, **not name**), `full_name`, `default_branch`, `status`, `permissions_snapshot`, `last_synced_at` | N—1 project | `UNIQUE(project_id, provider, provider_repo_id)`; index `(provider, installation_id)` | Removed on disconnect (keep audit event) |
| **chains** (platform config, non-tenant) | `chain_key`, `family`, `chain_id`, `supported_analysis`, `enabled` | — | `UNIQUE(chain_key)` | Config |
| **scans** (jobs) | `org_id`, `project_id`, `scan_type`, `trigger` (manual/pr/push/schedule/api), `ref`, `commit_sha`, `source_hash`, `config_hash`, `status`, `coverage` (jsonb), `tool_versions` (jsonb), `idempotency_key`, `requested_by`, `queued_at/started_at/finished_at`, `cache_of_scan_id` | N—1 project; 1—N scan_stages, scan_results | `UNIQUE(org_id, idempotency_key)`; index `(org_id, project_id, created_at DESC)`, `(status, run_after)` for the queue | Per plan retention; metadata may outlive artifacts |
| **scan_stages** | `scan_id`, `stage`, `status`, `attempt`, `started_at/finished_at`, `exit_code`, `log_ref`, `error_code` | N—1 scan | `UNIQUE(scan_id, stage, attempt)` | With scan |
| **jobs** (queue) | `org_id`, `kind`, `status`, `attempts`, `max_attempts`, `lease_expires_at`, `heartbeat_at`, `run_after`, `payload` (ids only) | refs scan | Index `(status, run_after)` partial on runnable; skip-locked polling | Completed: short tail; dead-letter: until resolved |
| **scan_results** | `org_id`, `scan_id`, `summary` (counts by severity×confidence), `artifact_refs` (jsonb), `result_schema_version` | 1—1 scan | `UNIQUE(scan_id)` | With scan |
| **findings** | `org_id`, `project_id`, `fingerprint`, `rule_id`, `kind` (contract/wallet_signal), `title`, `severity`, `confidence`, `evidence_tier`, `current_status`, `assignee_id`, `first_seen_scan_id`, `last_seen_scan_id`, `data` (jsonb: locations, snippet, trace, provenance, explanation, remediation), `suppressed_until` | N—1 project; 1—N finding_occurrences, finding_events, remediation_records | `UNIQUE(project_id, fingerprint)`; indexes `(org_id, project_id, current_status, severity)`, `(assignee_id)`; GIN on `data` only if measured need | Per plan retention (long: findings are the product's value) |
| **finding_occurrences** | `finding_id`, `scan_id`, `commit_sha`, `location`, `confidence_at_scan`, `evidence_ref` | N—1 finding; N—1 scan | `UNIQUE(finding_id, scan_id)` | With scan |
| **finding_events** (finding history) | `org_id`, `finding_id`, `actor_id`, `event_type` (status_change, comment, assignment, suppression, severity_override…), `from_value`, `to_value`, `note`, `created_at` | N—1 finding | Append-only (no UPDATE/DELETE grants); index `(finding_id, created_at)` | Same as finding |
| **remediation_records** | `org_id`, `finding_id`, `kind` (manual_fix/pr/ai_suggestion), `commit_sha`, `pr_url`, `verification_scan_id`, `verified_at`, `verified_by`, `validated_artifact_ref` | N—1 finding | Index `(finding_id)` | Same as finding |
| **reports** | `org_id`, `scan_id`, `format`, `template_version`, `status`, `storage_key`, `content_hash`, `generated_at`, `expires_at` | N—1 scan; 1—N report_shares | `UNIQUE(scan_id, format, template_version, content_hash)` | Per plan; expires with scan artifacts |
| **report_shares** | `org_id`, `report_id`, `token_hash`, `expires_at`, `revoked_at`, `created_by`, `access_count` | N—1 report | `UNIQUE(token_hash)` | Until expiry/revoke + tail |
| **plans / entitlements_catalog** (platform) | `plan_key`, `limits` (jsonb), `features` (jsonb) | — | `UNIQUE(plan_key)`; versioned | Config |
| **subscriptions** | `org_id`, `provider`, `provider_customer_id`, `provider_subscription_id`, `plan_key`, `status`, `current_period_start/end`, `cancel_at_period_end`, `last_event_at` | 1—1 active per org | `UNIQUE(provider, provider_subscription_id)`; partial unique on active per org | Life + legal/tax retention **[U jurisdiction]** |
| **billing_events** | `provider`, `provider_event_id`, `type`, `received_at`, `processed_at`, `payload` (jsonb/raw), `status` | — | **`UNIQUE(provider, provider_event_id)`** (idempotency) | Legal/tax retention |
| **entitlement_overrides** | `org_id`, `key`, `value`, `reason`, `granted_by`, `expires_at` | N—1 org | Index `(org_id, key)` | Until expiry + audit |
| **usage_ledger** | `org_id`, `metric` (scans, compute_seconds, ai_tokens, storage_bytes, reports), `quantity`, `period`, `scan_id`, `idempotency_key` | N—1 org | `UNIQUE(org_id, idempotency_key)`; index `(org_id, metric, period)` | Billing-period + dispute window |
| **notifications** (in-app) | `org_id`, `user_id`, `type`, `payload`, `read_at` | N—1 user | Index `(user_id, read_at, created_at DESC)` | Short (e.g., months — *starting point*) |
| **notification_preferences** | `user_id`, `org_id`, `event_type`, `channel`, `enabled`, `threshold` | | `UNIQUE(user_id, org_id, event_type, channel)` | Life of membership |
| **webhook_endpoints / webhook_deliveries** | endpoint: `org_id`, `url`, `secret_ref`, `events[]`, `enabled`; delivery: `endpoint_id`, `event_id`, `attempt`, `status_code`, `next_attempt_at`, `dead_lettered_at` | 1—N | Index `(endpoint_id, created_at)`; `UNIQUE(endpoint_id, event_id, attempt)` | Deliveries: short tail |
| **api_keys** | `org_id`, `created_by`, `name`, `prefix` (indexed), `secret_hash`, `scopes[]`, `expires_at`, `last_used_at`, `last_used_ip`, `revoked_at` | N—1 org | `UNIQUE(prefix)`; constant-time compare on hash | Revoked: keep metadata for audit |
| **audit_events** | `org_id` (nullable for platform events), `actor_type/id`, `action`, `target_type/id`, `ip`, `ua`, `request_id`, `result`, `metadata`, `prev_hash/hash` | — | Append-only; partition by month when volume justifies; index `(org_id, created_at DESC)`, `(action)` | Per plan (standard vs. enterprise-extended); minimum floor set by policy |
| **model_versions** (Engine W; platform) | `name`, `task`, `artifact_uri`, `sha256`, `format`, `trained_at`, `code_git_sha`, `data_manifest_hash`, `library_versions`, `metrics` (jsonb, with split definition), `calibration_ref`, `status` | — | `UNIQUE(name, sha256)` | Keep all versions referenced by stored results |
| **wallet_entities / wallet_assessments** (Engine W) | assessment: `org_id`, `scan_id`, `chain`, `address` (normalized), `model_version_id`, `score`, `signals` (jsonb with explicit nulls), `evidence` | N—1 scan | Index `(org_id, chain, address, created_at DESC)` | Per plan |

### J.2 Relationship overview

```mermaid
erDiagram
  USERS ||--o{ MEMBERSHIPS : has
  ORGANIZATIONS ||--o{ MEMBERSHIPS : has
  ORGANIZATIONS ||--o{ PROJECTS : owns
  PROJECTS ||--o{ REPOSITORY_INTEGRATIONS : links
  PROJECTS ||--o{ SCANS : runs
  SCANS ||--o{ SCAN_STAGES : records
  SCANS ||--|| SCAN_RESULTS : produces
  PROJECTS ||--o{ FINDINGS : tracks
  FINDINGS ||--o{ FINDING_OCCURRENCES : "seen in"
  SCANS ||--o{ FINDING_OCCURRENCES : contains
  FINDINGS ||--o{ FINDING_EVENTS : history
  FINDINGS ||--o{ REMEDIATION_RECORDS : fixes
  SCANS ||--o{ REPORTS : renders
  REPORTS ||--o{ REPORT_SHARES : shares
  ORGANIZATIONS ||--o| SUBSCRIPTIONS : bills
  ORGANIZATIONS ||--o{ USAGE_LEDGER : consumes
  ORGANIZATIONS ||--o{ API_KEYS : issues
  ORGANIZATIONS ||--o{ AUDIT_EVENTS : logs
  ORGANIZATIONS ||--o{ WEBHOOK_ENDPOINTS : configures
  USERS ||--o{ NOTIFICATIONS : receives
```

### J.3 Integrity rules worth enforcing in the database (not only in code)

- No cross-org references: composite foreign keys including `org_id` (e.g., `findings(org_id, project_id)` → `projects(org_id, id)`).
- `finding_events` and `audit_events` are append-only (revoke UPDATE/DELETE).
- Last-owner invariant; unique active subscription per org.
- `billing_events` unique constraint is the idempotency backstop.
- `severity`, `confidence`, `evidence_tier`, `status` constrained to allowed values; AI-only (`E0`) findings cannot have `confidence='confirmed'` (CHECK).

### J.4 Retention policy (starting points — owner/legal to confirm)

| Data class | Default | Notes |
|---|---|---|
| Source archives / sandbox workdirs | Delete sandbox immediately; retain stored source per plan retention | Customer source is the most sensitive data held |
| Scan metadata, findings, history | Per-plan retention window (Free short … Enterprise configurable) | Findings history is core value; deletion by org request supported |
| Reports and share links | Expire with scan artifacts; links have their own expiry | Revocation immediate |
| Logs (app) | Short (e.g., weeks) — no source code present | Redaction enforced |
| Audit events | Standard retention for all; extended/exportable for Enterprise | Floor set by policy |
| Billing records | As required by tax/accounting law **[U jurisdiction]** | |
| Backups | Fixed rolling window; deletions age out | Stated in privacy policy |
| Account deletion | Grace period, then purge of PII and tenant data; keep minimal audit/billing records required by law | Documented workflow with checklist |

### J.5 Migrations and preserving existing data

- **There is no existing database.** The entire schema is a new baseline migration (`0001`), applied via Alembic under a migration role. Subsequent changes use expand → migrate → contract.
- **Existing assets to preserve (not "data migration" in the DB sense):**
  - `exported_models/*` and `model_registry.json`: **register** in `model_versions` with computed SHA-256 and `status='legacy_unvalidated'`; do **not** serve them in production. Keep only as test fixtures or archive. New models replace them under P0-04.
  - `Dataset/` (external): document provenance, license, and checksums in a data manifest; never commit raw datasets.
  - Notebook, visualizations, notes: retain as research artifacts, marked non-production.
  - Tests: carry over into the new test layout (P0-10).
- **Breaking changes and migration risks:**

| Change | Break | Mitigation |
|---|---|---|
| `/predict/risk` response loses fabricated fields (`gnn_score`, `anomaly_score`, `confidence`, per-chain family) | Any consumer relying on them | Version the API (`/v1`); deprecate old paths with a notice; **do not preserve fabricated values for compatibility** |
| Unsupported chains return `422` | UI dropdown and any scripts using SOL/XMR/XRP/ETH/USDT/LTC | Remove from UI; document supported set |
| Removal of `deployment/model/` duplicate | Compose/Render builds | Update build contexts in the same change; verify with CI image build |
| Moving `src/` into a library package | Import paths | One-time import rewrite; keep thin shim only if external users exist **[U]** |
| Tier thresholds unified server-side | Visual risk labels may change | Document; derive from server value only |
| License change (if any) | Third-party users of the current non-commercial terms | Owner decision D-2; do not apply retroactively without legal advice |

---

## K. Testing and Quality Assurance

### K.1 Honesty rules for testing (apply to humans and coding agents)

1. **Report what was actually run.** Every status report lists: command, pass/fail/skip/error counts, and the reason for every skip. Never write "all tests pass" without having executed them in the same session; never summarize skipped tests as passed.
2. **A skipped test for a missing dataset or service is a gap, not a pass.** Provide small committed deterministic fixtures so core logic is always tested; reserve dataset-dependent tests for a clearly separate, named job.
3. **No vacuous assertions** (e.g., metrics `>= 0.0`). Assertions must be able to fail meaningfully.
4. **Failing or flaky tests are reported, not deleted or weakened,** unless the test is demonstrably wrong and the change is explained.
5. **Coverage numbers are a diagnostic, not a goal;** behavior-based criteria below govern.
6. CI publishes test, coverage, and security-scan artifacts for every merge.

### K.2 Test layers

| Layer | Scope | Tooling (suggested) | Runs |
|---|---|---|---|
| **Unit** | Pure logic: fingerprints, severity/confidence mapping, RBAC policy, state machine, entitlement resolution, quota math, validators, report lint, ML feature code | pytest (backend), Vitest (frontend) | Every commit |
| **Integration** | API + real PostgreSQL (RLS on) + object-store emulator + queue; GitHub/billing/AI providers via contract-tested fakes | pytest + containers | Every PR |
| **End-to-end** | Browser flows (§F.4) against a seeded stack | Playwright | PR (smoke) + nightly (full) |
| **Security** | Authz matrix, tenant isolation, SSRF, XSS, CSRF, upload hostility, sandbox containment, prompt injection | pytest + dedicated corpora; SAST/DAST | PR + nightly |
| **Regression / quality** | Benchmark corpus (§I.5), golden reports, API contract (OpenAPI diff) | pytest, snapshot tests | PR for touched areas; full nightly |
| **Performance / load** | Scan throughput, queue latency, API p95 under load, large-repo behavior | k6/Locust (suggested) | Pre-release + scheduled |
| **Accessibility** | axe checks + manual keyboard/screen-reader passes | axe-core, Playwright | PR + pre-release |
| **Resilience / chaos** | Kill workers mid-job, DB failover, provider outages, clock skew | Scripted | Pre-release |

### K.3 Required test suites (specific cases)

**Multi-tenant isolation (blocker for launch)**
- Generate the list of all routes from OpenAPI; for each route taking an id, call it as a user/API key of org B against org A's resource → expect `404` (or `403` only for documented cases); no data in body or timing-obvious differences.
- Direct SQL tests: with `app.org_id` set to B, `SELECT/UPDATE/DELETE` on A's rows returns/affects zero rows for **every** tenant table (table list discovered from `information_schema` so new tables can't be missed).
- Storage: signed URL for A's object is unusable under B's session; key guessing fails.
- Jobs: a payload altered to point at A's scan from B's org is rejected by the worker.
- Caches/search keys include org; cached A response is never served to B.
- Webhooks/notifications never contain other orgs' data.
- Removing a member revokes access on the next request (no stale permission).

**Authentication & sessions:** registration, verification, login throttling, reset flow (single-use, expiry, no enumeration, session invalidation), MFA enrollment/challenge/recovery, cookie attributes, session fixation, CSRF forgery attempts, password-hash parameters, OAuth state/PKCE handling.

**Scan reliability:** happy path per supported framework; compile failure → `partial/failed` with errors, never silent success; tool timeout; OOM kill; worker crash and lease reclaim → exactly-once result recording; idempotent resubmission; cache hit labeling; quota reserve/release under concurrency (N parallel requests cannot exceed quota); cancel mid-run; large-but-legal repo; over-limit repo rejected.

**Billing webhooks:** valid signature accepted; bad signature/timestamp rejected; **duplicate event ignored**; out-of-order events converge to the correct state; partial failure mid-processing is retried safely; each lifecycle state maps to the right entitlements; downgrade over limits → read-only behavior; provider outage doesn't corrupt state; replay tooling works.

**Background jobs:** lease/heartbeat/expiry; retries with backoff; poison quarantine; fair scheduling across orgs; scheduler leader election (no double-fire); graceful shutdown.

**File uploads:** zip bomb, zip-slip, symlink/hardlink escape, nested archives, huge file counts, deep paths, wrong content-types, empty/corrupt archives, unsupported encodings, path traversal in names, extreme filenames, concurrent uploads.

**Report generation:** golden files for HTML/JSON/PDF/SARIF; JSON Schema validation; **XSS and template-injection payloads** in contract names, comments, finding text, project names; share-link expiry/revocation; limitations block present (generator fails if absent); banned-phrase lint; very large reports; PDF renderer SSRF test (renderer cannot fetch internal URLs).

**AI failures and abuse:** provider timeout, 429, 5xx, malformed JSON, schema violations, truncated output, **hallucinated locations** (rejected), extremely long input (truncation disclosed), provider disabled by org policy, circuit breaker open → scan still completes with a coverage note; **prompt-injection corpus** cannot suppress/downgrade findings, cannot leak system prompt, cannot change severities.

**Sandbox containment (run in CI):** hostile fixture attempts — outbound network in the offline phase, metadata-service access, reading host paths/`/proc`, fork bomb, disk fill, symlink escape, writing outside scratch, long-running process, Foundry `ffi` attempt, malicious `hardhat.config.js` — all must be contained and the scan must fail safely with a clear error.

**Known vulnerable and secure samples:** per §I.5, with expected detections and expected non-detections per class; patched-pair tests for verification/regression logic.

**Engine W (if retained):** feature-contract tests (`looped` etc.), scaler applied for scaled models, model-selection determinism, artifact-hash refusal on tampering, grouped/temporal split evaluation reproducible with a fixed seed, no synthetic fallback outside explicit test mode, unsupported chain → 422, known-address list uses exact match and is labeled as a lookup (not a model output).

**Frontend:** control-inventory e2e (F.2), a11y checks, error/empty/loading state snapshots, no `innerHTML` lint, CSP violation detector, responsive snapshots.

### K.4 Measurable acceptance criteria *(starting points — the owner may tighten, not loosen without a recorded reason)*

| Area | Criterion |
|---|---|
| Tenant isolation | 100% of tenant routes and tables covered by the generated isolation suite; **zero** cross-tenant reads/writes in the suite |
| Authz | Role × route matrix test passes with zero unexpected allows |
| Scan reliability | On the benchmark corpus: ≥ 99% of scans reach a terminal state (success/partial/failed) with no stuck jobs; 0 silent "success with no analysis"; crash-recovery test passes 100/100 repeated runs |
| Detection quality | Per supported class, recall on the vulnerable fixture set and false-positive rate on the clean set are **measured, recorded, and gated against the previous release** (no unexplained regression); corpus size stated |
| Billing | Webhook idempotency, ordering, and signature tests all pass; reconciliation job shows zero unexplained mismatches in staging soak |
| Reports | All formats pass golden/schema/XSS tests; limitations block present 100% |
| Security gates | No open Critical/High from SAST, dependency, container, or secret scans without a documented, time-boxed exception; independent pen test findings Critical/High closed before paid launch |
| Accessibility | Zero axe "serious/critical" violations on core flows; keyboard-only completion of §F.4 flows |
| Performance | p95 API latency and queue wait **targets set from a baseline measurement in P1** and enforced by a regression budget; documented max scan size/time per plan |
| Observability | Every request/job traceable by id; alert for each documented failure mode fires in a staged drill |

### K.5 Repairs to the existing test suite (feeds P0-10)

- Replace `>= 0.0` assertions with meaningful ones (e.g., held-out metric floors on a deterministic synthetic-but-separable fixture; feature-contract assertions).
- Add tests documenting the **removed** behaviors: `/predict/risk` must not emit `gnn_score`/`anomaly_score`/`confidence` unless produced by real inference; substring address matching must not exist.
- Add API negative tests: oversize body, invalid JSON → 400, wrong types → 422, unsupported chain → 422, malformed addresses incl. checksum failures.
- Reconcile the duplicated `tests/` trees into one.
- Remove `npm test` reference to the nonexistent `test_website.js` or implement it.
- Ensure the run command and its **actual output** are recorded when reporting results (K.1).

---

## L. Deployment and Operations

Document only — no files are created by this plan; these are requirements for the implementing sessions.

### L.1 Environment configuration

- Separate environments: **local**, **CI/preview**, **staging** (production-like, synthetic data, own secrets), **production**.
- Configuration via environment variables validated at startup by a typed settings object; the process **refuses to start** with missing/invalid required settings or insecure production values (e.g., debug on, wildcard CORS).
- Secrets from a secrets manager at runtime; never baked into images or committed.

### L.2 `.env.example` requirements (names/purpose only; no real values)

The future `.env.example` must list every variable with a comment, safe placeholder, and `required/optional` marker, and contain **no real credentials**. Minimum set:

| Group | Variables (names are proposals) |
|---|---|
| Core | `APP_ENV`, `APP_BASE_URL`, `API_BASE_URL`, `ALLOWED_ORIGINS`, `LOG_LEVEL`, `SECRET_KEY` (placeholder), `SESSION_COOKIE_DOMAIN`, `TRUSTED_PROXY_CIDRS` |
| Database | `DATABASE_URL` (app role), `DATABASE_MIGRATION_URL` (migration role), `DB_POOL_SIZE`, `DB_STATEMENT_TIMEOUT_MS` |
| Redis | `REDIS_URL` |
| Storage | `STORAGE_BACKEND`, `S3_ENDPOINT`, `S3_BUCKET_SOURCES`, `S3_BUCKET_REPORTS`, `S3_BUCKET_MODELS`, `S3_REGION`, credentials via role/secret manager |
| Auth | `OAUTH_GITHUB_CLIENT_ID/SECRET`, `PASSWORD_HASH_PARAMS`, `SESSION_IDLE_TIMEOUT`, `SESSION_ABSOLUTE_TIMEOUT`, `MFA_ISSUER` |
| GitHub App | `GITHUB_APP_ID`, `GITHUB_APP_PRIVATE_KEY` (secret ref), `GITHUB_WEBHOOK_SECRET` |
| Billing | `BILLING_PROVIDER`, `BILLING_API_KEY`, `BILLING_WEBHOOK_SECRET`, price/plan id mapping |
| Email | `EMAIL_PROVIDER`, `EMAIL_API_KEY`, `EMAIL_FROM` |
| AI | `AI_PROVIDER`, `AI_API_KEY`, `AI_MODEL_ID`, `AI_MAX_TOKENS_PER_SCAN`, `AI_ENABLED_DEFAULT` |
| RPC | `RPC_PROVIDER_*` keys per chain (gateway only), `RPC_TIMEOUT_MS`, `RPC_MAX_RESPONSE_BYTES` |
| Sandbox | `SANDBOX_RUNTIME`, `SANDBOX_CPU_LIMIT`, `SANDBOX_MEM_LIMIT_MB`, `SANDBOX_TIMEOUT_S`, `SANDBOX_IMAGE_DIGEST`, `PACKAGE_MIRROR_ALLOWLIST` |
| Limits | `MAX_UPLOAD_MB`, `MAX_UNCOMPRESSED_MB`, `MAX_FILES`, default quotas |
| Observability | `OTEL_EXPORTER_OTLP_ENDPOINT`, `ERROR_TRACKER_DSN`, `METRICS_ENABLED` |
| Admin | `ADMIN_ALLOWED_CIDRS`, `ADMIN_REQUIRE_MFA` |
| Engine W | `MODEL_MANIFEST_URI`, `MODEL_MANIFEST_PUBKEY` (or hash pin) |

### L.3 Database setup and migrations

- Roles: `owner/migrator` (schema changes), `app` (RLS enforced, no BYPASSRLS, no DDL), `readonly` (support/analytics, RLS-respecting).
- Alembic migrations run as a **release step before** new app version receives traffic; backwards-compatible (expand/contract); each migration tested on a copy of production-shaped data; large-table changes use online techniques.
- Seed data (`plans`, `chains`, rule metadata) via idempotent migrations/fixtures, not manual SQL.

### L.4 Containerization

| Image | Contents | Notes |
|---|---|---|
| `api` | FastAPI app only | Non-root, read-only FS, pinned base **digest**, healthcheck |
| `worker-analysis` | Pinned solc manager, analyzers, Foundry, Node (for sandboxed dependency phase) | **Runs only inside the sandbox runtime;** heavy image, built reproducibly; no cloud credentials |
| `worker-ml` | Engine W inference + verified model loader | Smaller; separate from analysis |
| `worker-report` | Renderer (HTML→PDF) | Hardened; no outbound network except none/allowlist; treat content as untrusted |
| `worker-notify` / `scheduler` | Delivery and cron | SSRF-hardened egress proxy |
| `web` | Static SPA behind CDN | No server runtime needed |

Single dev Compose (one source of truth) replaces the two current Compose files (V-23, V-24).

### L.5 CI/CD

Pipeline stages (each blocks merge/deploy on failure):
1. **Lint/format/type-check** (Python, TypeScript); commit hygiene.
2. **Unit + integration tests** with real Postgres/RLS.
3. **Security:** SAST, dependency audit, secret scan, IaC/container scan, license check.
4. **Build** reproducible images; generate **SBOM**; sign images; push by digest.
5. **E2E smoke** against an ephemeral/preview stack; sandbox-containment and tenant-isolation suites.
6. **OpenAPI breaking-change check**; migration dry-run on a schema snapshot.
7. **Deploy to staging** automatically; **production** by approval with progressive rollout.
8. **Post-deploy checks:** health/readiness, synthetic scan, error-rate guard with **automatic rollback** trigger.

Branch protection: required reviews, required checks, no force-push to `main`, signed commits/tags if adopted. Releases are **tagged** (resolving the "v1.2.0" ambiguity) with a changelog.

### L.6 Health checks

- `GET /healthz` — liveness (process up).
- `GET /readyz` — readiness: DB reachable, migrations at expected version, object store reachable, queue operational, required config loaded. Fails closed.
- Worker **heartbeat** metrics; scheduler leader status; a **synthetic scan** canary running on a schedule.
- Dependency status (GitHub, billing, AI, RPC) reported as *degraded* indicators without failing readiness for non-critical providers.

### L.7 Logging and error tracking
Per §G.12. Retention short; redaction tested; error tracker with release tags and PII scrubbing; log access audited.

### L.8 Monitoring and alerting (starting thresholds; tune after baselines)

| Alert | Condition (starting point) |
|---|---|
| API errors | 5xx rate above threshold for several minutes |
| Latency | p95 above budget |
| Queue health | Oldest runnable job age above threshold; queue depth growth |
| Stuck scans | Scans non-terminal beyond max duration |
| Worker health | No heartbeat; repeated sandbox OOM/timeouts spike |
| Sandbox security | Any detected egress attempt, escape indicator, or red-team canary failure (page immediately) |
| Auth abuse | Spike in failed logins / reset requests |
| Billing | Webhook processing lag or failures; reconciliation mismatch |
| AI | Error rate/latency/token-spend anomaly; claim-verification mismatch spike |
| Webhooks | Dead-letter growth |
| Data | Backup job failure; replication lag; disk/connection saturation |
| Cost | Compute/AI spend anomaly per org (abuse signal) |
| Certificates/secrets | Expiry within window; rotation overdue |

### L.9 Backups and restoration
Per §G.14. Add: backup success alerting; quarterly restore drill with a written result; documented, tested **runbook** for PITR to a timestamp; verify object-store version recovery.

### L.10 Deployment and rollback procedures

- **Deploy:** run migrations (expand phase) → roll out new image gradually (canary/rolling) → verify health + synthetic scan → complete rollout → later contract migration.
- **Rollback:** redeploy the previous image digest (migrations are backward-compatible so this is safe); feature flags can disable new behavior instantly; **database restore is a disaster-only path.**
- **Pause switches:** global "stop accepting scans" and per-org kill switch available to on-call.
- **Release notes** and customer-facing change log for behavior changes (especially anything affecting findings/severity).

### L.11 Production security configuration
TLS ≥ 1.2 with HSTS; secure headers and CSP; private networking for DB/Redis/workers; no public object buckets; least-privilege IAM per component; egress restricted per component (sandbox: none/allowlist proxy); container hardening (non-root, read-only, dropped caps, seccomp); WAF/CDN rate limiting in front of API; admin surface IP-restricted + MFA; automatic security-patch cadence for base images; secrets rotation schedule; separate cloud accounts/projects for staging vs production.

---

## Implementation Roadmap

**How to read this.** Four phases, ordered by dependency, security risk, and business value. Estimates are **relative complexity only** — *Small* (days of focused work for one engineer), *Medium* (about a week or two), *Large* (several weeks), *Extra Large* (a multi-person, multi-week effort with design risk). They are **not delivery dates and are not guaranteed**; unknowns (§Appendix C) can move any of them. Under product option A (§2).

### Progress & Effort Accounting (as of 2026-10-16)

> [!NOTE]
> **Illustrative Weighting, Not a Schedule**: Complexity points represent relative engineering effort weights: Small ($S = 1\text{ pt}$), Medium ($M = 2\text{ pts}$), Large ($L = 4\text{ pts}$), Extra Large ($XL = 8\text{ pts}$). They are not calendar days, delivery dates, or guaranteed timelines. Project progress cannot be summarized by a single percentage: critical-path governance blockers (P0-01 licensing and scope decisions D-1/D-2/D-10), dependency gates, and unstarted multi-week Extra Large systems determine actual delivery viability.

| Milestone / Phase | Total Tasks | Tasks Completed | Tasks Open | Task Size Composition | Phase Effort Arithmetic | Effort Points Total | Effort Points Done |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **P0 (Foundation & Fixes)** | 14 | 3 (`P0-02`, `P0-03`, `P0-04`) | 11 (`P0-01`, `P0-05`–`P0-14`) | 1S, 9M, 4L | $1\times 1 + 9\times 2 + 4\times 4$ (+1 pt buffer) | **36 pts** | 8 pts (P0-02: 2, P0-03: 2, P0-04: 4) |
| **P1 (Core SaaS MVP)** | 19 | 0 | 19 | 1S, 8M, 8L, 2XL | $1\times 1 + 8\times 2 + 8\times 4 + 2\times 8 = 1 + 16 + 32 + 16$ | **65 pts** | 0 pts |
| **P2 (Scale & Integrations)**| 11 | 0 | 11 | Phase 2 sizing | Per-task allocation | **40 pts** | 0 pts |
| **P3 (Enterprise / Defense)**| 9 | 0 | 9 | Phase 3 sizing | Per-task allocation | **42 pts** | 0 pts |
| **Total Roadmap** | **53** | **3** | **50** | — | $36 + 65 + 40 + 42$ | **183 pts** | **8 pts** |

> [!IMPORTANT]
> **Key Progress Realities**:
> 1. **D-1, D-2, D-10 DECIDED by Owner (2026-10-16)**: Option B selected (Engine C is the product; Engine W is research-only). Remaining decisions (D-3 through D-9) keep Appendix B defaults and remain open until their tasks start.
> 2. **Tasks Dropped by Option B**:
>    - `P0-05` (Engine W safe loading, 2 pts): **DROPPED**.
>    - `P0-06` (Interim demo hardening): **REPLACED with "retire the demo"** (take down deployed Render service and website demo).
>    - `P2-09` (Engine W v2, 8 pts): **DROPPED**.
>    - Active roadmap scope: 50 active tasks (3 completed, 47 open), 172 active points (8 completed).
> 3. **Effort Skew & Extra Large Tasks**: The raw count of completed tasks (3 of 50 active tasks, 8 of 172 active points) reflects initial stabilization only. The remaining roadmap contains multiple **Extra Large (8 pts)** systems (`P1-02` Contract Analysis Worker, `P1-09` Frontend App Shell, `P2-05` Dynamic Fuzzing/Fork Engine, `P3-07` Multi-Chain Engines, `P3-08` Data Governance).
> 4. **Completed Work Scope**: Work completed to date (`P0-02`, `P0-03`, `P0-04`) successfully eliminated fabricated demo outputs, repaired inference feature contracts, removed the 500-sample training cap, and delivered cryptographic, held-out evaluation evidence for Engine W under Evaluation Protocol v1.0.0.

Dependency notes: D-1/D-2/D-10 decided. `P0-13` (truth pass) and `P0-08` (repo consolidation) precede backend platform work. Security-critical items (`P0-11/12`, `P1-02`) must be complete and verified before any real customer data is accepted.

### Dependency overview

```
Owner Decisions D-1, D-2, D-10 (Option B: Contract Security Analysis SaaS)
 ├─ P0-02 → P0-06 (retire demo: suspend Render service & decommission demo serving)
 ├─ P0-03 → P0-04 (Engine W research benchmark completed; P0-05 & P2-09 dropped)
 ├─ P0-13 → P0-08 → P0-09 → P0-10 (docs truth pass → repo consolidation → CI/tests)
 └─ P0-07 → P0-14 → P0-11 → P0-12 (platform skeleton → Postgres queue → auth → tenancy)
          └─────────────────────────────────────▶ P1-* (Engine C SaaS MVP)
P1-01 → P1-02 (Engine C Worker) → P1-03 → P1-04/05 ; P1-06 → P1-07 → P1-08 ; P1-09 integrates UI
P2-* builds on P1-02/03/05/11 ; P3-* on P2 and real customer demand
```

---

## P0 — Foundation and Critical Fixes

Goal: honest, stable, tested baseline; durable scanning and persistence; authentication, authorization, and tenant isolation in place.

### P0-01 Resolve licensing, product scope, and key technology decisions — **Small**
- **Priority:** P0 (blocker)
- **Business value:** Prevents building a commercial product the license forbids; fixes direction.
- **Depends on:** owner/legal input.
- **Steps:** decide D-1…D-10 (Appendix B); obtain written permission/relicense per the current license terms (owner is the copyright holder) and record the outcome; verify BitcoinHeist and Elliptic dataset terms for commercial use of data **and trained models**; fix the README/LICENSE contradiction; tag the current state (e.g., `v1.0.0-research`) so "v1.2.0" is defined going forward.
- **Acceptance:** written decisions recorded in the repo; `LICENSE` and README agree; dataset-license findings documented (including "unknown" outcomes).
- **Security:** none directly; licensing/legal risk control.

### P0-02 Remove fabricated outputs and the client simulation — **Medium**
- **Status:** **COMPLETED** (V-01, V-02, V-03, V-04, V-21a, V-21b closed; uncalibrated score labeling and semantics added; clean tests passing across both root and deployment/model trees; dual-tree parity verified with `diff -r`).
- **Priority:** P0 (critical integrity fix; V-01–V-04, V-21, V-33)
- **Business value:** Restores trustworthiness; removes false-attribution risk (naming addresses as "Locky").
- **Depends on:** none (do first).
- **Steps:** delete `is_known_ransomware` substring logic; delete derived `gnn_score`/`anomaly_score`/`confidence`/per-chain family generation; response includes only signals actually computed, with `null` for the rest; if a known-bad-address list is desired, implement it as an **exact-match lookup against a documented, sourced dataset** reported as `evidence_type: "address_list_match"` with source and date — never as model output; return `422 unsupported_chain` for anything but supported chains; remove `simulateThreatAssessment` and the silent fallback from `app.js` (show an error state); remove the model-selector options that do nothing; do **not** merge `feature/multi-chain-serving` (close/archive the branch with a note).
- **Acceptance:** tests prove no fabricated fields appear; UI on API failure shows an explicit error; `grep` for the hardcoded fragments returns nothing; unsupported chains rejected.
- **Security:** reduces misinformation risk; response schema validated (also helps V-19).

### P0-03 Fix Engine W inference correctness — **Medium**
- **Status:** **COMPLETED** (V-05, V-06, V-07 closed; strict typed feature contract with validation; manifest-driven feature scaling for LR and MLP; deterministic tier mapping with structured 503 errors and deprecations; 31/31 tests passing across both trees with diff -r zero).
- **Priority:** P0 (V-05, V-06, V-07)
- **Business value:** Makes the one real model path return meaningful results.
- **Depends on:** P0-02.
- **Steps:** define a single typed feature contract (`looped`, `length`, `weight`, `count`, `neighbors`, `income`, optional `year/day`) and reject requests missing required features rather than defaulting silently; rename/alias `loop`→`looped` at the API boundary with a deprecation note; apply the stored scaler for models trained on scaled data (carry the scaler **inside each artifact** so it can't be forgotten); replace substring tier selection with an explicit mapping `tier → model name`, failing loudly if absent; surface `model_version`, `feature_contract_version`, and `inputs_defaulted: []` in responses.
- **Acceptance:** tests: scaled models produce identical scores offline vs. via API; `looped` change alters output; selecting a missing tier returns a clear error; response lists any defaulted inputs (target: none).
- **Security:** strict input validation; no silent coercion.

- **Status:** **COMPLETED (EVALUATION EXECUTION & EVIDENCE)** (Evaluation Protocol v1.0.0, Amendments 1–6 fully executed; Phase 1 [53 units, 78m 42s active compute, 57% of 2.30h threshold] and Phase 2 [Deep MLP, 7,937s / 2.20h active compute, 94.2% of 2.34h threshold] completed cleanly; manifests generated and validated at `artifacts/eval_full_phase1/manifest.json` and `artifacts/eval_full_phase2/manifest.json`; `exported_models/` immutability verified byte-for-byte; full evaluation report published at `docs/EVAL_REPORT_engine_w.md`; model card published at `docs/MODEL_CARD_engine_w.md`; V-09 [address-grouped & temporal held-out eval] and V-10 [synthetic fallback blocked in prod/training] closed with empirical evidence; V-08 [pipeline fixed, 500 cap removed; served artifacts remain legacy] and V-28 [model card and cryptographic provenance established, but legacy figures remain in existing docs/registry] partially closed pending P0-05/P0-06 model retirement and P0-02 doc rewrite).

> [!NOTE]
> **Phase 2 Compute & Protocol Accounting Note**:
> - **Amendment 5 Premise & Threading Diagnosis**: Amendment 5 projected CV fit time for `deep_mlp` at >7 hours based on measurements executed under default OpenMP/BLAS threading (which suffered severe OpenMP lock contention, resulting in ~48 min per fit). When pinned to single-threaded BLAS/OpenMP execution (`threads=1`), CV fits averaged **18.15 minutes per fold** ($\le 25$ min CV pacing rule: PASS).
> - **Runtime & Pacing Rule Adherence**:
>   - Temporal Deep MLP: Seed 42 fit took **833.63s (13.90 min)** ($\le 15$ min temporal rule: PASS). Total temporal across 3 seeds (seeds 42, 43, 44 fit + pred + boot): 1,928s.
>   - 5-Fold Grouped CV: Total 5-fold fit+pred took **5,444.88s** (average 1,088.98s = 18.15 min per fold, $\le 25$ min rule: PASS); bootstrap took 219.73s; total CV = 5,671.97s.
>   - Split preparation took 295.6s.
>   - Active compute time totaled **7,937s (2.20h)**, strictly below the recomputed 2.34h stop threshold (94.2% of budget). Startup was paused for 28s (16:11:56 to 16:12:24 EDT) while waiting for CPU package temperature to stabilize below 70°C.
>   - There were zero pacing violations on either the 15-minute temporal single-fit rule or the 25-minute CV fold rule.
- **Priority:** P0 (V-08, V-09, V-10, V-28)
- **Business value:** Any accuracy claim becomes defensible; enables calibration.
- **Depends on:** P0-01 (dataset terms), P0-03.
- **Steps:** remove the `min(sample_size, 500)` cap; delete synthetic fallback outside an explicit `--allow-synthetic` test flag (and make production export refuse it); evaluate on a **held-out split grouped by address** (and time-forward where the data supports it), never on training data; report precision/recall/PR-AUC **with prevalence**, confidence intervals, and a calibration curve; record lineage in `model_versions` (data manifest hash, code SHA, library versions, seed, split definition); write a **model card** (data source/license, intended use, limits, prevalence assumptions, unsupported chains); retrain Elliptic GNN properly (temporal split already correct) **only if** the GNN will be served, otherwise keep it explicitly research-only.
- **Acceptance:** training run is reproducible from a recorded command + manifest; metrics come from held-out data and are stored with the artifact; production export fails if real datasets are missing; the dashboard/README quote only these metrics.
- **Security:** dataset provenance and license checks; no customer data used for training without consent.

### P0-05 Artifact integrity and safe model loading — **DROPPED (D-1 Option B)**
- **Status:** **DROPPED by D-1 Option B** (On 2026-10-16, the repository owner decided Option B: Contract security analysis [Engine C] is the sole product offering. Engine W is retired from production serving and commercial delivery, staying in the repo as a research benchmark only. Artifact integrity manifests and safe model loading for legacy pickle models are no longer needed for commercial delivery; legacy model artifacts in `exported_models/` remain static research files only).

### P0-06 Retire the deployed demo and website demo — **Small / REPLACED (D-1 Option B)**
- **Status:** **REPLACED WITH RETIRE THE DEMO** (On 2026-10-16, per owner decision D-1 Option B, interim hardening of the legacy demo is dropped. Instead, take down the deployed demo and the website demo from the deliverable: the owner suspends the Render service; repository consolidation in P0-08 decommissions live demo serving while preserving research code, data loaders, evaluation code, tests, and documentation).
- **Priority:** P0 (Decommissioning deliverable)
- **Business value:** Eliminates live security exposure and brand confusion from hosting an unhardened research demo.
- **Depends on:** D-1 Option B.
- **Steps:** Owner suspends Render service; repo consolidation in P0-08 archives/quarantines demo assets and removes live hosting configurations; docs updated in P0-13 to state Engine W is research-only.
- **Acceptance:** Deployed Render service suspended; no public unauthenticated endpoint remains live; website demo marked retired.
- **Security:** direct mitigation of V-16/17/19/22 by retiring public endpoints.

### P0-07 Backend skeleton and persistence baseline — **Large**
- **Priority:** P0
- **Business value:** The platform all SaaS features sit on.
- **Depends on:** P0-01 (D-3 framework decision).
- **Steps:** create the API service per §G.2 (`core`, `auth` stubs, `orgs`, `scans`…); typed settings with fail-fast validation; structured JSON logging with request ids and redaction; problem+json errors; `/healthz` + `/readyz`; PostgreSQL + Alembic baseline migration for the core tables (§J) with RLS enabled; dev Docker Compose (api, postgres, object-store emulator); relocate Engine W library from `src/` as a package and expose it through the new service (replacing `model_serving.py`).
- **Acceptance:** fresh checkout → one command brings up the stack; migrations apply cleanly and are reversible in dev; API serves OpenAPI; readiness reflects DB state; old HTTP handler removed.
- **Security:** settings reject insecure production values; DB roles per L.3.

### P0-08 Consolidate repository layout and builds — **Medium**
- **Priority:** P0 (V-23, V-24, V-25)
- **Business value:** One source of truth; reproducible builds.
- **Depends on:** P0-07 layout.
- **Steps:** delete the duplicate `deployment/model/` code/tests/artifacts; single dependency definition with a **lockfile** (and hashes); fix or remove `website/requirements.txt` and mismatched README pins; one Dockerfile context per image; non-root users; remove the two redundant Compose files in favor of one dev Compose; update Render config (or its replacement) to the new layout.
- **Acceptance:** `diff` finds no duplicated source trees; CI builds each image from a clean checkout; versions in docs match lockfiles.
- **Security:** pinned digests, non-root, minimal images (V-22).

### P0-09 CI baseline — **Medium**
- **Priority:** P0 (V-26)
- **Business value:** Every later change is checked automatically.
- **Depends on:** P0-08.
- **Steps:** pipeline per L.5 stages 1–4 initially: lint/type/format, unit tests, dependency + secret + container scans, image build; branch protection on `main`; required checks; publish test/coverage artifacts.
- **Acceptance:** a PR with a failing test, a leaked fake secret, or a vulnerable pinned dependency is blocked.
- **Security:** secrets scanning and dependency audits from day one.

### P0-10 Repair the test suite and record an honest baseline — **Medium**
- **Priority:** P0 (V-27; K.5)
- **Business value:** Gives a trustworthy signal for all later work.
- **Depends on:** P0-02/03, P0-09.
- **Steps:** execute the existing suite and **record actual results** (not yet known — **[U]**); fix or remove vacuous assertions; add K.5 tests; add small committed deterministic fixtures so dataset-gated tests run in CI; merge duplicate test trees; fix/remove the nonexistent `test_website.js` reference.
- **Acceptance:** CI shows pass/fail/skip counts with reasons; no test depends on a missing dataset without being in the explicitly named "data" job.
- **Security:** negative/security API tests included.

### P0-11 Authentication and session foundation — **Large**
- **Priority:** P0
- **Business value:** Required for any multi-user or paid use.
- **Depends on:** P0-07 (and D-7).
- **Steps:** users, email verification, login, logout, password reset, sessions, throttling, CSRF protection, OAuth (GitHub), TOTP MFA scaffolding; principal middleware; audit events for auth actions.
- **Acceptance:** K.3 authentication suite passes; cookie flags verified; reset tokens single-use and expiring; no user enumeration.
- **Security:** Argon2id, throttling, rotation, session revocation; see §H.1.

### P0-12 Tenancy and authorization foundation — **Large**
- **Priority:** P0 (blocker for storing customer data)
- **Business value:** The trust boundary of the entire product.
- **Depends on:** P0-07, P0-11.
- **Steps:** organizations + memberships + roles; policy layer; `org_id` on tenant tables; **RLS policies**, non-superuser app role, per-request `app.org_id`; org-prefixed storage; generated cross-tenant isolation test harness (K.3); last-owner invariant.
- **Acceptance:** isolation suite passes with 100% route/table coverage; direct-SQL RLS tests pass; foreign resources return 404.
- **Security:** defense in depth per E.5; failing isolation tests block merges.

### P0-13 Documentation and version truth pass — **Small**
- **Priority:** P0 (V-29, V-32; R7)
- **Business value:** Removes misleading claims; reduces reputational/legal exposure.
- **Depends on:** P0-01–P0-04.
- **Steps:** rewrite README/notes/docs to state what exists, what is experimental, supported chains, honest metrics (from P0-04), license; remove "enterprise-grade", "court-ready", Streamlit and transfer-learning claims; fix badges; add a status table; define versioning and changelog policy; align version strings (`src/__init__.py`, `/health`, `package.json`).
- **Acceptance:** every claim in docs maps to code or is labeled planned; version strings consistent with the git tag.
- **Security:** honesty policy (§I.4) applies to docs too.

### P0-14 Durable job queue and scan persistence (vertical slice) — **Large**
- **Priority:** P0 ("reliable scanning and persistence")
- **Business value:** Scans survive restarts and run off the request path.
- **Depends on:** P0-07.
- **Steps:** Postgres-backed queue using `SELECT ... FOR UPDATE SKIP LOCKED` (G.4 #3, no Redis/Celery infrastructure required at this stage); `scans`, `scan_stages`, `jobs` tables; queue interface with lease/heartbeat/retry/dead-letter (G.6); worker process; first vertical slice using **Engine W** (wallet scan stored and retrievable); status API; idempotency keys; per-org concurrency cap placeholder.
- **Acceptance:** kill the worker mid-job → job completes exactly once after lease expiry; duplicate submission with the same key returns the same scan; results persist across restarts; stuck-job detector alerts.
- **Security:** payloads hold ids only; workers re-verify `org_id` ownership.

---

## P1 — Minimum Viable SaaS

Goal: a customer can sign up, add a project, run contract scans, triage findings, download reports, invite teammates, hit quotas, and pay — safely.

### P1-01 Project and repository management — **Medium**
- **Priority:** P1 · **Value:** Entry point for all scanning. · **Depends:** P0-12.
- **Steps:** project CRUD + settings (D7); ZIP upload intake (hostile-archive handling in sandbox); GitHub App registration and **read-only** repo connection via installation tokens; repo-id-based links; integration health state.
- **Acceptance:** D7 criteria; upload hostile-corpus tests pass; revoked installation shown as broken.
- **Security:** least-privilege GitHub permissions; no user PATs; short-lived tokens; archive extraction only in sandbox.

### P1-02 Contract analysis worker v1 — **Extra Large**
- **Priority:** P1 (core product) · **Value:** The differentiator and primary revenue driver. · **Depends:** P0-14, P1-01, D-4.
- **Steps:** sandbox runtime per H.2 (offline compile phase, mirror-allowlisted dependency phase, resource limits, no secrets); framework detection (Foundry/Hardhat/plain); pinned `solc` management with checksum verification; run pinned static analyzer(s); normalize to the finding schema; coverage statement; caching by `(source_hash, tool_versions, config_hash)`; red-team containment fixtures in CI.
- **Acceptance:** D1 and D2 criteria; benchmark fixtures produce expected findings for baseline classes (reentrancy, access control, unsafe low-level calls, tx.origin, delegatecall, arithmetic baseline); sandbox containment suite passes; compile failures reported as such.
- **Security:** the highest-risk component; independent review before paid launch (P1-18). Fork-PR profile defined now even if PR checks arrive in P2.

### P1-03 Findings model, fingerprints, severity/confidence rubric, remediation content — **Large**
- **Priority:** P1 · **Value:** Makes results actionable and trustworthy. · **Depends:** P1-02.
- **Steps:** finding schema (D5) enforced in DB/API; fingerprint algorithm (D10); published severity rubric + evidence tiers (D4/I.3); curated remediation text per rule; banned-phrase lint + mandatory limitations block (I.4).
- **Acceptance:** D4/D5 criteria; snippet-vs-source consistency passes on fixtures; AI-only findings capped at Low confidence (DB CHECK + test).
- **Security:** reference IDs validated against a curated list; no fabricated identifiers.

### P1-04 Findings UI and triage workflow — **Large**
- **Priority:** P1 · **Value:** Daily-use surface. · **Depends:** P1-03, P1-09 shell.
- **Steps:** findings list/detail (filters, evidence, trace, remediation), statuses/assignments/comments/suppressions with required reasons and expiry, finding_events history, permission enforcement, rescan-to-verify.
- **Acceptance:** D6 criteria; viewer cannot mutate; state machine tests pass; auto-verification respects coverage.
- **Security:** authz on every mutation; audit events for suppressions/risk acceptance.

### P1-05 Reports (HTML, JSON, PDF) — **Large**
- **Priority:** P1 · **Value:** Primary shareable output; needed by auditors/managers. · **Depends:** P1-03.
- **Steps:** versioned JSON schema (+SARIF export); escaped HTML templates; PDF renderer choice per G.4 #11 with SSRF/XSS gates; async generation; share links with expiry/revocation; mandatory limitations block.
- **Acceptance:** D11 criteria; golden/schema/XSS tests pass; generator fails without limitations/coverage.
- **Security:** hardened renderer process; random expiring tokens; report-only sharing.

### P1-06 Organization workspaces, invitations, and RBAC UI — **Large**
- **Priority:** P1 · **Value:** Team sales motion. · **Depends:** P0-12.
- **Steps:** personal org auto-creation; org switcher; invitations; role management UI; ownership transfer; last-owner protection; MFA requirement setting; audit events.
- **Acceptance:** E.3/E.4 criteria; role matrix tests; removed member loses access on next request.
- **Security:** invitation token hygiene; no privilege escalation (Admin can't modify Owners).

### P1-07 Entitlements, quotas, and rate limiting — **Medium**
- **Priority:** P1 · **Value:** Cost control and the basis for pricing tiers. · **Depends:** P0-12; introduces Redis.
- **Steps:** plans/entitlements tables; resolver with overrides; usage ledger; atomic quota reservation before enqueue; layered rate limits with headers; 429 semantics; downgrade behavior.
- **Acceptance:** E.7 criteria; concurrency test cannot exceed quota; limits changeable without deploy.
- **Security:** abuse caps on free tier; kill switches.

### P1-08 Billing integration — **Large**
- **Priority:** P1 · **Value:** Revenue. · **Depends:** P1-07, P0-01 (license), D-5.
- **Steps:** provider adapter; checkout and customer-portal flows; **signature-verified, idempotent, order-tolerant webhook processor**; subscription state machine; dunning/grace behavior; reconciliation job; admin replay.
- **Acceptance:** E.8 and K.3 billing criteria; staging soak shows zero unexplained mismatches.
- **Security:** webhook secrets in secrets manager; no card data touches ChainGuard servers; raw event retention.

### P1-09 Frontend application shell and core pages — **Extra Large**
- **Priority:** P1 · **Value:** The product people actually use. · **Depends:** P0-11/12; parallelizable with backend slices.
- **Steps:** SPA scaffolding (framework per D-8), design system from existing tokens, routing, auth flows, org switcher, pages per F.3 (dashboard, projects, scan submission/progress, findings, history placeholder, reports, team, usage/billing, settings/API keys, notifications), loading/error/empty states, a11y baseline, control-inventory e2e test, CSP, runtime config (no hardcoded URLs).
- **Acceptance:** F.2 criteria; §F.4 workflows complete end-to-end; zero live-looking dead controls; axe baseline clean.
- **Security:** no unsafe HTML sinks; CSP enforced; no secrets in bundle.

### P1-10 AI provider abstraction and guardrailed AI triage — **Large**
- **Priority:** P1 · **Value:** Faster triage/explanations; differentiator when done honestly. · **Depends:** P1-03, D-6.
- **Steps:** `LLMProvider` interface; structured-output schemas; prompt templates versioned; location verification; token budgets and caching; per-org enable/disable; failure degradation; prompt-injection corpus in CI; AI labeling in UI/reports.
- **Acceptance:** D3 criteria; injection corpus cannot suppress or downgrade; hallucinated locations dropped and counted.
- **Security:** H.3 in full; provider data policy confirmed **[U]**.

### P1-11 API keys and public API v1 — **Medium**
- **Priority:** P1 · **Value:** CI/automation adoption. · **Depends:** P0-12, P1-07.
- **Steps:** key lifecycle (hashed, scoped, expiring, revocable); `/v1` resources for projects/scans/findings/reports; OpenAPI publication; idempotency; pagination; rate limits; docs and examples.
- **Acceptance:** D13 criteria; isolation suite covers key auth; keys absent from logs.
- **Security:** keys never accepted via query string; constant-time compare; scope enforcement tests.

### P1-12 Notifications v1 (in-app and email) — **Medium**
- **Priority:** P1 · **Value:** Brings users back; supports security workflows. · **Depends:** P0-12.
- **Steps:** event catalog; preferences; in-app inbox; transactional email with provider adapter; templates escaped; unsubscribe/preferences where legal; delivery logs.
- **Acceptance:** D12 (non-webhook) criteria; disabled notifications never sent; templates safe against injection.
- **Security:** no sensitive finding details in email by default (link in-app); SPF/DKIM/DMARC configured.

### P1-13 Observability baseline — **Medium**
- **Priority:** P1 · **Value:** Operability and faster incident response. · **Depends:** P0-07.
- **Steps:** OpenTelemetry traces/metrics, dashboards, error tracker, log redaction tests, alerts per L.8 for core failure modes, synthetic scan canary.
- **Acceptance:** each alert verified in a staged drill; request/job traceable end to end; redaction test finds no secrets/source in logs.
- **Security:** telemetry access control and PII scrubbing.

### P1-14 Audit logging v1 — **Medium**
- **Priority:** P1 · **Value:** Accountability; enterprise prerequisite. · **Depends:** P0-12.
- **Steps:** append-only `audit_events` with hash chain; instrument action classes in H.1; in-app viewer for admins; retention job.
- **Acceptance:** every listed action class emits an event (tests); UPDATE/DELETE denied at DB level; chain verification script passes.
- **Security:** audit tampering controls; access restricted by role.

### P1-15 Admin console v1 and support tooling — **Large**
- **Priority:** P1 · **Value:** Lets a small team support customers without DB access. · **Depends:** P1-07, P1-08, P1-14.
- **Steps:** separate admin surface (own auth, MFA, IP restriction); user/org search; read-only impersonation with consent/audit; entitlement overrides; job dashboard (retry/cancel/quarantine); suspend/kill switches; billing event viewer + replay; data export/deletion workflow.
- **Acceptance:** E.9 criteria; every admin action audited and reviewable.
- **Security:** staff MFA mandatory; least-privilege staff roles; no write impersonation.

### P1-16 Landing page and onboarding — **Medium**
- **Priority:** P1 · **Value:** Conversion. · **Depends:** P1-09 (design system), P0-13 (truthful copy).
- **Steps:** truthful landing content (capabilities, supported languages/chains, limits, security/privacy summary, sample report); onboarding checklist; sample project flagged as sample; legal pages linked (P1-19).
- **Acceptance:** F.3 landing/onboarding criteria; copy passes the banned-phrase lint; sample data visibly labeled.
- **Security:** no tracking scripts that exfiltrate user content; consent where required.

### P1-17 Staging, backup/restore, and release/rollback runbooks — **Medium**
- **Priority:** P1 · **Value:** Recoverability. · **Depends:** P0-09, P1-13.
- **Steps:** staging environment with synthetic data; PITR configured; **first restore drill** executed and documented; deploy/rollback runbooks (L.10); on-call basics.
- **Acceptance:** restore drill succeeds into an isolated environment with smoke tests; rollback rehearsed.
- **Security:** separate credentials/projects for staging; backups encrypted.

### P1-18 Security gate before paid launch — **Large**
- **Priority:** P1 (launch blocker) · **Value:** De-risks catastrophic failures (tenant leak, sandbox escape). · **Depends:** P1-02, P1-06, P1-08, P1-11.
- **Steps:** threat-model review (tenancy, sandbox, webhooks, billing, AI); independent penetration test; remediate Critical/High; publish vulnerability disclosure policy; incident-response runbooks and a tabletop exercise.
- **Acceptance:** no open Critical/High; retest evidence on file; disclosure policy live.
- **Security:** this task *is* the control.

### P1-19 Legal and policy documents (non-engineering) — **Small**
- **Priority:** P1 (launch blocker) · **Value:** Required to operate commercially. · **Depends:** P0-01.
- **Steps:** terms of service; privacy policy (incl. AI-provider data handling, retention, deletion/backups); acceptable use (scanning only code you have rights to); data processing terms if needed; automated-analysis disclaimer consistent with §I.4; subprocessors list. **Counsel review required [U].**
- **Acceptance:** documents published and linked in signup and footer; consistent with actual data flows.
- **Security:** policy/practice consistency audit.

---

## P2 — Advanced Security Product

Goal: embed in developer workflows, detect change over time, validate findings dynamically, and close the remediation loop.

### P2-01 GitHub App pull-request workflow, checks, and SARIF — **Large**
- **Priority:** P2 · **Value:** Core retention driver; "security in the PR". · **Depends:** P1-01, P1-02, P1-03, P2-02 (baseline diff).
- **Steps:** webhook receiver with signature verification and delivery dedupe; PR-triggered scans (head vs base); Check Runs with annotations and summary; optional PR comment; SARIF upload to code scanning; per-project gating policy (new findings ≥ severity/confidence); supersede/cancel stale runs; fork-PR strict profile.
- **Acceptance:** D8 criteria; forged/replayed webhook rejected; fork PR cannot reach secrets (hostile fixture); status always reflects latest commit.
- **Security:** least-privilege App permissions; token handling; fork isolation; rate-limit handling.

### P2-02 Scan history, baselines, comparison, and regression detection — **Medium**
- **Priority:** P2 · **Value:** Enables gating and trend reporting. · **Depends:** P1-03.
- **Steps:** baseline selection; comparison API/UI; new/fixed/persisting/regressed classification; tool-version change annotation; trend charts; Engine W score history with `model_version`.
- **Acceptance:** D10 criteria incl. line-shift stability test; tool upgrades flagged.
- **Security:** comparisons strictly org-scoped.

### P2-03 Continuous scanning (schedules and push triggers) — **Medium**
- **Priority:** P2 · **Value:** Ongoing coverage without manual effort. · **Depends:** P1-02, P1-07.
- **Steps:** durable scheduler with leader election; per-project schedules and push triggers with debounce; concurrency/quota awareness; failure backoff and notification.
- **Acceptance:** schedules survive restarts and don't double-fire with multiple instances; quota exhaustion pauses with notification.
- **Security:** schedule creation limited by role; abuse caps.

### P2-04 Deployed-contract monitoring — **Large**
- **Priority:** P2 · **Value:** Post-deployment change detection (proxy upgrades, role changes). · **Depends:** P2-03, G.11 RPC gateway, P1-12.
- **Steps:** RPC gateway with allowlists/quotas/circuit breaker; watchlist per project (address+chain); detect EIP-1967 implementation changes, ownership/role/pause events; reorg-safe confirmation; re-fetch verified source and re-scan; alert dedupe; "monitoring degraded" state.
- **Acceptance:** D9 criteria; RPC outage visible; 1,000-synthetic-event dedupe test; no claim of real-time protection anywhere in UI/docs.
- **Security:** provider keys server-side; response validation; per-org rate limits; SSRF-safe.

### P2-05 Dynamic validation: PoC execution, fuzzing, fork simulation — **Extra Large**
- **Priority:** P2 · **Value:** Raises precision via E3 evidence; strongest differentiator vs. pattern-only tools. · **Depends:** P1-02, G.11, P1-10 (for draft PoCs).
- **Steps:** Foundry-based PoC/invariant execution in the sandbox; templated invariants per protocol type; fuzz campaigns with time/seed recorded; fork simulation at pinned block through the RPC gateway (read-only); store re-runnable artifacts; promote evidence tier to E3 only on executed reproduction; AI-drafted PoCs treated as untrusted code until executed in the sandbox.
- **Acceptance:** for fixtures in classes with PoC support, E3 artifacts are produced and re-run identically; failed PoCs do **not** change a finding's tier; sandbox containment suite still passes with dynamic stages.
- **Security:** most dangerous execution surface (generated + project code); stricter limits; no network except the read-only gateway; budget caps per org.

### P2-06 Remediation workflow and fix verification — **Large**
- **Priority:** P2 · **Value:** Closes the loop; measurable outcomes. · **Depends:** P1-04, P2-01, P2-02, P2-05 (optional).
- **Steps:** link findings to PRs/commits; rescan-to-verify automation; coverage-aware auto-verification; AI patch suggestions validated by compile + project tests (+ PoC) in sandbox and labeled with exactly what was validated; optional PR creation with suggested fix as a *draft*.
- **Acceptance:** D6 verification criteria; patches never marked "validated" without executed checks; no automatic merges.
- **Security:** generated patches never run outside the sandbox; PR creation uses least-privilege App scopes and requires a human to merge.

### P2-07 Notifications v2: Slack, outbound webhooks, digests — **Medium**
- **Priority:** P2 · **Value:** Workflow integration. · **Depends:** P1-12.
- **Steps:** Slack app (scoped); HMAC-signed outbound webhooks with retries/dead-letter/replay; delivery log UI; digest scheduling; SSRF-safe URL validation.
- **Acceptance:** D12 criteria; signature verification documented and tested; private-range URLs rejected.
- **Security:** secrets per endpoint; replay window; egress proxy.

### P2-08 Advanced reporting and sharing — **Medium**
- **Priority:** P2 · **Value:** Executive and auditor use cases. · **Depends:** P1-05, P2-02.
- **Steps:** executive summary and trend sections; comparison reports; org-branded cover (name/logo only); framework mapping (e.g., to public weakness catalogs) with validated identifiers; scheduled report delivery.
- **Acceptance:** limitations block remains non-removable; mapping IDs validated against a curated list; golden tests extended.
- **Security:** share-link policy controls (org-level disable, default expiry).

### P2-09 Engine W v2: real signals end to end — **DROPPED (D-1 Option B)**
- **Status:** **DROPPED by D-1 Option B** (On 2026-10-16, the repository owner decided Option B: Contract security analysis [Engine C] is the product. Engine W stays in the repo as a research benchmark only: not served, not marketed, not part of any commercial offering. Building live Bitcoin node ingestion, peel-chain tracking, and real-time GNN inference pipelines is dropped from the roadmap).

### P2-10 Public API expansion, CLI, and CI integrations — **Medium**
- **Priority:** P2 · **Value:** Developer adoption. · **Depends:** P1-11.
- **Steps:** webhooks/management endpoints; official CLI; GitHub Action wrapper; SDK generation from OpenAPI; usage examples; backwards-compat policy enforcement in CI.
- **Acceptance:** CLI/Action run a scan in CI with an API key and fail builds per policy; breaking-change check enforced.
- **Security:** least-privilege scopes for CI keys; secrets handling docs.

### P2-11 MFA/WebAuthn and organization security policies — **Medium**
- **Priority:** P2 · **Value:** Security posture selling point; prerequisite for SSO. · **Depends:** P0-11, P1-06.
- **Steps:** WebAuthn/passkeys; org-level "require MFA", session policies, allowed OAuth providers; recovery flows; admin visibility of MFA coverage.
- **Acceptance:** policy enforcement tested (cannot bypass via API); recovery doesn't weaken MFA.
- **Security:** phishing-resistant factor support.

---

## P3 — Enterprise and Scale

Goal: meet procurement and scale requirements — **only as demonstrated customer demand and operational need justify them.**

### P3-01 SAML/OIDC SSO and SCIM provisioning — **Large**
- **Priority:** P3 · **Value:** Unlocks enterprise deals. · **Depends:** P2-11, P1-14; may use a managed IdP bridge (D-7).
- **Steps:** per-org SSO configuration; domain verification; JIT/SCIM provisioning; role mapping; enforce SSO; break-glass owner; audit events.
- **Acceptance:** SSO login/logout/error paths tested; deprovisioning revokes sessions and API keys; no SSO bypass.
- **Security:** assertion validation, replay protection, signature algorithms allowlist.

### P3-02 Advanced access control — **Large**
- **Priority:** P3 · **Value:** Large-org governance. · **Depends:** P1-06.
- **Steps:** custom roles, project-level permissions, teams/groups, approval workflows for risk acceptance.
- **Acceptance:** permission matrix generated and tested; migration from fixed roles is lossless.
- **Security:** least-privilege defaults; escalation tests.

### P3-03 Enterprise audit capabilities — **Medium**
- **Priority:** P3 · **Value:** Compliance requirements. · **Depends:** P1-14.
- **Steps:** extended retention; export API/streaming to customer SIEM; integrity verification tooling; admin access reports.
- **Acceptance:** exported chain verifies; streaming survives restarts without gaps/duplicates (or documents semantics).
- **Security:** export credentials scoped; PII minimization.

### P3-04 Operational resilience — **Large**
- **Priority:** P3 · **Value:** Reliability commitments. · **Depends:** P1-13, P1-17.
- **Steps:** multi-zone deployment; DB high availability + tested failover; DR runbook and drills; SLOs with error budgets from measured baselines; capacity planning; chaos experiments; status-page automation.
- **Acceptance:** failover drill meets chosen RTO/RPO; SLO dashboards live; game-day findings tracked.
- **Security:** DR environment equally hardened; backups cross-region encrypted.

### P3-05 Performance and scalability — **Large**
- **Priority:** P3 · **Value:** Cost efficiency and large-repo support. · **Depends:** P1-02, P1-13.
- **Steps:** worker autoscaling; warm sandbox pools; broader compile/analysis caching; queue swap if needed (G.4 #3); storage lifecycle optimization; table partitioning for high-volume tables; load tests at multiples of expected peak.
- **Acceptance:** targets from measured baselines met and regression-guarded; cost per scan tracked.
- **Security:** warm pools must not leak state between tenants (verified by tests).

### P3-06 Additional integrations — **Large**
- **Priority:** P3 · **Value:** Fits more customer toolchains. · **Depends:** P2-01, P2-07.
- **Steps:** GitLab/Bitbucket; Jira/Linear ticket sync; Slack/Teams richer apps; SIEM forwarding; each behind the existing integration interface.
- **Acceptance:** per integration: auth, webhooks/events, failure handling, isolation tests.
- **Security:** least-privilege scopes; token storage; SSRF controls.

### P3-07 Additional languages and chains — **Extra Large (each)**
- **Priority:** P3 · **Value:** Market expansion. · **Depends:** P1-02, P2-05.
- **Steps:** one at a time (e.g., Vyper, Solana/Rust, Move): toolchain evaluation, sandbox profile, benchmark corpus, detector coverage statement, support-matrix entry, **launch only when quality metrics exist**.
- **Acceptance:** per ecosystem: fixtures, measured recall/FP, documented limits; UI/API enumerations updated only at launch.
- **Security:** each new toolchain re-runs the sandbox containment suite.

### P3-08 Data governance options: data residency, BYO-key LLM, no-LLM mode, isolated deployments — **Extra Large**
- **Priority:** P3 · **Value:** Regulated/privacy-sensitive customers. · **Depends:** P1-10, P3-04; pursue only on contract demand.
- **Steps:** regional deployments with data pinning; BYO LLM key and "no-LLM" enforced mode; evaluate single-tenant/self-hosted offering and its support burden.
- **Acceptance:** per option: provable data-location behavior, tested enforcement, documented limitations.
- **Security:** key handling; strict config validation; tenant/region routing tests.

### P3-09 Compliance readiness (e.g., SOC 2-style controls) — **Large (largely process)**
- **Priority:** P3 · **Value:** Enterprise procurement. · **Depends:** P1-14, P1-18, P3-03.
- **Steps:** map existing controls (access, change management, logging, backups, incident response, vendor management); close gaps; evidence collection automation; auditor selection **[U]**.
- **Acceptance:** control matrix with evidence per control; no claims of certification until actually obtained.
- **Security:** policies must match practice.

---

## Final Acceptance Criteria

### Production-readiness checklist

Check each item only with **evidence** (test run output, drill record, scan report, or review sign-off) attached to the release.

**Functional correctness**
- [ ] No fabricated, simulated, or hardcoded-answer paths exist in API, workers, or UI (code search + tests).
- [ ] Every control in the UI performs a real action (control-inventory e2e passes).
- [ ] Core flows in §F.4 work end to end on staging with a fresh account.
- [ ] Unsupported chains/languages are rejected with clear errors; support matrix matches enforced config.

**Scan reliability**
- [ ] Scans are durable: worker crash/restart yields exactly one terminal result.
- [ ] Compile/tool failures produce `partial`/`failed` with reasons; never silent success.
- [ ] Coverage statement and tool versions appear on every result and report.
- [ ] Benchmark corpus results recorded; regressions gated; corpus limits stated.

**Data persistence**
- [ ] All state in PostgreSQL/object storage; no reliance on local container disk.
- [ ] Migrations apply and roll forward cleanly from baseline; expand/contract followed.
- [ ] Retention and deletion workflows implemented and tested.

**Authentication & authorization**
- [ ] Registration, verification, login, reset, MFA, session management tested (incl. negative cases).
- [ ] Role matrix enforced on every route; deny by default.

**Tenant isolation**
- [ ] Generated isolation suite covers 100% of routes and tables; zero cross-tenant access.
- [ ] RLS active with non-bypass app role; storage/cache/jobs/webhooks isolation tests pass.

**Security**
- [ ] Sandbox containment suite (network, metadata, FS, resources, FFI/config attacks) passes in CI and on schedule.
- [ ] Prompt-injection corpus cannot suppress/downgrade findings or leak prompts/secrets.
- [ ] SSRF, XSS, CSRF, injection, upload-hostility suites pass; CSP enforced.
- [ ] No open Critical/High from SAST/dependency/container/secret scans (or time-boxed documented exceptions).
- [ ] Independent penetration test completed; Critical/High closed with retest evidence.
- [ ] Incident-response runbooks exist and a tabletop exercise has been performed; disclosure policy published.
- [ ] Engine W artifacts verified by hash/signature before load (if Engine W is offered).

**Billing**
- [ ] Webhook signature, idempotency, ordering, and failure tests pass.
- [ ] Entitlements follow subscription state, including grace/suspension/downgrade; reconciliation shows zero unexplained mismatches.
- [ ] Taxes/invoicing handled per D-5 decision.

**Reporting**
- [ ] HTML/JSON/PDF/SARIF generate and pass golden/schema/XSS tests; limitations block mandatory.
- [ ] Share links expire/revoke correctly.

**Observability**
- [ ] Logs structured and redacted; traces link request → job; dashboards and alerts live and drill-tested.
- [ ] Synthetic scan canary and health/readiness checks operate.

**Deployment & operations**
- [ ] CI/CD pipeline enforces all gates; releases tagged with changelog.
- [ ] Staging mirrors production; rollback rehearsed; backup restore drill passed.
- [ ] Production security configuration (L.11) verified by config scan.

**Documentation & legal**
- [ ] README/docs accurately describe capabilities and limits; no unsupported claims; versions consistent.
- [ ] License/commercial rights resolved and documented (P0-01); terms, privacy policy, and acceptable-use published.
- [ ] Honesty policy (§I.4) enforced by tooling.

**Testing**
- [ ] Test reports show actual counts (pass/fail/skip with reasons); no vacuous assertions; no data-dependent skips in the main job.
- [ ] Accessibility checks pass on core flows.

### Functional MVP vs. mature enterprise SaaS

| Dimension | **Functional MVP** (end of P1) | **Mature enterprise SaaS** (P2 + selected P3) |
|---|---|---|
| Scope | Contract scans (Solidity/EVM), findings triage, reports, API keys, teams, billing | + PR checks, monitoring, dynamic validation, remediation loop, more integrations/chains |
| Trust | Honest evidence/confidence model; limitations everywhere | + E3 evidence at scale, published methodology and benchmark history |
| Tenancy/AuthZ | Org RBAC (4 roles), RLS, MFA (TOTP) | + custom roles, SSO/SCIM, org security policies |
| Compliance | Audit log, policies, pen test before launch | + export/streaming audit, formal control mapping (SOC 2-style) if demanded |
| Reliability | Backups + one restore drill, basic alerting, rollback | + multi-zone HA, DR drills, SLOs/error budgets |
| Data governance | Retention/deletion; AI opt-out per org | + residency options, BYO-key/no-LLM, isolated deployments |
| Support | Admin console, diagnostics, docs | + contracted SLAs, dedicated tooling |

The MVP is **not** "done" until the P0 integrity, isolation, and sandbox criteria above hold; shipping billing before them would monetize an untrustworthy product.

---

## Appendix A — Disposition of existing repository contents

| Path | Action | Reason |
|---|---|---|
| `LICENSE`, `README.md`, `notes.md`, `docs/*` | Rewrite/align (P0-01, P0-13) | Contradictions and unsupported claims (V-29, V-30) |
| `src/features.py`, `src/risk_scoring.py`, `src/graph_analysis.py`, `src/anomaly_detection.py`, `src/models/*`, `src/data_loading.py`, `src/multichain_pipeline.py` | Relocate to library; fix | Engine W assets (V-05–V-15) |
| `src/model_serving.py` | Retire | Fabrication, security, structure (V-01–V-07, V-16–V-20) |
| `src/phases/phase_03_eda.py`, `notebooks/`, `visualizations/` | Keep as research; verify plotted metrics | Not production; metrics may be in-sample |
| `serve_models.py`, `train.py` | Replace | Sample cap, synthetic fallback, in-sample eval |
| `exported_models/` (+ `deployment/model/exported_models/`) | Register as legacy, stop serving | Weak, unreproducible (R6, V-08) |
| `deployment/model/{src,tests,serve_models.py,train.py}` | Delete | Divergent duplicate (V-23) |
| `deployment/website/` | Replace with SPA; keep palette | Demo page |
| `deployment/{docker-compose.yml,deploy.sh,README.md}`, root `docker-compose.yml`, `render.yaml` | Replace/merge | Divergent builds (V-24, V-25) |
| `tests/` | Repair and consolidate | V-27 |
| `requirements.txt` | Replace with locked, hashed dependencies | Unpinned ranges |
| `.gitignore` | Review (ignore secrets/datasets; do not ignore needed manifests) | V-28 |
| (absent) `.github/`, `.env.example`, `SECURITY.md`, `CHANGELOG`, lockfiles, migrations | Create in future sessions | Required by §K, §L |

## Appendix B — Decisions required from the owner

| ID | Decision | Needed by | Recommended default | Status & Owner Decision (2026-10-16) |
|---|---|---|---|---|
| **D-1** | Product scope: contract analysis + wallet risk (A), contract only (B), wallet only (C) | P0-01 | A | **DECIDED (2026-10-16)**: **Option B**. Contract security analysis (Engine C) is the product. Engine W (wallet risk) stays in the repo as a research benchmark only: not served, not marketed, not part of any commercial offering. |
| **D-2** | License/commercialization path (written permission, relicense, or remain non-commercial) | P0-01 | Resolve before any paid launch; counsel review | **DECIDED (2026-10-16)**: The LICENSE file stays unchanged for now. Resolving commercial licensing is required before any paid launch and is the copyright holder's decision. Do not edit LICENSE. |
| **D-3** | Backend framework (FastAPI vs Django) | before P0-07 | FastAPI; choose Django if built-in admin/auth outweighs typed-async benefits | **OPEN** (Appendix B default: FastAPI) |
| **D-4** | Hosting for sandboxed workers (must support the chosen isolation runtime) | before P1-02 | Infrastructure that supports user-space-kernel/microVM isolation | **OPEN** (Appendix B default) |
| **D-5** | Billing provider and tax/invoicing model (e.g., merchant-of-record) given the operating entity's jurisdiction | before P1-08 | Hosted checkout with tax handled by provider/MoR | **OPEN** (Appendix B default) |
| **D-6** | AI provider(s) and customer-data policy (no training on customer code; opt-out; BYO-key later) | before P1-10 | Provider-neutral interface; org-level opt-out | **OPEN** (Appendix B default) |
| **D-7** | Auth: first-party vs managed IdP | before P0-11 | First-party + OAuth/TOTP; managed if speed/SSO needs dominate | **OPEN** (Appendix B default) |
| **D-8** | Frontend framework | before P1-09 | Vite + React + TypeScript | **OPEN** (Appendix B default) |
| **D-9** | Offer human-led audits/certification? (separate product, separate liability) | before any badge/"audited" language | No — automated results never carry certification | **OPEN** (Appendix B default) |
| **D-10** | Dataset licensing outcome and whether Engine W models may be commercialized | P0-01/P0-04 | If unclear, keep Engine W non-commercial/research | **DECIDED (2026-10-16)**: Engine W and the BitcoinHeist/Elliptic datasets stay research-only and non-commercial until the dataset terms are checked. |

## Appendix C — Assumptions, unknowns, and limits

| # | Item | Type |
|---|---|---|
| 1 | Baseline is `main@12c9104`; "v1.2.0" does not exist in the repo | [V] |
| 2 | Whether the existing test suite passes today | [U] — not executed |
| 3 | Real-data behavior of training/export (datasets absent); committed artifacts' provenance beyond registry metadata | [U] |
| 4 | Positive-class counts behind registry metrics (~7 inferred) | [I] |
| 5 | Whether TorchScript GNN export generalizes beyond the 10-node dummy graph | [U] |
| 6 | Dataset and model commercial-use terms for BitcoinHeist/Elliptic | [U] |
| 7 | Current hosting capabilities (isolation runtimes), traffic, and any real users of the deployed demo | [U] |
| 8 | Notebook contents (not reviewed in depth) | [U] |
| 9 | Git history/authorship/Issues/PRs/Actions (shallow clone; not reviewed) | [U] |
| 10 | Whether any external consumers depend on current API fields (affects deprecation handling) | [U] |
| 11 | All numeric limits, retention periods, targets, and thresholds marked *(starting point)* are proposals | [R] |
| 12 | Tool/detector names and versions must be re-verified at implementation time; this document cites them as examples | [R] |
| 13 | Legal, tax, and privacy statements are product considerations, **not legal advice** | — |
| 14 | Estimates are relative complexity classes, not schedules; none are guaranteed | — |

## Appendix D — Protocol for future implementation sessions (coding agents and engineers)

1. **Start from this file.** Work tasks in dependency order; do not start P1 customer-data features before P0-11/12/14 acceptance is demonstrated.
2. **One task per branch/PR** with its acceptance criteria copied into the PR description and checked off with evidence.
3. **Never reintroduce** fabricated outputs, silent fallbacks to simulated data, or synthetic-data training in production paths.
4. **Report tests honestly** (K.1): exact command, counts, skips with reasons; never claim passing without running.
5. **Security-sensitive changes** (auth, tenancy, sandbox, billing, webhooks, AI guardrails) require the corresponding K.3 suite to be extended in the same PR.
6. **Update this document** when a decision is made or a finding is resolved: mark findings (V-xx) closed with the PR reference; record new findings with evidence tags.
7. **No unsupported claims** in code, UI, docs, prompts, or marketing (§I.4).
8. Prefer the smallest change that meets the criteria; add technology only where §G.4 justifies it.

---

*End of UPDATE.md.*
