# ChainGuard-TRACE: Full Technical and Improvement Plan

**Version:** 1.0 (planning baseline, 2026-12-10)
**Project:** ChainGuard-TRACE = the ChainGuard engineering base governed by the CHAINTRACE research protocol
**Format:** No code. Tables, trees and prose only.
**Inputs used:** GitHub review of ChainGuard (origin/main `d6cbe4f`), local audit (HEAD `3fd566e`, 30 commits ahead), the CHAINTRACE proposal, reconciled review, pre-Phase 0 checklist.

**Evidence labels used in this plan**
- **[Audit]** observed in your local audit
- **[Review]** observed by reading the public repo
- **[Proposal]** from the CHAINTRACE proposal
- **[Unverified]** not confirmed; must be checked before it is relied on
- **[Decision]** a choice this plan makes; change it deliberately, not by drift

---

## Table of contents

1. Executive summary and positioning
2. Goals, non-goals and non-claims
3. Current-state baseline
4. Scope decisions
5. Research questions, hypotheses and decision rules
6. Data plan
7. Evaluation protocol
8. Feature engineering plan
9. Model plan
10. Reliability layer: calibration, uncertainty, abstention, drift, fusion
11. Explainability plan
12. Evidence object and provenance
13. Forensic heuristics module
14. Grounded reporting (GenAI)
15. Serving, API, dashboard and security
16. Engineering, MLOps, testing and reproducibility
17. Compute and performance plan
18. Experiment catalog
19. Phased roadmap
20. Risk register
21. Ethics, legal and responsible release
22. Publication plan
23. Claims discipline and definition of done
24. Phase 0 detailed backlog
25. Appendices

---

## 1. Executive summary and positioning

**What ChainGuard-TRACE is.** A Bitcoin transaction-graph risk-analysis system whose purpose is to produce **calibrated, explainable, evidence-linked risk leads for human investigators**, and to measure honestly when those leads can and cannot be trusted over time.

**Why this positioning.** Your own results point there [Audit]:
- On BitcoinHeist, a leakage-free temporal evaluation showed PR-AUC close to the base rate on later years and over 96% false alarms; Engine W was retired to research-only.
- On Elliptic, a held-out evaluation (train steps ≤34, test ≥40) gave Random Forest F1 0.655 versus GraphSAGE F1 0.357 (single seed, untuned GNN), and both collapsed from step 43 onward.
- The public repo still carries fabricated signals that your local branches fixed [Review, Audit].

A paper or product that leads with "a new architecture gets higher F1" is weak against these facts. A project that leads with **honest temporal evaluation, calibration, abstention, and evidence grounding** is strong, and every result you already have supports it.

**One-sentence thesis.** *Graph and temporal models may add value on some periods, but a forensic system must prove it generalizes to future periods, say when it does not know, and tie every statement to reproducible evidence.*

**Headline deliverables**
1. A reproducible research pipeline for Elliptic and Elliptic++ with leakage-safe temporal evaluation.
2. A reliability layer (calibration, abstention, drift detection) with measured coverage-versus-risk behavior.
3. A structured evidence object and an explainability suite with tested fidelity.
4. A validated forensic-heuristics module used as baseline and evidence source.
5. A typed, authenticated API and an investigator dashboard that expose only validated signals.
6. A grounded report generator with a deterministic claim verifier (last phase).
7. A paper, model cards, a claims register, and a released reproducibility package.

---

## 2. Goals, non-goals and non-claims

### 2.1 Goals
| ID | Goal | Measured by |
|---|---|---|
| G1 | Establish trustworthy baselines on Elliptic and Elliptic++ | Multi-seed, per-period results with intervals |
| G2 | Determine whether graph and temporal structure add value beyond strong tabular models | Pre-registered comparison (Section 5) |
| G3 | Make probabilities usable | ECE, Brier score, reliability curves per period |
| G4 | Make the system able to abstain | Coverage versus selective-risk curves |
| G5 | Make every output traceable | 100% of API outputs validate against the evidence schema |
| G6 | Detect and respond to temporal drift | Drift metric tied to abstention and an alert threshold |
| G7 | Remove misleading outputs from every public path | Zero synthetic or derived-from-another-signal values in serving |
| G8 | Be reproducible by a third party | Clean-checkout rerun reproduces tables within stated tolerance |

### 2.2 Non-goals (v1)
- Identifying people, owners or intent behind wallets.
- Proving money laundering or criminal guilt.
- Real-time production monitoring of live chains.
- Non-Bitcoin chain detection (Ethereum, Solana, Monero, XRP, USDT).
- Smart-contract analysis (Engine C), tracked separately.
- Commercial deployment.

### 2.3 Standing non-claims (printed in the README, API responses, dashboard and every report)
1. Outputs are risk assessments and investigative leads, not findings of fact.
2. Dataset labels are annotations from a data provider, not ground truth about criminal behavior.
3. Clusters and heuristics are probabilistic; they can be wrong, especially with CoinJoin or custodial patterns.
4. Performance on historical benchmarks does not predict performance on future or different data.
5. Only Bitcoin on the listed datasets is validated.

---

## 3. Current-state baseline

### 3.1 Assets to keep and build on [Audit]
| Asset | Why it matters |
|---|---|
| `src/training/` (data splits, models, evaluate, pipeline) | Already implements leakage-free splitting, validation-only thresholds, address-cluster bootstrap, run manifests with git commit, dirty flag, dataset hashes |
| 74 passing tests | Foundation for regression and leakage tests |
| `docs/DECISIONS.md`, `EVAL_PROTOCOL`, `EVAL_REPORT`, `MODEL_CARD` (Engine W) | Governance pattern to replicate for Elliptic |
| Honest serving rewrite (P0-02/03) | No fabricated signals; BTC-only; signals renormalize when missing |
| Heuristic detectors (clustering, tracing, peel, fan) | Evidence sources and baselines |
| Docker and Render scaffolding | Starting point for deployment |
| Real datasets locally with recorded hashes | Enables immediate work |

### 3.2 Known debts that this plan resolves
| Debt | Source | Resolved in |
|---|---|---|
| Elliptic scaler fit over all nodes | Audit E | Phase 0 |
| Validation mask unused; fixed 0.5 threshold | Audit F | Phase 0 |
| Missing save/load in Elliptic pipeline | Audit D | Phase 0 |
| In-sample defaults in legacy ransomware classes | Audit C | Phase 0 |
| No tabular baselines on Elliptic in project code | Audit H | Phase 2 |
| No calibration or abstention in any served path | Audit gaps | Phase 4 |
| Free-text evidence, no typed schema | Audit gaps | Phase 5 |
| Provenance not required for caller-supplied signals | Audit N4 | Phase 4–5 |
| Unsafe model loading; open CORS; no auth | Audit M | Phase 7 |
| No CI; loose dependency pins | Audit | Pre-Phase 0 / Phase 0 |
| Stale claims in README and notes | Audit O and review | Pre-Phase 0 / Phase 8 |

