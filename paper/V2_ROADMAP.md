# ChainGuard-TRACE v2 Improvement Roadmap (Ledger Submission)

**Target Venue:** *Ledger* (or comparable peer-reviewed journal)  
**Baseline:** `paper/main.tex` / `paper/main.md` (`v0.1.1-trace`)  
**Methodology & Workflow:** Grounded in `gravitas` invariants, `research` / NVIDIA Deep Researcher Agent primary-source verification, Google Research PaperOrchestra multi-stage writing pipeline, and domain frameworks from Pearl (causal leakage), Huyen (ML systems & AI engineering), Géron (evaluation discipline), Prince (deep learning & GNNs), and Szeliski (figure engineering).

---

## 0. Verified Pre-Fix Audit Findings

Before editing any manuscript text or figures, the following discrepancies were verified against `experiments/phase*/manifest.json`, `paper/`, and `web/`:

1. **Figure 4 (`paper/figures/fig3_drift_psi.png`) contradicts the PSI threshold:**
   - Currently plots both `Feature-Mean Drift` and `Score PSI` as flat lines at `0.00` across steps `40–49`, and omits the `0.25` PSI alert threshold.
   - `experiments/phase4_reliability/manifest.json` (`e8_abstention_drift.per_step`) records actual `score_psi` values of `0.0178, 0.0182, 0.0123` (steps `40–42`) jumping to `0.4522, 0.2721, 0.4528, 0.2793, 0.4859, 0.4912, 0.4503` (steps `43–49`), and `drift_score` values of `0.5455–0.8852` (against threshold `0.9936`).
2. **Coverage and selective-risk mismatch:**
   - `experiments/phase4_reliability/manifest.json` (`e8_abstention_drift`) reports:
     - Operating point `0.9874` coverage: `selective_risk = 0.0251` (`95% CI [0.0154, 0.0391]`).
     - `risk_coverage_curve`: `0.50 → 0.0073`, `0.60 → 0.0137`, `0.70 → 0.0180`, `0.80 → 0.0213`, `0.90 → 0.0216`, `0.95 → 0.0228`, `0.98 → 0.0235`, `1.00 → 0.0281` (`[0.0182, 0.0422]`).
   - `paper/tables/ablation_reliability.tex` omits `0.9874`, `paper/main.tex` omits the `0.0251` risk value, and `web/src/pages/paperProtocolData.ts` lists `0.0273` instead of `0.0251`.
3. **Internal identifiers in academic prose:** Suite/decision codes (`E2`–`E15`, `D-25`–`D-27`) appear without self-contained academic descriptions.
4. **Mixed public and restricted datasets in tables:** `paper/tables/results_summary.tex` mixes public Elliptic rows with private Elliptic++ rows (`E11`–`E13`).
5. **Under-documented BitcoinHeist ("Engine W") and hyperparameters:** Missing split definitions, feature set, and failure-mode analysis; `baselines.py` (`n_estimators=150`, `aucpr`) vs. Phase 4/7 (`n_estimators=100`, `logloss`) differences are compressed into two appendix bullets.

---

## 1. Phase 1 — Priority 1 Corrections & Manifest Reconciliation

**Goal:** Fix all verified factual/visual inconsistencies using existing manifests (no new training required).

- [x] **1.1 Regenerate Figure 4 (`fig3_drift_psi.png` / `.pdf`):** Plot actual per-step `score_psi` and `drift_score` from `experiments/phase4_reliability/manifest.json`, with the `0.25` PSI threshold line and Step-43 marker clearly drawn.
- [x] **1.2 Reconcile Coverage & Selective Risk:** Standardize `0.9874 → 0.0251 [0.0154, 0.0391]` and `0.90 → 0.0216 [0.0120, 0.0368]` across `paper/main.tex`, `paper/main.md`, `paper/tables/ablation_reliability.tex`, and `web/src/pages/paperProtocolData.ts`.
- [x] **1.3 Replace Internal Jargon:** Rewrite `E2`–`E15` and `D-25`–`D-27` references in academic language, organizing all experiments into `E1`–`E6` (see Phase 4).
- [x] **1.4 Separate Public vs. Restricted Results:** Split consolidated results tables into **Public Reproducible (Elliptic, BitcoinHeist)** and **Restricted Local Research (Elliptic++)**.
- [x] **1.5 Expand BitcoinHeist ("Engine W") Documentation:** Detail dataset span, feature set, class imbalance (`0.0256` base rate), `0.0318` PR-AUC, and retirement rationale.

**Exit Gate:** Zero metric mismatches across `manifest.json`, `paper/`, and `web/`; regenerated Figure 4 visually verified.

---

## 2. Phase 2 — Causal Leakage Audit & Methodology Expansion

**Goal:** Strengthen methodological rigor and reproducibility using Pearl SCMs, Géron/Huyen evaluation discipline, and Prince GNN theory.

- [x] **2.1 Temporal Leakage Causal Analysis (`pearl-causal-inference`):**
  - Formalize the leakage DAG (`Train ← Future Block 575,059 → Test` and shared-address overlap).
  - Enumerate affected vs. unaffected features.
  - Document whether point-in-time reconstruction is feasible without raw Bitcoin blocks, and state explicitly which conclusions remain valid vs. which cannot claim leakage-free generalization.
