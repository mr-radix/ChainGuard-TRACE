# ChainGuard-TRACE: Next Plan (Remediation After Independent Audit)

**Based on:** independent audit of commit `87a5b47` (2026-12-10), verdict **NOT READY**, overall score **6.6 / 10**.
**Goal:** reach **RELEASE-READY** (no open S1 or S2 findings, all registered claims reproduced) and then submit.
**Format:** no code. Tables, acceptance criteria and ordering only.

---

## 1. Where you stand

**Strong (keep and protect):**
- Phase 0 integrity fixes are real and verified: leakage probes pass, save/load round-trips, no fabricated signals, `requirements.lock.txt` matches the environment, 108 tests pass with data present, ruff and mypy are clean.
- Experiments E2–E13, E15 reproduce bit-for-bit or within tolerance. Reproducibility scored 8.5.
- Negative results are reported honestly (H1, H3, E11 heuristics at zero precision and recall).
- Heuristics are labeled `unvalidated`; secrets scan is clean.

**Broken (must fix before any release or paper):**

| Area | Problem | Severity |
|---|---|---|
| Serving | `/v1/score` is a stub: ignores input, always returns `insufficient_evidence`, loader unwired | S1 |
| Reporting | E14 used zero LLMs, 20 cases, templates designed to fail; its numbers are artifacts | S1 |
| Verifier | 5 of 10 adversarial probes bypass `verify_report` | S1 |
| Protocol | H2 not run on rolling windows; hybrid_full does not beat its own ablation | S2 |
| Protocol | H4 has no confidence intervals or risk-coverage curve | S2 |
| Claims | CLAIMS.md marks H2, H4, H6 "Supported" when the evidence does not support it | S2 |
| Docs | README stale (Phase 0 "pending", 74 tests, Elliptic++ "not downloaded"); RENDER doc has multi-chain claim | S2 |
| Security | Legacy `src/model_serving.py` (CORS `*`, unverified `joblib.load`); `/v1/score` blocks only one score key; container runs as root | S2/S3 |

**Core diagnosis:** the research core is sound; the **delivery layer** (API, reporting, docs, claims) does not yet match what the research says. Fixing it is mostly honesty and wiring, not new science.

---

## 2. Operating rules for this phase