### 3.3 Existing results (to be re-confirmed, not cited yet)
| Result | Status |
|---|---|
| Engine W: BitcoinHeist temporal decay, PR-AUC near base rate on 2016–2017 | Reproducible per audit; reusable as a supporting finding |
| Elliptic held-out: RF F1 0.655 / AP 0.664; GraphSAGE F1 0.357 / AP 0.281 | Single seed, untuned GNN, fixed threshold. Provisional |
| Both models near zero F1 from step 43 | Consistent with the original Elliptic work's reported shift. Verify with multiple seeds |
| BitcoinHeist test base rate on later years 1.77% | Context for interpreting precision |

---

## 4. Scope decisions

| ID | Decision | Rationale |
|---|---|---|
| D-A | Engine C (smart contracts) is a **separate track**, not in v1 | Different data, threat model and evaluation; keeps the Bitcoin story clean |
| D-B | **Elliptic is the primary dataset; Elliptic++ is the secondary** | Established benchmark, available labels, temporal structure, address-level extension |
| D-C | **Engine W is research-only**; its public endpoint is retired once the P0 fixes are merged | Your own evaluation shows it is not reliable on future data |
| D-D | The paper **leads with the reliability and temporal evaluation protocol**; the temporal-gated model is an ablation target | Avoids a novelty race against recent temporal models |
| D-E | Elliptic2 and the 2025 large Bitcoin graph dataset are **optional extensions**, considered only after Phase 6 | Scale and compute risk |
| D-F | The GenAI reporting layer is **last** and optional for the core contribution | It depends on a stable evidence schema |
| D-G | Evaluation code is shared across datasets; no dataset-specific evaluation logic outside adapters | Prevents protocol drift |

---

## 5. Research questions, hypotheses and decision rules

State these in PROTOCOL.md **before** running the experiments they govern. Record any deviation with a date and reason.

### 5.1 Research questions
| ID | Question |
|---|---|
| RQ1 | Does graph information improve illicit-transaction detection over strong tabular models under temporal evaluation? |
| RQ2 | Does temporal modeling improve performance on later periods compared with static models? |
| RQ3 | How badly and when does performance degrade under distribution shift (including the step-43-style collapse), and can the degradation be detected before labels arrive? |
| RQ4 | Does calibration plus abstention reduce error among cases the system chooses to predict? |
| RQ5 | Do explanations faithfully reflect model behavior and remain stable? |
| RQ6 | Do evidence-grounded reports contain fewer unsupported claims than unconstrained summaries? |
| RQ7 | Do findings on Elliptic transfer to Elliptic++ (transaction level) and to the address-level task? |

### 5.2 Hypotheses with pre-committed decision rules
| ID | Hypothesis | Supported if | Refuted / reported as negative if |
|---|---|---|---|
| H1 | Graph models beat the best tabular model | Mean average precision over test steps (excluding the post-shift window) is higher by more than the bootstrap interval, across seeds | Tuned tabular model matches or exceeds within the interval |
| H2 | Temporal models beat static graph models on later periods | Gain holds on at least two rolling windows | No consistent gain |
| H3 | A drift signal precedes metric collapse | Drift metric crosses its threshold at or before the step where rolling F1 falls below a fixed fraction of its early value, in most rolling-origin runs | Drift signal lags or fires without collapse |
| H4 | Abstention lowers selective risk | At matched coverage levels, selective risk is below the always-predict error, with non-overlapping intervals | Risk curve is flat |
| H5 | Evidence-linked explanations beat global importance on fidelity | Deletion tests change model output more for top-ranked evidence than for random or global-ranked evidence | No difference |
| H6 | Grounded generation cuts unsupported claims | Unsupported-claim rate lower with retrieval plus verification than unconstrained | No difference or higher |

**Rule:** negative results are published with equal prominence. A tuned Random Forest that wins is a finding, not a failure.

---

## 6. Data plan

### 6.1 Dataset roles
| Dataset | Role | Unit | Status |
|---|---|---|---|
| Elliptic (203,769 tx; 234,355 edges; 49 steps) | Primary benchmark: transaction-level node classification | Transaction | Local [Audit] |
| Elliptic++ transactions | Same unit, extended features; transfer check | Transaction | To download |
| Elliptic++ actors (822,942 addresses; 56 features; 49 steps) | Address-level task and heuristic-versus-model comparison | Address | To download |
| BitcoinHeist (2,916,697 rows) | Research-only negative result (Engine W); not in the core pipeline | Address-day | Local |
| Elliptic2 | Optional later extension (subgraph classification) | Subgraph | Not verified [Unverified] |
| 2025 large Bitcoin graph dataset | Optional scalability study | Entity/address | Not verified [Unverified] |

### 6.2 Data audit (Phase 1 deliverable)
For every dataset produce a versioned audit report covering:
1. Counts: nodes, edges, features; labels by class per time step; unknown fraction per step.
2. Integrity: duplicate IDs, missing IDs in edges, isolated nodes, self-loops, edge direction semantics, edges crossing time steps (expected none for Elliptic).
3. Features: missingness, constant columns, scale differences, distribution shift across steps, outliers.
4. Aggregated-feature audit: confirm that Elliptic's aggregated neighbor features contain only one-hop information from the same step; document how they were built as far as the dataset documentation allows; flag anything that could encode future information.
5. Elliptic++ reconciliation: README lists 183 transaction features versus 166 in Elliptic [Review]. Identify added columns, confirm node IDs, steps and labels align with Elliptic, and record differences.
6. Label provenance: what each class means, who produced it, known limits. Never describe labels as ground truth about guilt.
7. Licensing and terms for each dataset [Unverified until read].
8. Hashes of every file; a manifest committed to the repo.

### 6.3 Label policy
- Unknown labels are **never** treated as licit. They stay in the graph where the method requires them and are excluded from metrics.
- Report the number of excluded unknowns for every evaluation.
- Opaque features remain indexed numerical variables; no invented semantics.
- Any relabeling or class merge is logged in the manifest.

### 6.4 Time handling
- Time step is the unit of temporal evaluation for Elliptic and Elliptic++.
- For any dataset with real timestamps, keep both the original timestamp and the derived step.
- Synthetic timestamps (e.g., BitcoinHeist year-day arithmetic) are never used in evaluation of temporal behavior beyond the documented Engine W study.

### 6.5 Storage and versioning
- Raw data stays outside git; its location and hashes are recorded in the manifest.
- Processed tables, split files and artifacts are versioned by hash (data-versioning tool) and referenced from run manifests.
- Demo or synthetic data lives in a separate directory, is enabled only by an explicit flag, and stamps every output with its data source.

---

## 7. Evaluation protocol

The protocol is the project's core scientific asset. It is shared by every model and every dataset.

