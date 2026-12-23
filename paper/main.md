# Reliable by Design? A Leakage-Aware Temporal Evaluation, Calibration and Abstention Protocol for Bitcoin Transaction Risk Models

**Version:** `v0.1.1-trace` | **Date:** 2026-12-18  
**Authors:** Rohit Yadav — Independent Researcher (https://mrradix.in)

## Abstract
Evaluating machine-learning risk models on Bitcoin transaction graphs requires reliable out-of-time generalization, well-calibrated probabilities, safe abstention under uncertainty, and grounded investigative narratives. However, standard benchmarks commonly rely on random or cross-validated splits that leak future neighborhood structure into training, while leaving calibration drift, regime collapse, and language-model hallucination unmeasured. We introduce **ChainGuard-TRACE**, a pre-registered evaluation, calibration, and abstention protocol organized around six experimental groups (E1–E6) across Elliptic, Elliptic++ (restricted local research), and BitcoinHeist. Enforcing strict chronological and address-disjoint splits while auditing upstream feature leakage (block `575,059` aggregates and `77.15%` unlabeled nodes), we find that tuned tabular XGBoost (`0.6744` AP) outperforms static GraphSAGE (`0.4235`) and temporal hybrid gating (`0.5248`), yet every tested model collapses after time step 43 (`0.8870` to `0.0387` AP) with zero advance warning from feature-mean, KS, or Wasserstein drift detectors. Validation-fitted Platt scaling and Score PSI drift gating protect investigators during collapse, and deterministic claim verification cuts unsupported LLM prose claims from `100%` to zero. These results show that historical benchmark accuracy does not imply operational readiness without point-in-time graph extraction, continuous drift gating, and human-in-the-loop review.

*Evidence: `experiments/phase*/manifest.json`, `docs/CLAIMS.md`*

## Negative Results Summary Box
- **H1 Negative:** Tuned tabular XGBoost (`0.6744`) outperforms static GraphSAGE (`0.4235 ± 0.0365`), GCN (`0.2883 ± 0.0297`), and GAT (`0.2871 ± 0.0380`).
- **H2 Not Supported:** Hybrid temporal gating beats static-no-temporal outside 1-std on `0/4` rolling windows.
- **H3 Negative:** Unsupervised feature-mean drift `first_alert_step = None` before step-43 collapse (`0.8870 -> 0.0387`).
- **E11 Heuristics:** `fanout_ge_10` measured `0.0000` precision and `0.0000` recall on Elliptic++ test `40..49`.
- **Engine W:** BitcoinHeist PR-AUC `0.0318` vs `0.0256` base rate (>96% false alarms); retired.

## 1. Introduction
Random or optimistic splits in Bitcoin transaction-graph benchmarks leak future neighborhood structure into training. In an investigative setting, those inflated scores hide sudden regime shifts, miscalibrated probabilities, and narrative summaries that invent claims around a risk score.

Under strict chronological splits, we wanted to know whether static or temporal-gated Graph Neural Networks still beat tuned tabular trees once unknown labels are excluded and scalers are fit only on training data. We also tested whether validation-fitted calibration, selective abstention, unsupervised drift detectors, and deterministic claim verification keep investigative leads honest when model performance breaks down.

We evaluate these questions through ChainGuard-TRACE, a pre-registered protocol covering six hypotheses (H1–H6). Outputs are strictly **investigative leads for human review**, never findings of fact, identity attribution, or proof of crime.

## 2. Related Work
**Cryptocurrency Illicit Activity Benchmarks and Leakage.** Weber et al. (`weber2019anti`) released the Elliptic dataset (`203,769` transactions across `49` two-week steps) and evaluated Random Forest and GCN for illicit transaction classification. Akcora et al. (`akcora2020bitcoinheist`) introduced BitcoinHeist for ransomware family classification. Elmougy and Liu (`elmougy2023demystifying`) expanded Elliptic with actor-level features in Elliptic++, and Bellei et al. (`bellei2024elliptic2`) introduced Elliptic2 for subgraph-level money-laundering detection. However, Safar et al. (`safar2026opacity`) found that Elliptic's local features already include address-level aggregates computed at a future reference block (`575,059`), and that train and test splits share addresses. ChainGuard-TRACE audits and discloses these leakage channels while enforcing fit-scope discipline across splits.

**Tabular Trees vs. Static and Dynamic Graph Models.** Gradient-boosted trees (`chen2016xgboost`) often outperform deep learning on tabular benchmarks with uninformative features and irregular boundaries (`grinsztajn2022tree`). In graph learning, GCN (`kipf2017gcn`), GraphSAGE (`hamilton2017inductive`), GAT (`velickovic2018gat`), and EvolveGCN (`pareja2020evolvegcn`) target static, inductive, and dynamic graph representation learning. Few studies isolate whether temporal gating adds signal beyond static neighborhood features under rolling-origin splits; we directly ablate both against tuned tabular baselines.

**Calibration, Concept Drift, and Selective Abstention.** Post-hoc calibration maps raw scores to calibrated probabilities via Platt scaling (`platt1999probabilistic`), Isotonic regression (`zadrozny2002transforming`), or temperature scaling (`guo2017calibration`), evaluated via Expected Calibration Error (ECE). Under non-stationary distributions, concept drift detectors monitor covariate or score shifts (`gama2014survey`), while selective classification (`geifman2017selectivenet`) trades coverage for lower error risk.

**Explainability and Grounded Reporting.** Local feature attribution methods such as SHAP (`lundberg2017unified`) quantify per-feature contributions, evaluated here via deletion fidelity. ChainGuard-TRACE pairs attribution with deterministic claim verification (`verify_report`) to block unsupported LLM claims.

| Work | Chron. Split | Leakage Audit | Calibration | Abstention | Drift Alert | Claim Verifier |
|---|---|---|---|---|---|---|
| Weber et al. (`weber2019anti`) | Yes | Partial | No | No | No | No |
| Akcora et al. (`akcora2020bitcoinheist`) | Yes | No | No | No | No | No |
| Elmougy & Liu (`elmougy2023demystifying`) | No | No | No | No | No | No |
| Bellei et al. (`bellei2024elliptic2`) | Yes | Partial | No | No | No | No |
| Safar et al. (`safar2026opacity`) | Yes | Yes | No | No | No | No |
| **ChainGuard-TRACE (Ours)** | **Yes** | **Yes** | **Yes** | **Yes** | **Yes** | **Yes** |

## 3. Methods

### 3.1 Datasets, Provenance, and Leakage Audit (Group E1)
We evaluated three Bitcoin datasets without redistributing raw records:
- **Elliptic (CC BY-NC-ND 4.0):** `203,769` transactions, `234,355` directed edges, `165` anonymized features (`93` local + `72` one-hop aggregated) across `49` steps (`2016-01` to `2017-10`, mostly pre-SegWit). Unknown labels (`-1`, `157,205` nodes / `77.15%`) were excluded from training, calibration, and metric computation rather than treated as licit. Under explicit temporal-leakage disclosure, future block `575,059` acts as a post-horizon common cause ($\mathcal{T}_{\text{train}} \leftarrow B_{575,059} \to \mathcal{T}_{\text{test}}$), and chronological splits share underlying addresses. Because Elliptic publishes only integer `txId`s without a mapping to Bitcoin transaction hashes or raw blocks, point-in-time reconstruction from Elliptic CSVs alone is not possible; we explicitly state this limitation while retaining three valid conclusions: (i) relative model-family ranking under shared features, (ii) the step-43 collapse and zero-step drift lead time, and (iii) post-hoc calibration, selective abstention, and deterministic claim-verification behavior.
- **Elliptic++ (Restricted Local Research Only):** `182` transaction features and `1,268,260` actor rows (`822,942` unique addresses). Because `61,487` addresses appeared across multiple steps, actor evaluation enforced an address-disjoint temporal split (`train=245,667`, `val=30,756`, `test=82,998`; excluding `8,222` overlapping validation rows and `18,567` overlapping test rows). Not served publicly because no upstream open-source licence was identified.
- **BitcoinHeist (CC BY 4.0):** `2,916,697` rows (`2,631,095` unique Base58Check addresses spanning `2011–2018`: `41,413` ransomware rows and `2,875,284` unlabeled `white` rows not verified licit). Evaluated on a `2016–2017` forward temporal holdout (`0.0256` base rate) using 24-hour tabular address features (`length`, `weight`, `count`, `looped`, `neighbors`, `income`, and behavioral ratio/log transforms). Tuned XGBoost decayed to `0.0318` PR-AUC (Random Forest `0.0314`, only `+0.0031` over a single-feature income rule, with `>96%` false alarms) and was retired from serving.

Data audit checks (Figure 0) confirmed `0` duplicate `txId`s, `0` self-loops, `0` cross-step edges, and `0.000000e+00` max difference across the `165` shared features between Elliptic and Elliptic++.

![Data Audit and Leakage Remediation](/paper-figures/fig0_data_audit.png)

### 3.2 Problem Formulation, Splits, and Model Families
Every Elliptic experiment used a fixed chronological split (`train 1..34`, `val 35..39`, `test 40..49`; `n=11,184` labeled test transactions, `636` illicit, base rate `0.0569`), four expanding rolling-origin windows (`w1..w4`), and a pre/post shift split (`40..42` vs `43..49`). Scalers, missing-value handling (`preserve_nan=True`), Platt/Isotonic calibrators, and decision thresholds were fitted on training or validation steps only.

We compared Logistic Regression, Random Forest, and XGBoost (native 165 features and engineered summaries; `n_estimators=150`, `max_depth=6`, `learning_rate=0.08`, `eval_metric="aucpr"`) against static 2-layer GNNs (GCN, GraphSAGE, GAT; `hidden_dim=64`, `dropout=0.2`, `lr=0.005`, `40` epochs) and `HybridGatedModel` across five random seeds (`[42..46]`), with 500 time-block bootstraps for 95% confidence intervals.

### 3.3 Calibration, Abstention, Drift, Heuristics, and Reporting (Groups E4–E6)
We evaluated Platt, Isotonic, and temperature calibration (Group E4) via Expected Calibration Error (ECE) and Brier score; `AbstentionPolicy` (`[0.25, 0.65]` band, `max_missing_fraction=0.20`, drift gating) via selective risk vs coverage; `FeatureDriftDetector` and `ScoreDriftDetector` (`psi_threshold=0.25`, Group E5); `LocalPerturbationExplainer` (`n=100`, Group E6); six structural heuristics; missing-attribute stress (0–50% masking, Group E5); and deterministic `verify_report` (Group E6) across `gemma3:4b` and `qwen3.5:4b` (`n=30` real test transactions, `temperature=0.0`).

## 4. Results

### 4.1 Pre-Registered Hypotheses (H1–H6)
| ID | Pre-Registered Hypothesis | Measured Result | Verdict |
|---|---|---|---|
| H1 | Static GNNs outperform tabular baselines | GraphSAGE AP `0.4235 ± 0.0365` < XGBoost `0.6744` | Refuted |
| H2 | Temporal hybrid beats static on rolling splits | Beats `static_no_temporal` on `0/4` windows | Not Supported |
| H3 | Feature-mean drift alerts before step-43 collapse | `first_alert_step=None` (0-step lead) | Negative |
| H4 | Abstention lowers selective risk below always-predict | `0.50` cov: `0.0073` vs `0.0281` (`0.9874` overlaps) | Partial |
| H5 | Local perturbations beat random & global deletion | XGBoost `+0.8030` / `+0.0988`; RF `+0.5130` / `-0.0184` | Partial |
| H6 | Verifier cuts unsupported LLM claims to 0 | S1 `1.0000`, S2 `0.9056` -> S3 `0.0000` (`n=30`) | Supported |

### 4.2 Tabular vs. Graph Models and Temporal Generalization (Groups E2–E3; H1, H2 Negative)
Tuned tabular XGBoost outperformed every tested graph and linear baseline on Elliptic test steps `40..49` (Figure 1). Engineered XGBoost reached AP `0.6744` (`F1 0.7078`) and native 165-feature XGBoost reached AP `0.6719` (`F1 0.7165`), followed by Random Forest at `0.6644 ± 0.0010` (`F1 0.7177`). Static 2-layer GraphSAGE scored `0.4235 ± 0.0365` (refuting H1), while GCN (`0.2883 ± 0.0297`) and GAT (`0.2871 ± 0.0380`) trailed further behind. Temporal `HybridGatedModel` scored `0.5248 ± 0.0533` on the fixed split (vs `0.5246 ± 0.0499` for `hybrid_static_no_temporal`) and beat `hybrid_static_no_temporal` outside 1-std on `0/4` rolling windows (H2 not supported). Logistic Regression reached `0.2086`. On private Elliptic++ 182-feature transaction transfer, XGBoost reached AP `0.6823` (`F1 0.7139`) versus Random Forest `0.6615 ± 0.0030`.

![Model Ladder Comparison](/paper-figures/fig1_model_ladder.png)

### 4.3 Step-43 Regime Shift and Drift Lead Time (Groups E3 / E5; H3 Negative)
All models collapsed after time step 43 (Figure 2). Across 500 time-block bootstraps on steps `40..49`, native XGBoost AP averaged `0.6270 ± 0.1657` (`95% CI [0.0558, 0.8298]`): pre-shift AP on steps `40..42` (`n=4,497`, `467` illicit, base rate `0.1038`) held at `0.8870` (Precision `0.9760`, Recall `0.7837`, F1 `0.8694`), whereas post-shift AP on steps `43..49` (`n=6,687`, `169` illicit, base rate `0.0253`) dropped to `0.0387` (Precision `0.0909`, Recall `0.0178`, F1 `0.0297`; Random Forest dropped from `0.8789` to `0.0488`). In expanding rolling-origin windows (`w1..w4`), `hybrid_full` vs `hybrid_static_no_temporal` scored `0.7282 ± 0.0034` vs `0.7239 ± 0.0081` (`w1`: `1–20 / 21–25 / 26–30`), `0.8887 ± 0.0206` vs `0.8699 ± 0.0345` (`w2`: `1–25 / 26–30 / 31–35`), `0.5994 ± 0.0280` vs `0.6166 ± 0.0766` (`w3`: `1–30 / 31–34 / 35–39`), and `0.4663 ± 0.0328` vs `0.4882 ± 0.0397` (`w4`: `1–34 / 35–39 / 40–49`). Unsupervised feature-mean drift did not trigger before the collapse (`first_alert_step=None`, 0-step lead time; H3 negative), whereas Score PSI crossed `0.25` at step 43 (`0.4522`) when performance had already fallen (Figure 3).

![Per-Step XGBoost Shift](/paper-figures/fig2_step43_shift.png)
![Drift vs Score PSI](/paper-figures/fig3_drift_psi.png)

### 4.4 Calibration, Abstention, Robustness, and Grounded Reporting (Groups E3–E6)
Validation-fitted calibration reduced probability error without retraining (Figure 4): raw XGBoost pooled ECE (`0.0479`) fell to `0.0242` under Platt scaling and `0.0183` under Isotonic regression (temperature scaling remained at `0.0464`). `StateAwareFusion` reached F1 `0.7193` and ECE `0.0174`. Selective abstention lowered selective risk at `0.50` coverage to `0.0073 [0.0024, 0.0154]` versus `0.0281 [0.0182, 0.0422]` when always predicting (`0.0216` at `0.90` coverage; `0.0251 [0.0154, 0.0391]` at the `0.9874` operating point, where intervals overlap—H4 supported at `0.50` coverage, inconclusive at `0.9874`). In temporal-gating ablations (Group E3), `hybrid_no_graph` scored `0.4770 ± 0.0439`, `hybrid_no_skip` `0.4746 ± 0.0792`, and `hybrid_fixed_gating` `0.4366 ± 0.0207`.

![Calibration and Abstention](/paper-figures/fig4_calibration_abstention.png)

**Temporal Calibration, Shift Abstention, and Alternative Drift Indicators (`phase8_v2_experiments`):** Pre-shift (`40..42`), Platt scaling achieved near-zero intercept (`+0.0646`, slope `0.7248`, ECE `0.0171`), whereas Isotonic already distorted logits (intercept `-1.1226`, slope `0.4526`) despite lower binned ECE (`0.0133`). Post-shift (`43..49`), all calibrators collapsed in slope and intercept (Platt: `-2.1809` / `0.2433`; Isotonic: `-2.1076` / `0.2396`). Confidence-only abstention barely lowered post-shift risk (`0.0271` vs `0.0289` always-predict at `98.82%` coverage), whereas combining confidence bounds with Score PSI drift gating maintained `98.84%` pre-shift coverage (`0.0216` risk) and abstained on `100%` of post-shift predictions. Both Max-KS (`first_alert=None`, max `1.0000` vs `1.2475`) and Mean Wasserstein-1 (`first_alert=None`, `0.4317–0.5981` vs `0.7395`) failed to warn before step 43. Restricting XGBoost to the `93` local features alone (still retaining upstream block-`575,059` aggregates) achieved `0.6498` AP vs `0.6751` on all `165` features (Logistic Regression: `0.2428` vs `0.2724`).

Local perturbation explanations (`n=100`, Group E6) achieved an XGBoost deletion gap of `+0.8030` over random-10 deletion and `+0.0988` over global ranking (RF: `+0.5130` vs random, `-0.0184` vs global; H5 partial). Under missing-attribute stress (Group E5; Figure 5), clean XGBoost AP (`0.6710`, trained in `3.107s`, `0.00047 ms/tx` batch latency) fell to `0.6042` (`10%`), `0.3961` (`30%`), and `0.2237` at `50%` missing features (`0.6356` with neighborhood aggregates zeroed). In grounded reporting (`n=30`, Group E6), unconstrained generation (`S1`) and unverified retrieval (`S2`) produced pooled unsupported-claim rates of `1.0000` and `0.9056` (`0.8111` Gemma / `1.0000` Qwen, with S2 sentence survival `0.1889` / `0.0000`), which deterministic `verify_report` reduced to `0.0000` (`S3`; H6 supported). Standalone degree heuristics (`fanout_ge_10`) measured `0.0000` precision and `0.0000` recall on Elliptic++ test `40..49`, and address-disjoint Elliptic++ Actor XGBoost reached `0.2693`.

![Missingness and Reporting](/paper-figures/fig5_missingness_e15.png)

![Reliability Diagrams Pre vs Post Shift](/paper-figures/fig5_reliability_diagrams.png)
![Full Risk Coverage Curve](/paper-figures/fig6_risk_coverage.png)

## 5. System and Operational Safeguards
Figure 9 illustrates the end-to-end ChainGuard-TRACE architecture from data validation and leakage guards through risk scoring, validation-only calibration, drift monitoring, abstention gating, and deterministic claim verification. The serving layer (`api/server.py`, `api/validation.py`, `api/artifact_loader.py`) enforces strict per-route allowlist schemas, rejects caller-supplied score keys and non-Bitcoin chains with HTTP `422`, verifies model artifacts by SHA-256 allowlist, and keeps live 2026 ML scoring disabled until point-in-time validation gates pass.

![ChainGuard-TRACE Architecture](/paper-figures/fig9_architecture.png)

## 6. Discussion
**Why Tabular Trees Beat Static and Gated GNNs.** On chronological Elliptic splits, tuned tabular XGBoost (`0.6744` AP) beat static GraphSAGE (`0.4235 ± 0.0365`) and temporal hybrid gating (`0.5248 ± 0.0533`). Elliptic's 165 features already fold in local neighborhood statistics and block-575,059 address-level aggregates, which leaves 1-hop message passing with `77.15%` unlabeled nodes little new structural signal to exploit and exposes neural layers to uninformative dimensions (`grinsztajn2022tree`). Removing temporal gating (`hybrid_static_no_temporal`, `0.5246`) matched `hybrid_full` (`0.5248`) and beat it on rolling windows `w3` and `w4`, indicating that the learned temporal gate overfits early-step dynamics.

**Failure Modes in Heuristics, Drift, and LLM Grounding.** `fanout_ge_10` scored `0.0000` precision and `0.0000` recall because high-fan-out batching occurs predominantly in licit exchange payouts. Feature-mean drift stayed silent before step 43 while Score PSI fired at step 43, pointing to an unmeasured label-shift or market-closure event rather than gradual covariate drift. In retrieval-only prompting (`S2`), `qwen3.5:4b` produced `1.0000` unsupported claims despite `1.0000` citation accuracy because it paraphrased feature indices into unverified prose; `verify_report` rejected all unverified sentences (`0.0000` survival on `qwen3.5:4b`, `0.1889` on `gemma3:4b`), ensuring `0.0000` unsupported claims at S3.

**Open Alternatives and Deployment Constraints.** Deeper multi-hop UTXO graphs beyond Elliptic's 1-hop same-step edges could shift that ranking if reconstructed from raw blocks. Real-world deployment remains constrained by the 2016–2017 pre-SegWit data span, upstream feature-level temporal leakage, and zero-performing degree heuristics. Point-in-time raw chain extraction without future aggregates is required before any live-scoring model can be evaluated.

## 7. Conclusion
Under strict chronological splits on Elliptic, Elliptic++, and BitcoinHeist, tuned tabular XGBoost (`0.6744` AP) outperforms static GraphSAGE (`0.4235 ± 0.0365`), GCN (`0.2883 ± 0.0297`), GAT (`0.2871 ± 0.0380`), and temporal hybrid gating (`0.5248 ± 0.0533`), while all tested models collapse after step 43 (`0.8870` to `0.0387`) with zero lead time from feature-mean drift and `0.0000` precision/recall from standalone degree heuristics. Validation-fitted Platt scaling (ECE `0.0479` to `0.0242`), selective abstention at `0.50` coverage (risk `0.0281` to `0.0073`), and deterministic `verify_report` gating (unsupported claims `1.0000` to `0.0000`) bound overconfidence and ungrounded LLM narratives. Evaluating live scoring requires point-in-time, multi-hop UTXO graph extraction free of future block aggregates.

## 8. Limitations, Ethics, and Author Disclosures
Our findings are bounded by the historical 2016–2017 pre-SegWit span, block-575,059 feature leakage, `77.15%` unknown labels, 1-hop truncation, the step-43 collapse, unvalidated heuristics, and disabled live scoring.

Model outputs are investigative leads for human review only, never findings of fact, identity, ownership, or legal guilt. Code is released under `LICENSE` (Non-Commercial Personal \& Educational Use License); raw datasets and trained weights are withheld pending upstream permissions. All results trace to clean-HEAD manifests (`dirty=false`). The author is an independent researcher and declares no external funding and no competing interests. AI coding and editorial assistants were used for software engineering, formatting, and prose editing; all experimental runs, manifests, and quantitative claims were verified against repository artifacts.

*Evidence: `experiments/phase2_baselines`..`phase7_robustness`, `docs/CLAIMS.md`*

---

## Appendices (Primary-Source Verification Dossier)

### Appendix A: Claims-to-Primary-Sources Map
- **E2 Tabular (`experiments/phase2_baselines/manifest.json`):** XGBoost engineered AP `0.6744` (F1 `0.7078`), XGBoost native AP `0.6719` (F1 `0.7165`), RF engineered AP `0.6644 ± 0.0010` (F1 `0.7177`), LogReg native AP `0.2086` (F1 `0.3604`), test base rate `0.0569` (`n=11,184`, `636` illicit).
- **E3 / E6 / E12 Graph & Hybrid (`experiments/phase3_graph_temporal/manifest.json`):** GraphSAGE AP `0.4235 ± 0.0365` (H1 refuted), GCN `0.2883 ± 0.0297`, GAT `0.2871 ± 0.0380`; Hybrid Gated AP `0.5248 ± 0.0533` vs `hybrid_static_no_temporal` `0.5246 ± 0.0499`, beating static outside 1-std on `0/4` rolling windows (`H2` not supported); E12 Elliptic++ TX XGBoost AP `0.6823` (`F1 0.7139`), RF AP `0.6615 ± 0.0030`.
- **E5 / E7 / E8 / E9 (`phase2`, `phase4_reliability`):** Pre-shift (`40..42`) `0.8870` -> post-shift (`43..49`) `0.0387`; ECE raw `0.0479` -> Platt `0.0242` -> Isotonic `0.0183`; feature drift `first_alert_step=None` vs Score PSI step `43` (`H3` negative); selective risk at `0.50` cov `0.0073 [0.0024, 0.0154]` vs always-predict `0.0281 [0.0182, 0.0422]`; Fusion F1 `0.7193`, ECE `0.0174`.
- **E10 / E11 / E13 / E14 / E15 / Engine W:** Deletion gap `+0.8030` vs random / `+0.0988` vs global (`n=100`); `fanout_ge_10` Prec `0.0000` / Rec `0.0000`; E13 Actor XGBoost (private) AP `0.2693` (base rate `0.0595`); E14 (`gemma3:4b`, `qwen3.5:4b`, `n=30`) S1 `1.0000` / S2 `0.9056` -> S3 `0.0000`; E15 clean `0.6710` -> 50% `0.2237` (train `3.107s`, `0.00047 ms/tx`); Engine W PR-AUC `0.0318` vs `0.0256` base rate.

### Appendix B: Split Definitions, Seeds, and Hyperparameters
- **Splits (`configs/splits/elliptic_splits.json`):** Fixed chronological (`1..34` / `35..39` / `40..49`), pre/post shift (`40..42` / `43..49`), rolling windows `w1..w4`, E13 address-disjoint (`train=245,667`, `val=30,756`, `test=82,998`; overlapping excluded: `val=8,222`, `test=18,567`). Unknown (`-1`) excluded.
- **Seeds & Bootstrap:** `seeds=[42..46]`, `n_bootstraps=500` (E2, E3, E4, E6, E12, E13); seed `42` for deterministic runs (E7–E10, E14, E15).
- **Hyperparameters:** `baselines.py` XGBoost (`n_estimators=150`, `max_depth=6`, `learning_rate=0.08`, `early_stopping_rounds=20`, `eval_metric="aucpr"` + `PlattCalibrator`); Phase 4/7 scripts (`n_estimators=100`, `eval_metric="logloss"`). GNNs (`hidden_dim=64`, `dropout=0.2`, `lr=0.005`, `40` epochs fixed / `30` rolling). Reliability (`[0.25, 0.65]` band, `max_missing_fraction=0.20`, `psi_threshold=0.25`). E14 LLMs (`gemma3:4b`, `qwen3.5:4b`, `temperature=0.0`).

### Appendix C: Primary Citations & Author Notes
All 17 entries in `paper/refs.bib` are verified against project files or primary bibliographic records (tracked in `docs/paper/LITERATURE_TO_VERIFY.md` and `docs/paper/PAPER_PRIMARY_SOURCES_RESEARCH.md`).