1. **Truth before features.** Correct the claims and docs first (Stage 1). No new result may be added while a known-false claim is registered.
2. **Amend, do not rewrite.** Any change to a decision rule, sample size or method is an **amendment in PROTOCOL.md** with date, reason and author, written **before** the rerun it governs. Original results stay archived.
3. **No test-set tuning.** The H3 drift negative result and the H2 hybrid result cannot be "fixed" by tuning on steps 40–49.
4. **Negative results stay negative.** If hybrid_full does not beat its ablation, H2 is reported as not supported.
5. **One owner per finding;** each closes with evidence the re-auditor can recompute.
6. **Rename new finding IDs** from the audit to avoid collision with the earlier review: use **R2-N1 … R2-N12** (the second audit's N1–N12).

---

## 3. Stage plan overview

| Stage | Focus | Duration | Gate to leave stage |
|---|---|---|---|
| 1 | Truth in claims and docs | Days 1–3 | CLAIMS.md and README match evidence |
| 2 | Protocol amendments | Days 3–5 | Amendments merged before any rerun |
| 3 | Critical code: API and verifier | Weeks 1–3 | S1 items closed with tests |
| 4 | Experiments: H2, H4, E10, E14, manifests | Weeks 3–6 | Reruns on clean HEAD; claims updated from results |
| 5 | Security, structure, hygiene | Weeks 5–7 | S2/S3 security items closed |
| 6 | Re-audit and release gate | Weeks 7–8 | Verdict RELEASE-READY or conditional with all conditions closed |
| 7 | Paper and artifact release | Weeks 9–12 | Claims register reconciled |

Stages 3 and 5 can overlap. Stage 4 depends on Stage 2 and on the verifier fix for E14.

---

## 4. Stage 1: Truth in claims and docs (days 1–3)

| ID | Task | Acceptance |
|---|---|---|
| 1.1 | Downgrade CLAIMS.md: **H2 → Not supported / inconclusive; H4 → Inconclusive (no CIs); H6 → Unverified (E14 invalid)**. Add a note citing the audit. | Status matches the audit's verdict table; no "Supported" without reproduced evidence |
| 1.2 | Mark E14 results in all docs as **"template simulation, not an LLM evaluation"** until rerun | Banner in the E14 report, model card and CLAIMS.md |
| 1.3 | Rewrite README: Phase status, 108 tests, Elliptic++ present locally, new layout (`src/chainguard_trace/`, `api/`, `PROTOCOL.md`, `research/engine_w/`), non-claims, honest results summary including negatives | README has no statement contradicting HEAD; checked by the re-audit grep |
| 1.4 | Fix `docs/RENDER_DEPLOYMENT.md` title and body (remove multi-chain wording); state serving status honestly (stub until Stage 3) | No banned terms anywhere in docs |
| 1.5 | Add a **status banner** to the API docs and dashboard: "scoring endpoint under construction" until R2-N1 closes | Banner present |
| 1.6 | Suspend any public deployment until Stage 3 finishes | Documented in DECISIONS.md |
| 1.7 | Add banned-term and stale-count checks to CI (grep-style test over README and docs) | CI fails on "court-ready", "verified" label, "proven", multi-chain detection, stale test counts |

---

## 5. Stage 2: Protocol amendments (days 3–5)

Write these into PROTOCOL.md as dated amendments **before** rerunning anything.

| Amendment | Content |
|---|---|
| A1 Reproduction tolerance | Deterministic models: exact to 1e-4. Stochastic models: within one standard deviation of the 5-seed mean. Latency: within 3× on different hardware, reported as informational. (R2-N10) |
| A2 H2 evaluation | Hybrid and static models evaluated on the same rolling-origin windows (w1–w4); H2 supported only if the temporal advantage holds on at least two windows **and** hybrid_full beats hybrid_static_no_temporal outside the interval. |
| A3 H4 evaluation | Risk-coverage curve over a declared coverage grid; selective risk and always-predict risk compared with time-block bootstrap 95% CIs; supported only if intervals do not overlap at the declared operating coverage. |
| A4 E10 size | At least 100 flagged cases **per model class** (tabular and graph), plus a documented human-usefulness mini-study (small, blinded, rubric defined in advance). |
| A5 E14 design | At least 30 cases; at least two LLM families (local models acceptable, e.g. via a local runner); fixed prompts archived; three settings S1/S2/S3 as planned; human audit sample; real dataset identifiers as evidence pointers. |
| A6 Manifest requirements | Every reported result comes from a **clean-HEAD** run whose manifest includes commit, dirty=false, config hash, dataset hashes, split ID, seeds and environment. |
| A7 Verifier acceptance | The verifier must reject 100% of the adversarial suite (Section 6.2) before E14 is run. |
| A8 Drift (H3) | H3 stays **negative as originally registered**. Any improved detector is a **new hypothesis (H3b)** developed on training/validation and rolling windows only, confirmed once on Elliptic++ held-out periods. |

---

## 6. Stage 3: Critical code (weeks 1–3)

### 6.1 Serving: make `/v1/score` real (R2-N1, R2-N2, R2-N3, SEC-2)

**Design decisions to record first (DECISIONS.md)**
| Decision | Recommendation |
|---|---|
| Serving scope | Score **dataset-registered identifiers** (Elliptic transaction IDs; Elliptic++ actor IDs where applicable) from a local indexed feature store. The system has no live-chain feature pipeline, so arbitrary addresses cannot be scored; say so in the API contract. |
| Champion model | The best **validated** configuration from the reliability study (calibrated tabular model with abstention and state-aware fusion), not the GNN, since H1 is negative. |
| Framework | Adopt the typed framework from the plan, pin it in the lock file, and extend CI accordingly. FastAPI, uvicorn and pydantic were not installed in the audited environment. |

**Work items**
| ID | Task | Acceptance |
|---|---|---|
| 6.1.1 | Build a **release script** that exports the champion from a clean-HEAD run into an artifact folder with a manifest (commit, config, data hashes, split ID, seed, metrics) and an allowlist entry (SHA-256) | Artifact folder reproducible from a clean checkout |
| 6.1.2 | Wire the **verified artifact loader** into startup; refuse to start serving if an artifact fails the allowlist check | Test with a tampered artifact: service refuses |
| 6.1.3 | `/v1/models` lists real loaded models with versions, data source, calibration status, validation period | Non-empty after release build |
| 6.1.4 | `/v1/score`: look up features by identifier, run calibrated model, apply abstention and drift status, build the full evidence object with provenance and real source pointers | Output validates against the evidence schema; decision statuses occur across a sample of real cases |
| 6.1.5 | **Strict input schema with allowlisted fields**; reject every score-like key (score, gnn_score, tabular_score, risk_score, calibrated_risk, probability, and unknown extras) with HTTP 422 | Probe suite rejects all variants |
| 6.1.6 | Handle malformed Content-Length, oversized and malformed bodies with typed 4xx errors | Probes return 400/413/422, never 500 |
| 6.1.7 | Concurrency, timeout and request-size limits on a production server | Small burst test passes; no crash |
| 6.1.8 | Contract test: every `/v1/score` response validates against the schema and contains no component without provenance | CI contract test |
| 6.1.9 | Remove the stub behavior and any dead code paths | No stub left (grep-checked) |

### 6.2 Verifier hardening (R2-N5)

**Principle:** stop parsing free text. Generate **claims first**, render prose second.

| ID | Task | Acceptance |
|---|---|---|
| 6.2.1 | Define a **structured claim format**: evidence ID, field, value, direction, entity, each with a type | Schema document |
| 6.2.2 | The generator emits structured claims; sentences are rendered from claims by a deterministic renderer. Free-form sentences are not allowed in the final report | Report contains only rendered claims |
| 6.2.3 | Verifier checks every claim against the evidence object: ID exists, field exists, **value matches within a declared tolerance, direction matches, entity belongs to the evidence context**, one claim per ID-field pair (deduplicate) | Unit tests per rule |
| 6.2.4 | Include the decision block: decision status and calibrated risk are verified like any other claim | Probe 1 closed |
| 6.2.5 | Reject any number in a sentence that is not bound to a verified claim; reject sentences with two or more numeric assertions unless each is verified | Probe 2 closed |
| 6.2.6 | Ban lexicon: guilt, ownership, intent, "proven" | Probe 6 closed |
| 6.2.7 | Make the **10 audit probes permanent regression tests**, plus new ones: wrong units, rounding games, reordered evidence, copied sentence with changed ID, Unicode lookalikes, empty claims, claim referencing a record from another case | All rejected; suite in CI |
| 6.2.8 | Log verifier decisions in the report's verification log | Log present in output |

**Exit:** verifier rejects 100% of the adversarial suite (Amendment A7). Only then run E14.

---

## 7. Stage 4: Experiments (weeks 3–6)

Run everything on a **clean HEAD**, with manifests recording `dirty=false`. Archive the old runs in an `experiments/archive/` folder; do not delete them.

| ID | Experiment | Work | Acceptance |
|---|---|---|---|
| 7.1 | **H2 on rolling windows** (R2-N7) | Evaluate static GNNs, hybrid_full, hybrid_static_no_temporal, and the best tabular model on w1–w4 with 5 seeds; time-block bootstrap | Table per window; H2 verdict by amended rule; CLAIMS.md updated from the result (expect not supported unless the data say otherwise) |
| 7.2 | **H4 with CIs** (R2-N8) | Compute the risk-coverage curve over the declared grid with bootstrap intervals; report the operating point and the full curve | Curve plot plus table; H4 verdict by amended rule |
| 7.3 | **E10 expansion** (R2-N9) | At least 100 flagged cases per model class (tabular and graph); deletion, insertion, stability, planted-motif; add the small blinded human-usefulness study | Numbers per model class; study protocol and results archived |
| 7.4 | **E14 with real LLMs** (R2-N4, R2-N6) | At least 30 cases; at least two LLM families (local models acceptable); settings S1, S2, S3; real txIds as pointers; automatic claim matching plus a blinded human audit on a sample; archive prompts, model names and versions | Unsupported-claim rate per setting per model with intervals; inter-rater agreement; H6 verdict by amended rule |
| 7.5 | **Clean manifests** (R2-N10) | Rerun every reported experiment on clean HEAD with the full manifest fields | All manifests `dirty=false`, with hashes and environment |
| 7.6 | **Tolerance statement** | Add A1 to PROTOCOL.md and the README reproduction section | Present |
| 7.7 | **Optional H3b** | Only if you want a drift detector contribution: design on training and validation windows and rolling windows that do not include steps 40–49; confirm once on Elliptic++ held-out steps; register as a new hypothesis | If run: H3b result reported either way; H3 stays negative |

**Expected honest outcomes to plan for**
- H2 likely **not supported** (hybrid does not beat its ablation). Frame the temporal model as a negative result.
- H4 may hold at the single operating point; CIs decide.
- H6 depends on real LLM behavior; unconstrained settings may fail less than your templates did. Report whatever you get.
- The paper's lead remains the **reliability and temporal evaluation protocol**, consistent with decision D-D.

---

## 8. Stage 5: Security, structure and hygiene (weeks 5–7)

| ID | Task | Acceptance |
|---|---|---|
| 8.1 | **Remove or quarantine legacy `src/model_serving.py`** (CORS `*`, unverified `joblib.load`, no auth) and `serve_models.py`; update compose, docs and tests | No served code path with unverified loading |
| 8.2 | Container: add a non-root user; switch compose to the new Dockerfile; remove legacy `Dockerfile.model` (SEC-3) | Container runs as non-root; compose builds the new image |
| 8.3 | Replace pickle in `research/engine_w/` with a safe format or add a header warning and exclude from the served image (SEC-4) | Not importable by serving |
| 8.4 | Run an **offline-database dependency vulnerability scan** on a networked machine and record the result in the repo (unverified in the audit) | Report committed |
| 8.5 | Add coverage measurement; set a floor; list untested modules | Coverage report in CI |
| 8.6 | **Guard dataset-dependent tests** so they skip cleanly (with a clear message) when `Dataset/` is absent (R2-N12); keep leakage tests running on a tiny fixture so CI exercises them without the full data | Clean clone: 0 failures |
| 8.7 | Resolve absent planned modules: either implement minimal versions (`models/anomaly`, `tests/regression` with frozen small-fixture metrics) or **record a decision** removing them from the plan and updating the structure doc | Plan and repo agree |
| 8.8 | Provenance cleanup: replace synthetic positional pointers anywhere with real dataset identifiers | grep finds none |
| 8.9 | Dashboard: either implement the planned views against the real API (case list, evidence detail, period monitor, report view, about) or **descope with a decision record** and mark it "prototype" in docs | Plan matches reality |

---

## 9. Stage 6: Re-audit and release gate (weeks 7–8)

**Before requesting re-audit:** run the full test suite on a clean clone with and without data; run the repo's own banned-term and manifest checks; update CLAIMS.md from the new results.

**Re-audit scope (use the post-implementation audit prompt with `PHASE_SCOPE` focused):**
1. Live `/v1/score`, `/v1/models` and security probes (all score-key variants, malformed inputs, tampered artifact).
2. Verifier adversarial suite (audit's 10 probes + new ones).
3. E14 with real LLMs; recompute unsupported-claim rates on a fresh sample.
4. H2 and H4 recomputation under the amended protocol.
5. E10 at the expanded size.
6. CLAIMS.md versus README, docs, API text and dashboard.
7. Clean-clone test run and manifest check.
8. Container and dependency review.

**Release gate (all required):**
- No open S1 or S2 findings.
- Every registered claim reproduced or retired.
- Verifier rejects the full adversarial suite.
- `/v1/score` returns real, schema-valid, provenance-complete outputs.
- All reported results come from clean-HEAD manifests with hashes.
- README and docs match HEAD (checked automatically).

**Score targets for the re-audit**

| Dimension | Current | Target |
|---|---|---|
| Engineering completeness | 6.0 | ≥ 8.0 |
| Evaluation validity | 7.5 | ≥ 9.0 |
| Research rigor | 6.5 | ≥ 8.5 |
| Reproducibility | 8.5 | ≥ 9.0 |
| Reliability layer | 7.5 | ≥ 8.5 |
| Explainability | 6.5 | ≥ 8.0 |
| Evidence and provenance | 6.5 | ≥ 8.5 |
| Heuristics validity | 8.0 | ≥ 8.0 (hold) |
| Security | 5.5 | ≥ 8.0 |
| Claims honesty | 6.0 | ≥ 9.0 |
| Documentation | 5.0 | ≥ 8.5 |
| **Overall** | **6.6** | **≥ 8.5** |

---

## 10. Stage 7: Paper and release (weeks 9–12)

Proceed only after the gate in Section 9.

| Task | Notes |
|---|---|
| Lock the claims register | Each sentence in the paper maps to an experiment ID and manifest |
| Write results as they are | Negative H1, H2, H3 stated plainly; H4, H5, H6 reported with intervals |
| Narrative | Lead with the **temporal evaluation protocol, shift behavior, calibration and abstention, evidence grounding**; present Engine W decay and the step-43 collapse as supporting findings; present the temporal hybrid as an ablation study with a negative outcome |
| Limitations | Label uncertainty, unvalidated heuristics (E11 at zero), Bitcoin-only validity, no live-chain features, single dataset family |
| Ethics and licences | Re-check dataset terms before releasing derived artifacts (still unverified from earlier steps) |
| Venue selection | Shortlist venues and verify scope, deadlines, fees; choose after results are final |
| Artifact release | Code, configs, split files, manifests, allowed derived artifacts, reproduction instructions |
| Preprint | After the claims register is reconciled |

---

## 11. Risk register for this phase

| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| Real LLM evaluation reveals the grounded setting does not beat unconstrained | Medium | Medium | Publish as found; strengthen verifier, not the wording |
| Verifier hardening grows into a large project | Medium | Medium | Claims-first design keeps the verifier small; descope free text entirely |
| API wiring exposes missing feature-store work | Medium | Medium | Scope to dataset-registered identifiers (6.1 decision) |
| Reruns shift numbers by more than tolerance | Low–Medium | Medium | Archive both; explain; update claims from the rerun |
| Pressure to tune after seeing negative H2/H3 | Medium | High | Amendment rule A8; no test-set tuning |
| Time overrun | Medium | Medium | Descope order: dashboard polish, optional H3b, human-usefulness study size, then address-level extras. Never descope S1/S2 items |
| Dataset terms block artifact release | Medium | Medium | Release code, configs, splits and manifests only |
| Local LLM quality or availability limits E14 | Medium | Low–Medium | Use two smaller local families; document limits; keep prompts archived |

---

## 12. Master checklist

**Stage 1**
- [ ] CLAIMS.md downgraded for H2, H4, H6
- [ ] E14 results labeled "template simulation"
- [ ] README rewritten and accurate
- [ ] RENDER doc corrected; public deployment suspended
- [ ] Banned-term and stale-count checks in CI

**Stage 2**
- [ ] Amendments A1–A8 merged before reruns

**Stage 3**
- [ ] Release script, verified loader, real `/v1/score` and `/v1/models`
- [ ] Strict schema; all score keys rejected; malformed inputs handled
- [ ] Contract tests in CI
- [ ] Claims-first reporting with hardened verifier
- [ ] Adversarial suite permanent and 100% rejected

**Stage 4**
- [ ] H2 on rolling windows; H4 with CIs
- [ ] E10 at ≥100 flagged cases per model class; human study done
- [ ] E14 with ≥2 real LLM families on ≥30 cases
- [ ] All manifests clean and complete
- [ ] CLAIMS.md updated from new results

**Stage 5**
- [ ] Legacy serving removed; container non-root; compose updated
- [ ] Vulnerability scan recorded; coverage in CI
- [ ] Dataset-dependent tests skip cleanly on clean clone
- [ ] Planned-but-absent modules implemented or descoped with a decision
- [ ] Dashboard implemented or descoped honestly

**Stage 6**
- [ ] Independent re-audit: RELEASE-READY (or conditional with conditions closed)

**Stage 7**
- [ ] Claims register reconciled; paper drafted; artifacts released

---

## 13. Immediate next actions (do these first)

1. Edit CLAIMS.md for H2, H4 and H6 and label E14 as a template simulation.
2. Rewrite the README to match HEAD.
3. Suspend any public deployment.
4. Write amendments A1–A8 into PROTOCOL.md.
5. Decide the three open design choices: serving scope (dataset-registered IDs), champion model (calibrated tabular with abstention), framework (typed framework, pinned).
6. Start the claims-first verifier redesign: it unblocks E14.