### 7.1 Splits
| Split family | Definition | Use |
|---|---|---|
| Fixed chronological | Train: steps 1–34; validation: 35–39; test: 40–49 (as in your current setup) | Headline comparison and continuity with prior work |
| Rolling origin | Several train/validation/test windows that slide forward (window boundaries stored in split files) | Stability, drift analysis, H2 and H3 |
| Pre/post shift | Explicit comparison of steps before 43 and from 43 onward | RQ3 |
| Cross-dataset | Fit on Elliptic, evaluate on Elliptic++ transactions (and vice versa) where feature spaces permit | RQ7 |
| Address-level temporal | For Elliptic++ actors: earlier steps train, later steps test; no address appears on both sides | Address task |

All splits are stored as versioned files listing step ranges, with hashes. Code never hard-codes boundaries.

### 7.2 Leakage rules (enforced by automated tests)
1. Fit scalers, imputers, encoders, feature selectors, calibrators, and thresholds **only on data permitted at fit time** (training for preprocessing; validation for thresholds and calibration).
2. No information from a later period influences features, normalization, model selection or threshold for an earlier prediction.
3. Neighbor features use only edges and nodes available at the prediction step.
4. Connected or duplicated entities do not straddle train and test.
5. Hyperparameter search uses validation only; the test period is touched once per final model.
6. Final test numbers are produced by frozen configurations recorded in the run manifest.

### 7.3 Metrics
| Group | Metrics | Notes |
|---|---|---|
| Ranking | Average precision (illicit class), ROC-AUC | Average precision is primary |
| Thresholded | Precision, recall, F1 (illicit), macro-F1, MCC, balanced accuracy | Threshold chosen on validation only |
| Workload | False-positive rate; precision at top-k; recall at fixed precision; alerts per 1,000 transactions | Investigator-facing |
| Calibration | Expected calibration error, Brier score, reliability curves | Per period |
| Selective prediction | Coverage; selective risk; risk-coverage curve; area under it | Per period and pooled |
| Temporal | Per-step average precision and F1; drop from early to late test steps; time-to-collapse | Mandatory plots |
| Drift | Detector score per step; lead time before collapse | RQ3 |
| Explanation | Fidelity (deletion and insertion tests), stability, sparsity, planted-motif recovery | Section 11 |
| Reporting | Claim support rate; unsupported-claim rate; citation accuracy; inter-rater agreement | Section 14 |
| Efficiency | Training time, inference latency, memory | Practical feasibility |

Do **not** use accuracy as a headline metric.

### 7.4 Statistics
- At least **five seeds** per stochastic model; report mean, spread and intervals.
- Intervals by **time-block bootstrap** (resampling whole steps or blocks) because nodes within a step are dependent; reuse your address-cluster bootstrap idea as the template.
- Paired comparisons across models use the same blocks.
- Multiple comparisons in ablation tables are controlled and stated.
- Report effect sizes, not only significance.
- Publish seeds, split files, configs and manifests.

### 7.5 Threshold policy
- Choose operating points on validation by one of: fixed recall, fixed precision, or fixed alert rate. Declare which before testing.
- Report results at at least two operating points.
- Never choose a threshold using test data.

### 7.6 Eligible-set policy
All models in a comparison are evaluated on the **same eligible labeled nodes** per split. Models that cannot score some nodes must say so, and coverage is reported.

---

## 8. Feature engineering plan

| Family | Content | Leakage guard |
|---|---|---|
| Native Elliptic features | Local and aggregated columns, kept as opaque indices | Audit aggregated columns first (Section 6.2) |
| Neighbor aggregates (own) | Statistics over permitted predecessors/successors at the same step | Computed per step from permitted edges only |
| Structural | In/out degree, k-hop sizes, local clustering proxies, simple centrality on the step graph | Per-step computation |
| Temporal | Activity change versus earlier steps, first-seen indicators, inter-step differences of permitted aggregates | Past steps only |
| Forensic heuristics as features | Peel indicators, fan-in/out indicators, clustering-derived cluster size, distance to previously labeled illicit nodes (training-period labels only) | Labels available only from training or earlier validated periods |
| Data-quality | Missingness count, feature coverage, neighborhood completeness | Used by abstention |

**Rules**
- Every feature has a declared family, source and availability time in a feature registry.
- Features built from labels (such as distance to known illicit nodes) are restricted to labels from periods before the prediction step.
- No hand-assigned meaning to opaque features.

---

## 9. Model plan

### 9.1 Model ladder
| Rung | Models | Purpose |
|---|---|---|
| 0 | Base-rate predictor; single-feature rules | Floor |
| 1 | Heuristics-only scorer built from forensic detectors | Investigator-practice reference |
| 2 | Logistic Regression, Random Forest, XGBoost, LightGBM on native features | Strong tabular baselines |
| 3 | Tabular plus own neighbor and temporal features | Isolates value of engineered structure |
| 4 | GCN, GraphSAGE (hand-written layers validated against library versions), GAT | Static graph models |
| 5 | Temporal graph model (snapshot sequence or time-aware attention) | RQ2 |
| 6 | Hybrid model: graph branch, temporal branch, feature-preservation branch, gated fusion | Ablation target (D-D) |
| 7 | Unsupervised anomaly models (Isolation Forest, LOF) and drift-aware variants | Zero-label signal and drift input |

### 9.2 Training and tuning rules
- Identical tuning budget per model family (number of trials, ranges) and recorded.
- Early stopping and model selection on validation average precision.
- Imbalance handling options compared under the same budget: class weights, focal-type loss, training-only resampling.
- Full-batch for small graphs; neighbor sampling and mini-batching introduced in Phase 3 so the same code scales to Elliptic++ actors.
- Edge direction ablation: incoming only, outgoing only, both.
- Depth ablation for graph models to expose over-smoothing.
- Reference-implementation check: compare hand-written GCN/GraphSAGE against a library implementation on a small fixed graph; accept only if outputs agree within a stated tolerance; otherwise use the library version.

### 9.3 Temporal and hybrid model design (Phases 3–4)
| Component | Design intent | Ablation |
|---|---|---|
| Graph encoder | Represents neighborhood structure for each node at its step | Remove: no graph |
| Temporal encoder | Represents how a node's neighborhood or features change across steps | Remove: static |
| Feature-preservation branch | Keeps original tabular information intact | Remove: no skip |
| Gating | Learns per-node weights over the three representations; weights normalized and logged for interpretability | Replace with fixed average |
| Prediction head | Illicit risk logit | none |
| Calibration | Fitted after training on validation | Remove: raw scores |

**Constraint:** do not describe this as novel. Claim only what ablations show. Compare against recent temporal and feature-gated approaches found in the literature review; verify their existence and results first [Unverified].

### 9.4 Model cards
Each model gets a card: data, splits, seeds, metrics with intervals, calibration, abstention behavior, known failure periods, intended use, non-claims. Cards are versioned with the code.

### 9.5 Retired components
- Engine W (BitcoinHeist classifier) remains in `research/` with its evaluation report and model card; it does not appear in serving.
- Legacy self-evaluating defaults are removed or made to fail unless an explicit held-out set is supplied.

---

## 10. Reliability layer