- [x] **2.2 Temporal & Rolling-Origin Expansion:**
  - Extract exact definitions and per-window metrics for `w1..w4` from `experiments/phase3_graph_temporal/manifest.json` (`e6_rolling_origin`).
  - Add per-time-step (`40–49`) Precision, Recall, F1, AP, and 95% bootstrap confidence intervals, plus pre-shift (`40–42`) vs. post-shift (`43–49`) tables.
- [x] **2.3 Abstention Policy Justification:**
  - Explain the rationale behind the uncertainty band `[0.25, 0.65]`, `20%` missingness cap, and `0.25` Score PSI trigger.
  - Include the complete risk-coverage curve (`0.50` to `1.00`) and operating-point analysis.
- [x] **2.4 GNN Failure Analysis (`prince-deep-learning`):**
  - Explain 1-hop truncation, neighborhood label sparsity (`77.15%` unknown), and pre-aggregated local features causing message-passing noise/oversmoothing.

**Exit Gate:** Every experiment group (`E1`–`E6`) is reproducible from prose and hyperparameter tables alone.

---

## 3. Phase 3 — New Scientific Experiments (Manifest-Backed)

**Goal:** Run targeted Python experiments under `src/chainguard_trace/` and log outputs to versioned manifests before citing any new numbers.

- [x] **3.1 Early-Warning Drift Detection:**
  - Evaluate alternative drift indicators (e.g., Wasserstein distance, Kolmogorov–Smirnov test, top-feature PSI) across steps `35–49`.
  - Measure actual warning lead time relative to the Step-43 collapse.
- [x] **3.2 Temporal Calibration Diagnostics:**
  - Compute reliability-diagram bin curves, calibration **intercept and slope**, and **per-period calibration** (`40–42` pre-shift vs. `43–49` post-shift) across Platt, Isotonic, and Temperature Scaling.
  - Test whether the best pooled-ECE calibrator remains best after regime shift.
- [x] **3.3 Abstention Under Distribution Shift:**
  - Disaggregate selective risk and coverage into pre-shift (`40–42`) vs. post-shift (`43–49`) to measure whether abstention protects investigators during collapse.
- [x] **3.4 Leakage-Controlled Feature Comparison:**
  - Compare tabular vs. graph models using local-only features (or document raw-block unavailability explicitly if full point-in-time reconstruction is blocked).

**Exit Gate:** New experiment manifests saved under `experiments/` with `pytest` passing and zero unverified numbers.

---

## 4. Phase 4 — 9-Figure Suite & v2 Manuscript Rewrite (PaperOrchestra Pipeline)

**Goal:** Produce a clear, cohesive *Ledger*-ready manuscript using the **Outline → Literature → Section Writers → Plotting → Refinement** pipeline.

- [x] **4.1 Rewrite Abstract (6-Part Structure):**
  1. Research problem
  2. Limitations of existing evaluation
  3. Proposed ChainGuard-TRACE protocol
  4. Experimental design
  5. Main findings (qualitative + key anchor numbers only)
  6. Limitations & practical implications
- [x] **4.2 Reorganize Experiments into `E1`–`E6`:**
  - **E1:** Dataset quality and leakage
  - **E2:** Tabular versus graph models
  - **E3:** Temporal generalization
  - **E4:** Calibration and abstention
  - **E5:** Drift and robustness
  - **E6:** Explainability and LLM claim verification
- [x] **4.3 Build the 9-Figure Suite (200 DPI):**
  1. Dataset composition and leakage audit
  2. Overall model comparison (Public vs. Restricted)
  3. Per-step temporal performance (`40–49`)
  4. Drift detection and warning lead time (fixed PSI + `0.25` threshold)
  5. Calibration reliability diagrams (with slope/intercept)
  6. Full risk-coverage curve (`0.50`–`1.00`)
  7. Missing-feature robustness
  8. Claim-verification performance (`S1/S2/S3`)
  9. **ChainGuard-TRACE System Architecture Diagram** (Data Validation → Prediction → Calibration → Drift Monitoring → Abstention → Claim Verification)
- [x] **4.4 Sync Web Demo (`web/src/pages/PaperPage.tsx`):** Update interactive charts, figures, and datasets to match v2.

**Exit Gate:** `pdflatex` / `latexmk` builds `paper/main.tex` with zero errors/undefined refs; `paper/main.md` and `web/` match v2.

---

## 5. Phase 5 — *Ledger* Reproducibility Package & Final Audit

**Goal:** Deliver a complete, public, one-command reproducible research repository.

- [x] **5.1 Reproducibility Documentation (`paper/REPRODUCE.md`):**
  - Dataset acquisition & SHA-256 verification
  - Preprocessing, feature definitions, and chronological/disjoint split configs
  - Model, calibration, abstention, and drift scripts
  - Figure & table generation scripts
  - Pinned environment & dependency versions (`requirements.lock.txt`)
- [x] **5.2 Final Verification (`gravitas`):**
  - Run `pytest` (Python backend & protocol tests)
  - Run `cd web && npm run typecheck && npm run build`
  - Audit every figure, table, and manifest hash (`VERDICT: PASS`).