### 10.1 Calibration
| Item | Plan |
|---|---|
| Methods | Temperature scaling, isotonic regression, Platt scaling (existing code reused where sufficient) |
| Fit data | Validation period only; refit rules documented |
| Evaluation | ECE, Brier, reliability curves per test step and pooled |
| Sample-size rule | Calibrators need enough positives; Elliptic test has 636 illicit nodes in steps ≥40 [Audit], which is adequate; rolling windows must be checked per window |
| Output | Calibrated probability plus calibration status flag (fitted, stale, unavailable) |

### 10.2 Uncertainty signals
- Predictive confidence from calibrated probability.
- Ensemble disagreement across seeds or model families.
- Feature-space distance from the training distribution.
- Neighborhood completeness and missing-feature fraction.
- Conflict between graph-based and tabular predictions.

### 10.3 Abstention policy
| Decision status | Condition (thresholds tuned on validation, then frozen) |
|---|---|
| `flag_for_review` | High calibrated risk, adequate coverage, no conflict, drift normal |
| `low_risk_no_flag` | Low calibrated risk with the same quality conditions |
| `insufficient_evidence` | Mid-range confidence, or data-quality below threshold, or components disagree |
| `unreliable_period` | Drift detector in alert state; predictions suppressed or downgraded |

Report coverage versus selective risk for each policy; show the policy's effect on workload.

### 10.4 Drift and out-of-distribution detection
- Monitor per-step feature distribution distance to the training window, score distribution shift, and positive-rate proxies where labels lag.
- Evaluate lead time against the step-43-style collapse and against rolling-window degradation.
- Drift alert state feeds abstention.
- Document false alarms of the detector.

### 10.5 Fusion
Replace the fixed 0.35/0.35/0.15/0.15 weighting [Audit] as follows:
1. Each component outputs one of: `not_evaluated`, or a calibrated score with metadata (model ID, version, data source, calibration status).
2. A fusion model (stacking or transparent rule set) is trained on validation data and tested on later periods.
3. Conflicting components yield `insufficient_evidence` rather than an average.
4. Heuristic signals enter as evidence and optionally as features, not as arbitrary score constants.
5. Evaluate tiers: precision, recall and workload per tier; require monotonic tier quality or document the failure.
6. Callers cannot inject component scores into the API without provenance; unprovenanced inputs are rejected.

---

## 11. Explainability plan

### 11.1 Methods
| Model type | Explanation methods |
|---|---|
| Tree models | Feature attribution (Shapley-type), interaction summaries, stability across seeds and periods |
| Graph models | Subgraph and edge-mask explanations; neighbor ablation |
| All | Counterfactual perturbation of features or edges within realistic bounds; attribution through gradients where applicable |

### 11.2 Evaluation (explanations are tested, not displayed)
| Test | Question | Pass criterion (set in protocol) |
|---|---|---|
| Deletion | Does removing top-ranked evidence reduce the predicted risk more than removing random evidence? | Significant, consistent gap |
| Insertion | Does adding top-ranked evidence recover the prediction? | Consistent recovery |
| Stability | Do similar inputs yield similar explanations? | Rank correlation above threshold |
| Sparsity | How many items explain most of the effect? | Compact sets |
| Planted-motif recovery | On synthetic graphs with known motifs (labeled as synthetic), does the explainer recover them? | High recovery rate |
| Cross-method agreement | Do different explainers agree on top evidence? | Reported, disagreement analyzed |
| Human usefulness | Can a reviewer reproduce the supporting evidence from the record? | Small blinded study with a rubric |

Synthetic planted-motif graphs are used **only** for validating explainers, never for performance claims.

### 11.3 From explanation to evidence
Each explanation yields typed evidence records (Section 12). Template sentences are allowed only as rendering of such records.

---

## 12. Evidence object and provenance

### 12.1 Principles
1. Every output the system emits is an evidence object that validates against a versioned schema.
2. Every claim in any rendering points to evidence IDs; every evidence ID resolves to source identifiers in the dataset or chain data.
3. States are explicit: a missing component is `not_evaluated`, never zero.
4. The object carries limitations and a non-claim statement.

### 12.2 Field groups
| Group | Fields (names descriptive; final names fixed in the schema document) |
|---|---|
| Identity | Case ID; subject type (transaction, address, cluster); subject identifiers as in the source dataset |
| Versions | Schema version; code version; model versions; split ID; dataset manifest hashes; calibration version; policy version |
| Decision | Decision status (flag, low-risk, insufficient evidence, unreliable period); calibrated risk; uncertainty descriptors; coverage flag |
| Components | One entry per component: type, model ID, state (evaluated or not), calibrated score, calibration status, data source, time of evaluation |
| Evidence records | ID; type (feature, relation, temporal pattern, heuristic hit, drift note); description; value; direction and magnitude; explainer used; pointers to underlying records |
| Heuristic hits | Detector name; parameters used; matched structure; confidence qualifier; validation status (validated or unvalidated) |
| Data quality | Missing-feature fraction; neighborhood completeness; label provenance; period reliability status |
| Limitations | Enumerated codes plus text (partial graph, unvalidated heuristic, dataset-label uncertainty, unsupported chain, stale calibration) |
| Non-claims | Fixed statement text |
| Review | Human review state, reviewer role, timestamp (for report workflows) |

### 12.3 Validation
- Schema validation in tests, in the API and before report generation.
- Contract tests ensure no component appears evaluated without a model ID and version.
- Contract tests ensure no evidence record lacks a source pointer.

---

## 13. Forensic heuristics module

### 13.1 Capabilities (existing → improved)
| Capability | Current [Audit/Review] | Improvement |
|---|---|---|
| Common-input clustering | Disjoint-set clustering; described as "proven" | Add CoinJoin and mixer-pattern detection; downgrade cluster confidence when present; rename claims to "heuristic" |
| Fund-flow tracing | Depth-bounded search with cumulative amounts | Declare taint policy (e.g., poison, haircut, first-in-first-out) per trace; cap high-degree expansion; return truncation flags and path evidence |
| Peel-chain detection | Per-hop ratio threshold; no decay check | Add change-output and timing features, monotonic-decay option, minimum length rationale; evaluate on labeled cases |
| Fan-out/fan-in | Degree thresholds | Add known-service context to avoid flagging exchanges and pools; require corroboration before adding risk |
| Behavior drift | Rolling z-score of amounts | Evaluate against labels; connect to drift layer |
| Known-service tagging | None | Optional context layer with provenance (source of tags, date) |

### 13.2 Validation of heuristics
1. Build a small labeled evaluation set from the datasets where structure can be mapped (for Elliptic, transaction subgraphs around labeled nodes).
2. Measure precision and recall of each detector against labels, or on planted patterns in a clearly synthetic test set.
3. Until validated, every heuristic output carries `validation status: unvalidated`.
4. Heuristics are tested as: standalone baseline (Rung 1), feature generators (Rung 3), evidence sources.

### 13.3 Limits
- Common-input assumption fails under CoinJoin, PayJoin and custody services.
- Fan patterns are normal for services; do not treat as risk without context.
- Tracing outputs are hypotheses about flow, not proof of control.

---

## 14. Grounded reporting (GenAI)

### 14.1 Role
The language model only **summarizes supplied evidence**. It never classifies, never adds facts, and never reasons about identity.

### 14.2 Pipeline
1. Input: a validated evidence object.
2. Retrieval: fetch the evidence records and heuristic hits referenced.
3. Generation: produce a structured narrative where each sentence cites evidence IDs.
4. Verification (deterministic): parse claims; check each cites existing IDs; check that numbers, directions and entities match the records; reject any unsupported sentence.
5. Output: report plus verification log; unsupported content removed or the report rejected.
6. Human review state required before a report is marked final.

### 14.3 Evaluation
| Setting | Description |
|---|---|
| S1 | Unconstrained summary from the prediction only |
| S2 | Retrieved evidence supplied; no verifier |
| S3 | Retrieved evidence plus deterministic verifier |

| Measure | How |
|---|---|
| Unsupported-claim rate | Automatic claim extraction matched to the schema, plus a blinded human audit on a sample |
| Claim support rate | Share of verifiable claims supported |
| Citation accuracy | Evidence IDs that exist and match the claim |
| Completeness | Fraction of key evidence mentioned |
| Readability | Rubric score |
| Agreement | Inter-rater agreement for human audit |

Use at least two model families so conclusions do not depend on one model. Keep the generator independent of the classifier. Local models are acceptable for development.

### 14.4 Safety constraints
- Prohibit wording that asserts guilt, ownership, or intent.
- Include non-claims in every report.
- Log prompts, model versions and outputs for audit.

---

## 15. Serving, API, dashboard and security

### 15.1 API design
| Topic | Plan |
|---|---|
| Framework | Typed web framework with schema validation and automatic documentation |
| Endpoints | Health; model and version listing; score a transaction or address from a registered dataset ID; fetch evidence object; list heuristics; request a report (when available) |
| Inputs | Only identifiers or feature records with full provenance; reject caller-supplied model scores without provenance |
| Outputs | Evidence object only |
| Chain support | Bitcoin only; other chains return a clear unsupported response |
| Versioning | Versioned routes; response contains code, model and data versions |
| Errors | Typed error bodies, request IDs |

### 15.2 Security controls
| Risk [Audit] | Control |
|---|---|
| Unauthenticated access | Authentication and authorization; separate roles (viewer, analyst, admin) |
| CORS open to all | Restricted origin list |
| Single-threaded server | Production application server, concurrency limits, timeouts, size limits |
| Unsafe deserialization | Load only from a verified artifact registry; check hashes against an allowlist; use safe loading options; avoid pickle-based formats for externally sourced models; document the trust boundary |
| Version skew of pickles | Pinned environments; models retrained and exported in the pinned environment |
| Address validation weak | Per-network format and checksum validation |
| Public demo exposure | Public demo returns only validated signals with a visible banner; no synthetic components; rate limiting |
| Secrets | None in repo; environment-based configuration; secret scanning in CI |
| Logging | Structured logs, request IDs, no sensitive payload logging |

### 15.3 Dashboard
| View | Content |
|---|---|
| Case list | Decision status, calibrated risk, period reliability |
| Case detail | Evidence records with source pointers, uncertainty, components and states, heuristic hits with validation status |
| Graph view | Local subgraph around the subject with edges tied to evidence IDs |
| Period monitor | Drift indicator, metric trends for labeled periods, abstention rates |
| Report view | Grounded report with verification log and review status |
| About | Non-claims, data provenance, model cards |

### 15.4 Deployment
- One container build context at the repo root; no duplicated source trees.
- Environment parity with CI; pinned dependencies.
- Deployments only from tagged releases that pass CI.
- Public instance is optional and treated as a demo.

---

## 16. Engineering, MLOps, testing and reproducibility

### 16.1 Target repository structure
```
chainguard-trace/
├── README.md                     # scope, validated claims, quickstart
├── PROTOCOL.md                   # research protocol (RQs, splits, metrics, statistics)
├── CLAIMS.md                     # claims register with evidence links
├── CHANGELOG.md
├── LICENSE
├── pyproject / requirements lock # exact pins
├── configs/
│   ├── data/                     # dataset manifests and terms
│   ├── splits/                   # versioned split files
│   ├── models/                   # per-model search spaces and final configs
│   ├── reliability/              # calibration, abstention, drift thresholds
│   ├── fusion/
│   └── serving/
├── data/                         # git-ignored; raw, interim, processed (versioned externally)
├── src/chainguard_trace/
│   ├── ingestion/                # Elliptic, Elliptic++, adapters, manifests
│   ├── schema/                   # transaction schema, evidence schema, versions
│   ├── audit/                    # data audit, leakage checks
│   ├── features/                 # native, structural, temporal, neighbor, quality
│   ├── forensics/                # clustering, tracing, peel/fan/CoinJoin, service tags
│   ├── models/
│   │   ├── tabular/
│   │   ├── graph/
│   │   ├── temporal/
│   │   └── anomaly/
│   ├── training/                 # trainers, tuning, early stopping, seeds (extends current src/training)
│   ├── calibration/
│   ├── uncertainty/              # abstention, drift/OOD
│   ├── explain/
│   ├── fusion/
│   ├── evidence/                 # builder, validator
│   ├── reporting/                # retrieval, generation, verifier
│   ├── evaluation/               # metrics, per-step reports, bootstrap, ablations
│   └── utils/
├── api/
├── dashboard/
├── research/
│   └── engine_w/                 # retired BitcoinHeist classifier, report, model card
├── experiments/                  # run configs, indexes, figures
├── notebooks/                    # audit, EDA, results, one end-to-end demo
├── tests/
│   ├── unit/
│   ├── leakage/
│   ├── integration/
│   ├── contract/                 # evidence schema, API
│   └── regression/               # frozen small-fixture metrics
├── deployment/                   # Dockerfiles (root context), compose, blueprint
├── docs/                         # architecture, data, ethics, decisions, model cards, assets
└── .github/workflows/
```

### 16.2 Migration map from the current repo [Audit]
| Current | Destination |
|---|---|
| `src/training/*` | `training/`, `evaluation/`, `ingestion/` (generalized beyond BitcoinHeist) |
| `src/models/elliptic_gnn.py` | `models/graph/` (fix scaler scope, add save/load, validation use) |
| `src/models/ransomware_model.py` | `research/engine_w/` |
| `src/graph_analysis.py` | `forensics/` |
| `src/anomaly_detection.py` | `models/anomaly/` and `uncertainty/` |
| `src/risk_scoring.py` | `fusion/` and `evidence/` (rewrite) |
| `src/model_serving.py`, `serve_models.py` | `api/` (rewrite on a typed framework) |
| `src/multichain_pipeline.py` | `schema/` and `ingestion/` (schema only) |
| `docs/*Engine W*` | `research/engine_w/` and `docs/` |
| `tests/*` | split into the new test folders, preserving existing coverage |

### 16.3 Configuration and tracking
- Every run reads a config; nothing hard-coded.
- Run manifest records: code commit and dirty flag, config hash, dataset hashes, split ID, seeds, environment, metrics, artifacts. (Your current manifest already covers most of this for Engine W.)
- Experiment tracker holds runs and plots; its exports are archived with the paper artifacts.
- Data and model artifacts versioned externally; git holds pointers and hashes.

### 16.4 Testing strategy
| Layer | Tests |
|---|---|
| Unit | Metric functions against hand-computed values; split generators; feature functions; schema validators |
| Leakage | Scaler fit scope equals training only; test steps absent from fit data; no step overlap across splits; neighbor features use permitted edges; thresholds fit on validation only; unknown labels excluded from metrics |
| Integration | Tiny fixture dataset end to end: ingest → split → train → calibrate → abstain → evidence |
| Contract | Evidence schema; API request/response; version fields present; component state rules |
| Regression | Frozen small-fixture metrics with tolerance; calibration outputs; explanation stability |
| Safety | Synthetic data cannot enter evaluation without the explicit flag; non-Bitcoin requests rejected; reports cannot contain uncited sentences |
| Security | Unsafe-loading paths blocked; auth required; CORS limited |
| Performance | Latency and memory budgets on reference hardware |

CI runs lint, type checks, unit, leakage, contract and integration tests on every push. Heavier experiments run manually with tracked manifests.

### 16.5 Reproducibility package
- Split files, seeds, configs, manifests, environment lock, container recipe.
- A single reproduction script path documented in the README: from clean checkout and downloaded data to the headline tables.
- Tolerance statement for numerical differences across hardware.
- Release of checkpoints and derived artifacts only where dataset terms allow [Unverified].

---

## 17. Compute and performance plan

| Workload | Resource | Notes |
|---|---|---|
| Audits, feature engineering, tabular models | CPU | Primary workflow |
| Elliptic GNNs (full-batch, small hidden size) | Local GPU (RTX 2050-class laptop, limited memory) | Feasible at current scale [Proposal] |
| Elliptic++ actors and temporal models | Neighbor sampling, mini-batches; cloud GPU fallback | Memory budget measured in Phase 3 week 1 |
| Hyperparameter search | Fixed trial budget per family | Avoid unequal tuning |
| Explanations | Sampled evaluation sets | Cost grows with graph size |
| LLM reporting | Small local model first; hosted model for the comparison | Log model versions |

Decisions to make in Phase 1: cloud budget ceiling, maximum run time per experiment, storage plan for Elliptic++ and artifacts.

---

## 18. Experiment catalog

| ID | Experiment | Purpose | Key outputs | Acceptance |
|---|---|---|---|---|
| E0 | Data audit | Understand and document data | Audit report; manifests | Reviewed and committed |
| E1 | Leakage test suite | Prove protocol is enforced | Passing tests | CI green |
| E2 | Baseline ladder, fixed split | RQ1 groundwork | Table: rungs 0–3 with intervals | Five seeds, same eligible set |
| E3 | Static graph models | RQ1 | Rung 4 results; reference-implementation check | Library parity documented |
| E4 | Rolling-origin evaluation | Stability, H2, H3 | Per-window metrics | Windows from split files |
| E5 | Pre/post-shift analysis | RQ3 | Metrics before and after step 43; feature drift analysis | Plots plus written analysis |
| E6 | Temporal and hybrid models plus ablations | RQ2 | Ablation table | Each component removed once |
| E7 | Calibration study | RQ4 groundwork | ECE and Brier per period; method comparison | Calibrators fitted on validation only |
| E8 | Abstention and drift study | RQ3, RQ4 | Risk-coverage curves; drift lead time | Policy frozen before test |
| E9 | Fusion study | Replace fixed weights | Stacking vs rules vs single models; tier quality | Tier table |
| E10 | Explanation evaluation | RQ5 | Fidelity, stability, sparsity, planted motifs, small human study | Pre-set criteria |
| E11 | Heuristics validation | Validate detectors | Detector precision/recall on labeled or planted cases | Reported with validation status |
| E12 | Elliptic++ transaction transfer | RQ7 | Cross-dataset results | Column reconciliation done |
| E13 | Elliptic++ address-level task | RQ7 | Address results; heuristic comparison | Address-disjoint temporal split |
| E14 | Grounded report evaluation | RQ6 | Three-setting comparison; human audit | At least two LLM families |
| E15 | Efficiency and robustness | Practicality | Latency, memory; missing-data and incomplete-neighborhood tests | Budgets met or documented |
| E16 | Engine W summary (reuse) | Supporting finding | Condensed result and model card | Link to existing report |
| E17 | Reproduction run | G8 | Independent rerun from clean checkout | Within tolerance |

**Robustness tests in E15:** missing node attributes, incomplete neighborhoods, delayed observations, volume shift. These measure reliability under incomplete evidence. They are not a design for evading monitoring.

---

## 19. Phased roadmap

Weeks are relative to the start of Phase 0 (after the pre-Phase 0 checklist). Adjust after Phase 1 measures effort.

### Phase 0: Integrity fixes (weeks 1–2)
| Task | Deliverable |
|---|---|
| Fix Elliptic scaler to fit on training steps only | Leakage test passing |
| Use validation set for early stopping and threshold | Config option plus tests |
| Implement save and load for the Elliptic pipeline | Round-trip test |
| Make evaluation without an explicit held-out set raise an error in legacy classes | Tests |
| Retire legacy ransomware serving path (research-only) | Moved to `research/engine_w/` |
| Require provenance for every component score in the risk engine | Schema change plus tests |
| Regenerate or remove stale registry files | Registry reflects real runs only |
| Align README, notes and docs with the claims register | Updated text |
**Exit criteria:** no fabricated or derived signals; no in-sample evaluation; no unscoped preprocessing; tests and CI green; claims register seeded.

### Phase 1: Protocol and audit (weeks 3–5)
| Task | Deliverable |
|---|---|
| Write PROTOCOL.md (RQs, hypotheses, decision rules, splits, metrics, statistics) | Reviewed document |
| Download and hash Elliptic++; reconcile with Elliptic | Audit report, manifest |
| Build split files (fixed, rolling, pre/post shift, address-disjoint) | Versioned files |
| Generalize `src/training` to Elliptic datasets | Shared evaluation framework |
| Read and record dataset terms | Documented |
| Choose tracking, versioning and compute plan | Decision record |
**Exit criteria:** audit and manifests committed; splits frozen; leakage tests cover every split.

### Phase 2: Baselines (weeks 6–8)
| Task | Deliverable |
|---|---|
| Rungs 0–3 on Elliptic | Baseline table with intervals |
| Heuristics-only scorer (Rung 1) | Baseline plus validation status |
| Rolling-origin and pre/post-shift baselines | Plots and analysis |
| Move the audit's Random Forest and GraphSAGE comparison into the framework | Reproducible runs |
**Exit criteria:** best tabular baseline established; per-step curves available; E2, E4, E5 baselines complete.

### Phase 3: Graph and temporal models (weeks 9–13)
| Task | Deliverable |
|---|---|
| Library parity check for GCN and GraphSAGE | Parity report |
| GAT; edge-direction and depth ablations | Results |
| Neighbor sampling and mini-batching | Scalable training path |
| Temporal model; hybrid model with gating; ablations | Ablation table |
| Elliptic++ transaction transfer | E12 results |
**Exit criteria:** H1 and H2 decided per the pre-set rules, including if negative; compute plan validated.

### Phase 4: Reliability layer (weeks 14–17)
| Task | Deliverable |
|---|---|
| Calibration methods and per-period evaluation | E7 results |
| Uncertainty signals; abstention policy; coverage-risk curves | E8 results |
| Drift detector and lead-time analysis | H3 decision |
| State-aware fusion model; tier evaluation | E9 results |
| Provenance enforcement in the fusion API | Tests |
**Exit criteria:** policies frozen on validation; reliability tables complete; H3 and H4 decided.

### Phase 5: Explainability, evidence and heuristics (weeks 18–21)
| Task | Deliverable |
|---|---|
| Evidence schema v1 and validators | Schema document, tests |
| Tree and graph explanations; evaluation suite; planted-motif tests | E10 results |
| CoinJoin handling; service tagging; detector validation | E11 results |
| Elliptic++ address-level experiments | E13 results |
**Exit criteria:** all outputs pass schema validation; explanation criteria evaluated; detectors labeled validated or unvalidated.

### Phase 6: Reporting layer (weeks 22–23)
| Task | Deliverable |
|---|---|
| Retrieval, generation and deterministic verifier | Working pipeline |
| Three-setting comparison with human audit | E14 results |
**Exit criteria:** unsupported-claim rates measured per setting; prompts and model versions archived.

### Phase 7: Serving, dashboard, hardening (weeks 24–26)
| Task | Deliverable |
|---|---|
| Typed API with authentication, restricted CORS, rate limits | Secured service |
| Verified artifact loading with allowlist | Security tests |
| Dashboard views (Section 15.3) | Usable investigator interface |
| Containers from repo root; release process | Tagged release |
| Robustness and efficiency tests | E15 results |
**Exit criteria:** security checklist passed; public demo (if any) shows only validated signals with banner.

### Phase 8: Paper and release (weeks 27–30)
| Task | Deliverable |
|---|---|
| Final runs with frozen configs; reproduction run | E17 |
| Claims register reconciliation | Every statement mapped to an experiment |
| Paper, figures, limitations, ethics statement | Submission-ready manuscript |
| Artifact release (code, configs, splits, permitted artifacts) | Public package |
**Exit criteria:** independent clean-checkout reproduction within tolerance; claims register has no unsupported claim.

**Total:** about 30 weeks. If time is short, descope in this order: reporting layer (Phase 6), address-level experiments (E13), temporal hybrid ablations beyond the main four, dashboard polish. Do not descope Phases 0–2 or the reliability layer.

---

## 20. Risk register

| ID | Risk | Likelihood | Impact | Mitigation | Owner trigger |
|---|---|---|---|---|---|
| R1 | Tuned tabular model beats all graph and temporal models | High | Medium | Pre-committed negative-result framing; lead with reliability contribution | Phase 3 exit |
| R2 | Distribution shift makes late-period results unusable | High | High | Drift detector, abstention, "unreliable period" status; analyze rather than hide | Phase 4 |
| R3 | Elliptic++ files differ from expectations (features, IDs, labels) | Medium | Medium | Reconciliation audit before any use; document differences | Phase 1 |
| R4 | Compute limits for temporal or sampled training | Medium | Medium | Memory budget early; cloud fallback; scale-down plan | Phase 3 week 1 |
| R5 | Label noise and unknown majority limit conclusions | High | Medium | State limits; sensitivity analysis excluding doubtful classes | Phase 1 |
| R6 | Novelty overlap with recent temporal models | Medium | Medium | Do not claim architecture novelty; verify related work in Phase 1 | Phase 1 |
| R7 | Dataset licensing prevents releasing derived artifacts | Medium | Medium | Read terms in Phase 1; release code and configs only if needed | Phase 1 |
| R8 | Public repo and live service continue showing old behavior | High until fixed | High | Merge, push, suspend or redeploy; add CI and release gating | Pre-Phase 0 |
| R9 | Pickle and version-skew failures on load | Medium | Medium | Pins; retrain in pinned env; checksum allowlist | Phase 0, 7 |
| R10 | Scope creep (Engine C, multi-chain, new datasets) | High | High | Decision log; separate tracks; change control | Ongoing |
| R11 | Explainer outputs unstable or unfaithful | Medium | Medium | Report as finding; fall back to simpler attribution | Phase 5 |
| R12 | LLM reports contain unsupported claims despite verification | Medium | Medium | Strict verifier; human review; reject on failure | Phase 6 |
| R13 | Time overrun | Medium | Medium | Descope order in Section 19; checkpoint reviews at each phase exit | Ongoing |
| R14 | Misuse of outputs as proof | Low–Medium | High | Non-claims everywhere; language rules; intended-use statement | Ongoing |
| R15 | Single maintainer; bus factor | Medium | Medium | Documentation, tests, decision log, reproducible environment | Ongoing |

---

## 21. Ethics, legal and responsible release

1. **Intended use:** research and decision support for analysts; not automated enforcement.
2. **Harms to consider:** false accusations; exposure of legitimate privacy-tool users; bias toward patterns common in some services; misuse by adversaries to tune evasion.
3. **Controls:** abstention and explicit uncertainty; human review required before any report is final; no identity or ownership claims; language review of templates.
4. **Evasion risk:** robustness experiments describe reliability under incomplete data and drift. Do not publish step-by-step guidance for defeating detection.
5. **Data terms:** read and document each dataset's licence; respect redistribution limits; do not republish raw data.
6. **Repository licence:** align the project licence with dataset terms; resolve the existing contradiction between README text and LICENSE.
7. **Privacy:** only public blockchain data in datasets; no attempt to link addresses to real-world identities.
8. **Disclosure:** the paper states label limits, heuristic limits, shift behavior and negative results.
9. **Review:** before public release, a checklist review covering claims, wording, licences and security.

---

## 22. Publication plan

### 22.1 Contribution framing (in order of strength)
1. A **leakage-aware temporal evaluation protocol** with per-step and rolling-origin reporting, including documented shift behavior and a negative BitcoinHeist result.
2. A **reliability layer**: calibration, abstention and drift detection with measured coverage-versus-risk behavior.
3. **Evidence-linked explanations** with tested fidelity and a typed evidence schema.
4. **Grounded reporting** with a deterministic verifier and measured unsupported-claim reduction.
5. A **reproducible package** (splits, seeds, configs, manifests).
6. Optional: the hybrid temporal model and ablations, reported honestly.

### 22.2 Title directions (draft)
- Reliability-focused: honest temporal evaluation, calibrated abstention and evidence grounding for Bitcoin transaction risk analysis.
- Results-driven alternative if the model contribution proves stronger: a temporal graph approach with reliability analysis.

### 22.3 Paper outline
Abstract; Introduction; Related work (verify and cite recent temporal, explainability and data-quality work) [Unverified]; Problem and data; Protocol; Methods; Experiments; Reliability results; Explanation and evidence results; Reporting results; Discussion and limitations; Ethics; Conclusion; Appendix with splits, seeds and manifests.

### 22.4 Venues
Candidates to evaluate (check scope, deadlines, formatting, fees and review model at submission time) [Unverified]: digital-forensics and security journals and conferences, applied machine-learning and financial-crime workshops. Select after Phase 4 based on the strongest result.

### 22.5 Preprint and artifact policy
Post a preprint when the claims register is reconciled. Release code, configs, split files and permitted artifacts with the paper.

---

## 23. Claims discipline and definition of done

### 23.1 Claims register
A single file maps every public claim to: statement, location, experiment ID, status (supported, partly supported, unsupported, retired), evidence link. Rules:
1. No claim enters README, paper, dashboard or API text without a register entry.
2. Unsupported claims are removed, not softened.
3. Changes to results trigger review of dependent claims.

### 23.2 Language rules
- Use "risk score", "lead", "flag for review".
- Avoid "criminal", "launderer", "proven", "verified", "court-ready", "enterprise-grade".
- Always attach the evaluation setting to a performance statement ("on Elliptic steps 40–49 with …").

### 23.3 Definition of done (project level)
- [ ] All Phase exit criteria met
- [ ] Leakage tests cover every split and pass in CI
- [ ] Five-seed results with time-block intervals for every headline number
- [ ] Calibration, abstention and drift results for each model class used in serving
- [ ] Every API output validates against the evidence schema; no unprovenanced signals
- [ ] Explanations evaluated with the criteria set in the protocol
- [ ] Heuristics labeled validated or unvalidated in all outputs
- [ ] Security checklist passed; no unauthenticated administrative or scoring endpoints
- [ ] Claims register reconciled; README, paper and docs match
- [ ] Independent clean-checkout reproduction within tolerance
- [ ] Ethics and licence review completed

---

## 24. Phase 0 detailed backlog

| # | Task | Files / areas (current repo) | Acceptance test |
|---|---|---|---|
| 0.1 | Compute normalization statistics from training steps only; apply to validation and test | Elliptic data preparation in the GNN module | Leakage test: changing test data does not change fitted statistics |
| 0.2 | Use validation split for early stopping and threshold selection; log chosen threshold | Elliptic trainer | Test: threshold derived from validation only |
| 0.3 | Add save and load for the Elliptic pipeline; fix the training CLI call | GNN module, `train.py` | Round-trip test; CLI completes on a small fixture |
| 0.4 | Make legacy classifier and suite fail unless an explicit held-out set is supplied | Ransomware module | Test: omitted eval set raises an error |
| 0.5 | Move Engine W code, docs and model card under `research/engine_w/` | Models, training, docs | Imports updated; tests pass |
| 0.6 | Require per-signal provenance (model ID, version, data source, evaluation state) in the risk engine and API | Risk scoring, serving | Contract tests; rejected without provenance |
| 0.7 | Remove or regenerate exported models and registry; no 500-row artifacts in serving paths | Exported models, serve script | Registry contains only real-run artifacts or is empty with a clear status |
| 0.8 | Remove synthetic fallback from all evaluation paths; keep an explicit demo flag with data-source stamp | Data loading | Test: evaluation with missing data fails loudly |
| 0.9 | Replace Elliptic sampling by random nodes with sampling by whole steps | Data loading | Test: sampled steps contiguous or whole |
| 0.10 | Seed the claims register and fix README/notes wording | Docs | Review checklist |
| 0.11 | Add typed unit tests for metrics (average precision, MCC, FPR, precision at top-k) | Evaluation module | Match hand-computed references |
| 0.12 | Add CI gates: tests, leakage tests, lint, type check | Workflows | Required checks on main |

---

## 25. Appendices

### A. Glossary
| Term | Meaning here |
|---|---|
| Time step | Elliptic's discrete period index (1–49) |
| Illicit / licit / unknown | Dataset annotation classes; not legal findings |
| Rolling origin | Repeated evaluation with a training window that moves forward in time |
| Selective risk | Error rate among cases where the system chose to predict |
| Coverage | Share of eligible cases that received a prediction |
| Calibration | Agreement between predicted probabilities and observed frequencies |
| Abstention | Declining to output a risk class because evidence is insufficient or unreliable |
| Drift | Change in data or score distributions over time |
| Evidence record | Typed, source-linked fact supporting a decision |
| Unvalidated heuristic | A rule-based detector with no measured accuracy yet |

### B. Metric definitions in words
- **Average precision:** area under the precision-recall curve computed as a weighted sum of precisions at each threshold; primary ranking metric for the rare illicit class.
- **MCC:** correlation-style score using all four confusion-matrix cells; robust under imbalance.
- **Precision at top-k:** share of illicit nodes among the k highest-scored cases; reflects analyst workload.
- **ECE:** weighted average gap between confidence and accuracy across probability bins.
- **Brier score:** mean squared difference between predicted probability and outcome.
- **Time-to-collapse:** number of steps between the end of training and the first step where rolling performance falls below a declared fraction of early performance.
- **Claim support rate:** supported verifiable claims divided by all verifiable claims.

### C. Decision log (seed entries)
| ID | Date | Decision | Status |
|---|---|---|---|
| D-A | 2026-12-10 | Engine C separate track | Proposed |
| D-B | 2026-12-10 | Elliptic primary, Elliptic++ secondary | Proposed |
| D-C | 2026-12-10 | Engine W research-only; public endpoint retired | Proposed (aligned with existing D-1) |
| D-D | 2026-12-10 | Paper leads with reliability protocol | Proposed |
| D-E to D-G | 2026-12-10 | Optional datasets later; GenAI last; shared evaluation code | Proposed |

### D. Open items to resolve early
1. Dataset terms for Elliptic, Elliptic++, BitcoinHeist (read and record).
2. Elliptic++ column differences versus Elliptic; label and time alignment.
3. Verification of the recent literature named in the proposal (temporal and feature-gated models, data-quality critiques, large Bitcoin graph dataset, Elliptic2 figures).
4. Whether the public service is live and what code it runs.
5. Compute budget and cloud fallback.
6. Whether the Elliptic RF-versus-GraphSAGE gap survives tuning and multiple seeds.
7. Venue shortlist and deadlines.
8. Human-evaluation resources for explanation and report audits (reviewers, rubric, consent and compensation if applicable).

