export type LadderMode = "main" | "ablation" | "transfer";
export type LadderRole = "story" | "compare" | "context" | "positive";

export interface LadderItem {
  id: string;
  suite: string;
  name: string;
  ap: number;
  std: number | null;
  f1: string;
  role: LadderRole;
  label: string;
  notes: string;
}

export const LADDER_DATA: Record<LadderMode, LadderItem[]> = {
  main: [
    {
      id: "xgb-eng",
      suite: "E2",
      name: "XGBoost (Engineered)",
      ap: 0.6744,
      std: null,
      f1: "0.7078",
      role: "story",
      label: "0.6744",
      notes:
        "Tuned XGBoost (150 estimators, max_depth=6, lr=0.08, eval_metric=aucpr) with engineered neighborhood summaries. Best overall AP across Elliptic test steps 40–49 (5 seeds [42..46]).",
    },
    {
      id: "xgb-nat",
      suite: "E2",
      name: "XGBoost (Native 165)",
      ap: 0.6719,
      std: null,
      f1: "0.7165",
      role: "story",
      label: "0.6719",
      notes:
        "Served champion model on Elliptic’s 165 native features (preserve_nan=True). Reaches 0.8870 AP on steps 40–42 before collapsing to 0.0387 on steps 43–49.",
    },
    {
      id: "rf-eng",
      suite: "E2",
      name: "Random Forest (Eng.)",
      ap: 0.6644,
      std: 0.001,
      f1: "0.7177",
      role: "context",
      label: "0.6644",
      notes:
        "Strong tabular runner-up (0.6644 ± 0.0010 AP, highest raw F1 at 0.7177). Also drops sharply after step 43 from 0.8789 to 0.0488.",
    },
    {
      id: "hyb-full",
      suite: "E6",
      name: "Hybrid Gated (H2)",
      ap: 0.5248,
      std: 0.0533,
      f1: "0.5191",
      role: "compare",
      label: "0.5248",
      notes:
        "Temporal-gated hybrid model. Beats static no-temporal outside 1 SD on 0 of 4 rolling-origin windows w1..w4 (H2 Not Supported).",
    },
    {
      id: "sage",
      suite: "E3",
      name: "GraphSAGE (2-layer both)",
      ap: 0.4235,
      std: 0.0365,
      f1: "—",
      role: "compare",
      label: "0.4235",
      notes:
        "Strongest static 2-layer GNN baseline (bidirectional neighborhood sampling, hidden_dim=64, dropout=0.2, 40 epochs), trailing XGBoost by 25.09 AP points (H1 Refuted).",
    },
    {
      id: "gcn",
      suite: "E3",
      name: "GCN (2-layer incoming)",
      ap: 0.2883,
      std: 0.0297,
      f1: "—",
      role: "context",
      label: "0.2883",
      notes:
        "Static 2-layer spectral Graph Convolutional Network on incoming edges. Underperforms tabular trees due to 77.15% unlabeled neighbor nodes and 1-hop truncation.",
    },
    {
      id: "gat",
      suite: "E3",
      name: "GAT (2-layer incoming)",
      ap: 0.2871,
      std: 0.038,
      f1: "—",
      role: "context",
      label: "0.2871",
      notes:
        "Static 2-layer Graph Attention Network on incoming edges. Nearly identical to GCN and substantially below tuned tree ensembles.",
    },
    {
      id: "logreg",
      suite: "E2",
      name: "Logistic Reg. (Native)",
      ap: 0.2086,
      std: null,
      f1: "0.3604",
      role: "context",
      label: "0.2086",
      notes:
        "Linear baseline fit on scaled native 165 features (scaler fit on train steps 1–34 only).",
    },
    {
      id: "fanout",
      suite: "E11",
      name: "Fan-out >= 10 Heuristic",
      ap: 0.0,
      std: null,
      f1: "0.0000",
      role: "context",
      label: "0.0000",
      notes:
        "Standalone degree heuristic evaluated on Elliptic++ test steps 40–49: 0.0000 precision and 0.0000 recall because high-fan-out batching marks licit exchange payouts.",
    },
  ],
  ablation: [
    {
      id: "ab-full",
      suite: "E6",
      name: "hybrid_full",
      ap: 0.5248,
      std: 0.0533,
      f1: "0.5191",
      role: "compare",
      label: "0.5248",
      notes:
        "Full temporal-gated hybrid architecture on the fixed chronological split (5 seeds). Matches static no-temporal within noise.",
    },
    {
      id: "ab-static",
      suite: "E6",
      name: "hybrid_static_no_temporal",
      ap: 0.5246,
      std: 0.0499,
      f1: "0.5280",
      role: "story",
      label: "0.5246",
      notes:
        "Removes temporal gating entirely—matches full hybrid on fixed split (higher F1: 0.5280) and outperforms full gating on rolling windows w3 and w4.",
    },
    {
      id: "ab-nograph",
      suite: "E6",
      name: "hybrid_no_graph",
      ap: 0.477,
      std: 0.0439,
      f1: "0.4809",
      role: "context",
      label: "0.4770",
      notes:
        "Graph message-passing branch removed, dropping AP by 0.0478 below the full hybrid.",
    },
    {
      id: "ab-noskip",
      suite: "E6",
      name: "hybrid_no_skip",
      ap: 0.4746,
      std: 0.0792,
      f1: "0.4519",
      role: "context",
      label: "0.4746",
      notes:
        "Residual skip connection removed, degrading both AP (0.4746) and seed stability (±0.0792).",
    },
    {
      id: "ab-fixed",
      suite: "E6",
      name: "hybrid_fixed_gating",
      ap: 0.4366,
      std: 0.0207,
      f1: "0.4220",
      role: "context",
      label: "0.4366",
      notes:
        "Static fixed gate weight replaces learned gating, producing the lowest ablation AP (0.4366) and F1 (0.4220).",
    },
  ],
  transfer: [
    {
      id: "tr-tx-xgb",
      suite: "E12",
      name: "Elliptic++ TX XGBoost (182 feat)",
      ap: 0.6823,
      std: null,
      f1: "0.7139",
      role: "story",
      label: "0.6823",
      notes:
        "Private research transfer (Decision D-27) using 182 Elliptic++ transaction features on test base rate 0.0569.",
    },
    {
      id: "tr-tx-rf",
      suite: "E12",
      name: "Elliptic++ TX Random Forest",
      ap: 0.6615,
      std: 0.003,
      f1: "0.7112",
      role: "context",
      label: "0.6615",
      notes:
        "Elliptic++ 182-feature Random Forest baseline across 5 seeds (F1 0.7112).",
    },
    {
      id: "tr-actor",
      suite: "E13",
      name: "Elliptic++ Actor XGB (Disjoint)",
      ap: 0.2693,
      std: null,
      f1: "—",
      role: "compare",
      label: "0.2693",
      notes:
        "Address-disjoint actor split (base rate 0.0595; excludes 8,222 val and 18,567 test overlapping rows). Dropped from 0.3358 pre-fix leaky imputation.",
    },
    {
      id: "tr-heist",
      suite: "Retired",
      name: "BitcoinHeist Engine W (PR-AUC)",
      ap: 0.0318,
      std: null,
      f1: "—",
      role: "context",
      label: "0.0318",
      notes:
        "Decayed to PR-AUC 0.0318 against a 0.0256 ransomware base rate (>96% false alarms) across 2,916,697 rows and was retired.",
    },
  ],
};

export type CalibrationMethod = "raw" | "temp" | "platt" | "iso" | "fusion";

export interface CalibrationDatum {
  label: string;
  short: string;
  ece: number;
  brier: number | null;
  postEce: string;
  note: string;
}

export const CALIBRATION_DATA: Record<CalibrationMethod, CalibrationDatum> = {
  raw: {
    label: "Uncalibrated XGBoost (E7)",
    short: "Raw",
    ece: 0.0479,
    brier: 0.0414,
    postEce: "0.0567",
    note: "Pre-shift ECE 0.0349 deteriorates to 0.0567 post-shift",
  },
  temp: {
    label: "Temperature Scaling (E7)",
    short: "Temp",
    ece: 0.0464,
    brier: 0.0414,
    postEce: "—",
    note: "Single-parameter logit scaling barely shifts raw calibration",
  },
  platt: {
    label: "Platt Scaling (E7)",
    short: "Platt",
    ece: 0.0242,
    brier: 0.0265,
    postEce: "0.0294",
    note: "Validation-fitted parametric scaling halves pooled ECE",
  },
  iso: {
    label: "Isotonic Regression (E7)",
    short: "Iso",
    ece: 0.0183,
    brier: 0.0257,
    postEce: "0.0223",
    note: "Non-parametric fit achieves lowest standalone XGBoost ECE",
  },
  fusion: {
    label: "StateAwareFusion (E9)",
    short: "Fusion",
    ece: 0.0174,
    brier: null,
    postEce: "—",
    note: "Out-of-fold stacking reaches F1 0.7193 and ECE 0.0174",
  },
};

export type CoverageLevel = "0.50" | "0.70" | "0.90" | "0.9874" | "1.00";

export interface CoverageDatum {
  cov: number;
  risk: number;
  ci: string;
  verdict: string;
}

export const COVERAGE_DATA: Record<CoverageLevel, CoverageDatum> = {
  "0.50": {
    cov: 0.5,
    risk: 0.0073,
    ci: "[0.0024, 0.0154] vs. Always Predict 0.0281 [0.0182, 0.0422]",
    verdict: "H4 Supported — 74% risk reduction",
  },
  "0.70": {
    cov: 0.7,
    risk: 0.018,
    ci: "Compared against 0.0281 always-predict baseline (500-block bootstrap)",
    verdict: "Lower selective risk",
  },
  "0.90": {
    cov: 0.9,
    risk: 0.0216,
    ci: "Compared against 0.0281 always-predict baseline (500-block bootstrap)",
    verdict: "Moderate risk reduction",
  },
  "0.9874": {
    cov: 0.9874,
    risk: 0.0251,
    ci: "95% CI [0.0154, 0.0391] overlaps Always Predict [0.0182, 0.0422]",
    verdict: "H4 Inconclusive at operating point",
  },
  "1.00": {
    cov: 1.0,
    risk: 0.0281,
    ci: "95% CI [0.0182, 0.0422] · zero abstention",
    verdict: "Always Predict baseline",
  },
};

export type MissingLevel = "0" | "10" | "30" | "50" | "nbr";

export interface MissingDatum {
  ap: string;
  abstain: boolean;
  msg: string;
}

export const MISSING_DATA: Record<MissingLevel, MissingDatum> = {
  "0": {
    ap: "0.6710",
    abstain: false,
    msg: "Policy Gate g(x) = 1: 0% missing attributes; trained in 3.107 s with 0.00047 ms/tx batch latency.",
  },
  "10": {
    ap: "0.6042",
    abstain: false,
    msg: "Policy Gate g(x) = 1: 10% missing features within 20% threshold; AP drops by 0.0668.",
  },
  "30": {
    ap: "0.3961",
    abstain: true,
    msg: "Policy Gate g(x) = 0 (ABSTAIN): 30% missingness exceeds 20% policy cap; prediction withheld for human triage.",
  },
  "50": {
    ap: "0.2237",
    abstain: true,
    msg: "Policy Gate g(x) = 0 (ABSTAIN): 50% missingness collapses AP to 0.2237; prediction withheld.",
  },
  nbr: {
    ap: "0.6356",
    abstain: false,
    msg: "Policy Gate g(x) = 1: Zeroing neighborhood aggregates alone reduces AP modestly from 0.6710 to 0.6356.",
  },
};

export type LlmModelId = "pooled" | "gemma" | "qwen";

export interface LlmDatum {
  title: string;
  s1: number;
  s2: number;
  s3: number;
  surv: string;
  survNote: string;
}

export const LLM_DATA: Record<LlmModelId, LlmDatum> = {
  pooled: {
    title: "Pooled Audit (n = 30 Transactions)",
    s1: 1.0,
    s2: 0.9056,
    s3: 0.0,
    surv: "0.0945 avg",
    survNote: "gemma3:4b 0.1889 · qwen3.5:4b 0.0000 · Unsupported Rate: 0.0000",
  },
  gemma: {
    title: "gemma3:4b (n = 30, temp = 0.0)",
    s1: 1.0,
    s2: 0.8111,
    s3: 0.0,
    surv: "0.1889",
    survNote: "18.89% of sentences survive verify_report gating with 0.0000 unsupported claims",
  },
  qwen: {
    title: "qwen3.5:4b (n = 30, temp = 0.0)",
    s1: 1.0,
    s2: 1.0,
    s3: 0.0,
    surv: "0.0000",
    survNote:
      "1.0000 citation accuracy in S2 still gave 1.0000 unsupported prose; S3 prunes all unverified sentences",
  },
};

export type HypothesisCategory = "all" | "negative" | "partial" | "supported";

export interface HypothesisRow {
  id: string;
  claim: string;
  outcome: string;
  verdict: string;
  cat: Exclude<HypothesisCategory, "all">;
}

export const HYPOTHESES: HypothesisRow[] = [
  {
    id: "H1",
    claim: "Static GNNs outperform tabular baselines",
    outcome: "GraphSAGE AP 0.4235 ± 0.0365 < XGBoost 0.6744 (GCN 0.2883, GAT 0.2871)",
    verdict: "Refuted",
    cat: "negative",
  },
  {
    id: "H2",
    claim: "Temporal hybrid beats static on rolling splits",
    outcome: "Hybrid Gated (0.5248) beats static no-temporal (0.5246) on 0/4 windows",
    verdict: "Not Supported",
    cat: "negative",
  },
  {
    id: "H3",
    claim: "Feature-mean drift alerts before step-43 collapse",
    outcome: "first_alert_step = None (0-step lead); Score PSI fires at step 43",
    verdict: "Negative",
    cat: "negative",
  },
  {
    id: "H4",
    claim: "Abstention lowers selective risk below always-predict",
    outcome: "0.50 cov: 0.0073 vs. 0.0281 (0.9874 operating point overlaps CI)",
    verdict: "Partial",
    cat: "partial",
  },
  {
    id: "H5",
    claim: "Local perturbations beat random & global deletion",
    outcome: "XGBoost +0.8030 / +0.0988; RF +0.5130 vs. random, −0.0184 vs. global",
    verdict: "Partial",
    cat: "partial",
  },
  {
    id: "H6",
    claim: "Verifier cuts unsupported LLM claims to 0",
    outcome: "S1 1.0000, S2 0.9056 → S3 0.0000 across gemma3:4b & qwen3.5:4b (n = 30)",
    verdict: "Supported",
    cat: "supported",
  },
];

export const BIBTEX = `@misc{chainguard_trace_2026,
  title={Reliable by Design? A Leakage-Aware Temporal Evaluation, Calibration and Abstention Protocol for Bitcoin Transaction Risk Models},
  author={Yadav, Rohit},
  year={2026},
  doi={10.5281/zenodo.25561728},
  url={https://doi.org/10.5281/zenodo.25561728},
  howpublished={\\url{https://github.com/mr-radix/ChainGuard-TRACE}},
  note={Research-only non-commercial benchmark; v0.2.0-trace}
}`;

export interface VerifierSentence {
  id: string;
  text: string;
  verified: boolean;
  reason: string;
}

export interface VerifierCase {
  id: "gemma" | "qwen";
  label: string;
  survivalRate: string;
  sentences: VerifierSentence[];
}

export const VERIFIER_CASES: Record<"gemma" | "qwen", VerifierCase> = {
  gemma: {
    id: "gemma",
    label: "gemma3:4b (18.89% avg survival)",
    survivalRate: "1 / 3 sentences survive (0.0000 unsupported)",
    sentences: [
      {
        id: "g1",
        text: "Transaction calibrated risk is 0.8140 (Platt-scaled XGBoost, val ECE 0.0242), exceeding the 0.65 abstention upper bound.",
        verified: true,
        reason: "Verified: all numeric fields match artifact payload & policy thresholds.",
      },
      {
        id: "g2",
        text: "Elevated local feature #47 indicates rapid mixing through an illicit darknet peel chain.",
        verified: false,
        reason: "Pruned: unverified semantic paraphrase of raw anonymous feature index #47.",
      },
      {
        id: "g3",
        text: "Neighbors show coordinated layering activity across three downstream exchange hops.",
        verified: false,
        reason: "Pruned: 1-hop Elliptic truncation cannot verify 3-hop or exchange identity.",
      },
    ],
  },
  qwen: {
    id: "qwen",
    label: "qwen3.5:4b (0.00% avg survival)",
    survivalRate: "0 / 3 sentences survive (0.0000 unsupported)",
    sentences: [
      {
        id: "q1",
        text: "Feature #12 and feature #53 confirm this wallet belongs to a known ransomware operator [ref:tx_4182].",
        verified: false,
        reason: "Pruned: citation tag valid, but identity/ownership claim is unsupported by payload.",
      },
      {
        id: "q2",
        text: "High transaction fee velocity suggests urgent laundering prior to Step 43.",
        verified: false,
        reason: "Pruned: Elliptic features are anonymized; 'fee velocity' cannot be grounded.",
      },
      {
        id: "q3",
        text: "Confidence is 99% that this address is illicit based on neighborhood degree.",
        verified: false,
        reason: "Pruned: degree heuristics scored 0.0000 precision on E11 and '99%' is ungrounded.",
      },
    ],
  },
};

export interface WalkthroughStage {
  step: number;
  shortTitle: string;
  title: string;
  plainSummary: string;
  formula: string;
  takeawayLabel: string;
  takeawayValue: string;
  anchor: string;
}

export const WALKTHROUGH_STAGES: WalkthroughStage[] = [
  {
    step: 1,
    shortTitle: "01 · Stop Leakage",
    title: "Enforce Strict Chronological & Address-Disjoint Splits",
    plainSummary:
      "Random splits leak future graph edges into training. ChainGuard-TRACE locks training to steps 1–34, validation to 35–39, and testing to 40–49—excluding 77.15% unknown Elliptic nodes and dropping 26,789 overlapping Elliptic++ actor rows.",
    formula: "T_train = {1..34} < T_val = {35..39} < T_test = {40..49}  |  Addr(train) ∩ Addr(test) = ∅",
    takeawayLabel: "Clean-HEAD Test Horizon",
    takeawayValue: "11,184 labeled txs (base rate 0.0569)",
    anchor: "#sec-audit",
  },
  {
    step: 2,
    shortTitle: "02 · Trees vs. GNNs",
    title: "Tuned Tabular Trees Beat Static & Hybrid GNNs",
    plainSummary:
      "Because Elliptic's 165 native features already fold in neighborhood summaries and 77.15% of neighbors lack labels, 1-hop message passing adds noise. Tuned XGBoost (0.6744 AP) beats GraphSAGE (0.4235) and Hybrid Gating (0.5248).",
    formula: "AP(XGBoost) = 0.6744  >  AP(Hybrid) = 0.5248  >  AP(GraphSAGE) = 0.4235",
    takeawayLabel: "H1 & H2 Verdict",
    takeawayValue: "Refuted / Not Supported (0/4 rolling wins)",
    anchor: "#sec-ladder",
  },
  {
    step: 3,
    shortTitle: "03 · Step-43 Cliff",
    title: "Every Model Collapses After Step 43—With Zero Warning",
    plainSummary:
      "Native XGBoost holds 0.8870 AP on steps 40–42, then plunges to 0.0387 on steps 43–49. Feature-Mean Drift never fires (None), and Score PSI crosses 0.25 only at step 43—giving 0-step advance warning.",
    formula: "PSI = Σ (p_t − p_ref) · ln(p_t / p_ref) ≥ 0.25 at t = 43  (Lead Time = 0)",
    takeawayLabel: "H3 Drift Lead Time",
    takeawayValue: "0 steps (0.8870 → 0.0387 AP)",
    anchor: "#sec-shift",
  },
  {
    step: 4,
    shortTitle: "04 · Calibrate & Abstain",
    title: "Bound Operational Risk With Platt/Isotonic & Gate g(x)",
    plainSummary:
      "Validation-fitted Platt scaling halves ECE (0.0479 → 0.0242; Isotonic 0.0183). Gate g(x) withholds predictions inside [0.25, 0.65], above 20% missingness, or during drift—cutting selective risk nearly 4× at 0.50 coverage.",
    formula: "g(x) = 1  iff  p(x) ∉ [0.25, 0.65] ∧ missing(x) ≤ 20% ∧ PSI < 0.25",
    takeawayLabel: "Risk at 0.50 Coverage",
    takeawayValue: "0.0073 vs. 0.0281 always-predict",
    anchor: "#sec-reliability",
  },
  {
    step: 5,
    shortTitle: "05 · Verify Prose",
    title: "Prune Unsupported LLM Claims to Zero With verify_report",
    plainSummary:
      "Unconstrained local LLMs (S1) and retrieval-only prompts (S2) hallucinate ungrounded prose from raw feature indices (0.9056–1.0000 unsupported). Deterministic verify_report gating (S3) cuts unsupported claims to 0.0000.",
    formula: "UnsuppRate(S3) = |{s ∈ R : ¬verify_report(s, payload)}| / |R| = 0.0000",
    takeawayLabel: "H6 Verified Claim Rate",
    takeawayValue: "0.0000 unsupported (n = 30 txs)",
    anchor: "#sec-reporting",
  },
  {
    step: 6,
    shortTitle: "06 · Feature Fidelity",
    title: "Test Explanation Faithfulness via Deletion Fidelity (E10, H5)",
    plainSummary:
      "Deleting the top-k features identified by LocalPerturbationExplainer drops XGBoost confidence +0.8030 more than random-10 deletion (+0.0988 over global ranking), but Random Forest trails global importance (−0.0184).",
    formula: "ΔFidelity(XGB) = +0.8030 vs. Random-10  |  +0.0988 vs. Global  (H5 Partial)",
    takeawayLabel: "E10 Flagged Cases (n = 100)",
    takeawayValue: "XGB +0.0988 · RF −0.0184 vs. Global",
    anchor: "#sec-reliability",
  },
  {
    step: 7,
    shortTitle: "07 · Missingness Cap",
    title: "Degrade Gracefully Under Missing Attributes & Zeroed Neighbors (E15)",
    plainSummary:
      "As missing features rise from 0% to 50%, XGBoost AP falls from 0.6710 to 0.2237 (0.6356 with zeroed neighbors). Gate g(x) automatically abstains above 20% missingness while maintaining 0.00047 ms/tx batch latency.",
    formula: "AP(0%)=0.6710 → AP(10%)=0.6042 → [20% Cap] → AP(30%)=0.3961 → AP(50%)=0.2237",
    takeawayLabel: "Batch Inference Latency",
    takeawayValue: "0.00047 ms/tx · Abstain >20%",
    anchor: "#sec-reliability",
  },
  {
    step: 8,
    shortTitle: "08 · Dataset Transfer",
    title: "Transfer Across Elliptic++ & Retire BitcoinHeist Engine W",
    plainSummary:
      "Elliptic++ 182-feature transactions reach 0.6823 AP (E12), while address-disjoint actors drop to 0.2693 AP (E13). BitcoinHeist Engine W decays to 0.0318 PR-AUC against a 0.0256 base rate (>96% false alarms) and is retired.",
    formula: "E12 TX: 0.6823 AP  |  E13 Actor: 0.2693 AP  |  Heist W: 0.0318 vs. 0.0256 base",
    takeawayLabel: "Cross-Dataset Scope",
    takeawayValue: "BitcoinHeist Engine W Retired",
    anchor: "#sec-ladder",
  },
  {
    step: 9,
    shortTitle: "09 · Guardrails & D-25",
    title: "Enforce HTTP 422 Schemas, SHA-256 Allowlists & Non-Claims",
    plainSummary:
      "Serving routes reject caller-supplied score keys and non-Bitcoin chains with HTTP 422, verify model weights via SHA-256 allowlist, and disable live 2026 ML scoring under Decision D-25. Outputs are investigative leads, never legal guilt.",
    formula: "HTTP 422 (Schema) + SHA-256(weights) ∈ Allowlist + Decision D-25 (Leads Only)",
    takeawayLabel: "Operational Safety",
    takeawayValue: "Bitcoin-only · Human Review Required",
    anchor: "#sec-reporting",
  },
  {
    step: 10,
    shortTitle: "10 · H1–H6 Ledger",
    title: "Full Protocol Verdict: Honest Negative Results & Bounded Risk",
    plainSummary:
      "Across 6 pre-registered hypotheses on clean-HEAD manifests: H1–H3 are refuted/negative (GNNs, hybrid gating, feature drift), H4–H5 are partial (abstention, deletion fidelity), and H6 is supported (0.0000 unsupported LLM claims).",
    formula: "H1–H3: Negative (3)  |  H4–H5: Partial (2)  |  H6: Supported (1)  [dirty=false]",
    takeawayLabel: "Reproducible Verdicts",
    takeawayValue: "6 Pre-Registered Hypotheses Audited",
    anchor: "#sec-reporting",
  },
];

export interface PublicationFigure {
  id: string;
  label: string;
  title: string;
  src: string;
  suite: string;
  keyMetric: string;
  analysis: string;
}

export const PUBLICATION_FIGURES: PublicationFigure[] = [
  {
    id: "fig0",
    label: "Figure 0",
    title: "Dataset Class Composition & Before/After Leakage Fix",
    src: "/paper-figures/fig0_data_audit.png",
    suite: "Audit · D-26 / E13",
    keyMetric: "26,789 overlapping rows excluded · 77.15% unknown excluded",
    analysis:
      "Figure 0 audits class balance and leakage across Elliptic (203,769 txs, 77.15% unknown), Elliptic++ Actors (1,268,260 rows), and BitcoinHeist (2,916,697 rows, 2.56% ransomware base rate). Enforcing address-disjoint temporal splits and clean NaN preservation removes 8,222 validation and 18,567 test overlapping actor rows—exposing that E13 Actor XGBoost dropped from 0.3358 (pre-fix) to 0.2693 AP once cross-split address leakage was eliminated.",
  },
  {
    id: "fig1",
    label: "Figure 1",
    title: "Model Ladder: Tabular Trees vs. Static & Hybrid GNNs",
    src: "/paper-figures/fig1_model_ladder.png",
    suite: "E2 · E3 · E6 · E11",
    keyMetric: "XGBoost 0.6744 AP vs. GraphSAGE 0.4235 · Fan-out 0.0000",
    analysis:
      "Figure 1 compares all model families on strict chronological Elliptic test steps 40–49 (5 seeds [42..46], base rate 0.0569). Tuned tabular XGBoost (0.6744 engineered, 0.6719 native) and Random Forest (0.6644) outperform bidirectional GraphSAGE (0.4235 ± 0.0365), GCN (0.2883), GAT (0.2871), and Hybrid Gated (0.5248 ± 0.0533), refuting H1 and H2. Standalone degree heuristics (fan-out ≥ 10) score 0.0000 precision/recall because high-fan-out batching marks licit exchange payouts.",
  },
  {
    id: "fig2",
    label: "Figure 2",
    title: "Step-43 Regime Shift & Per-Step AP Collapse",
    src: "/paper-figures/fig2_step43_shift.png",
    suite: "E5 · Temporal Shift",
    keyMetric: "XGBoost 0.8870 (40–42) → 0.0387 (43–49)",
    analysis:
      "Figure 2 disaggregates test Average Precision across individual time steps 40–49. Both XGBoost (0.8870) and Random Forest (0.8789) separate illicit transactions cleanly during steps 40–42, then collapse abruptly at Step 43 to 0.0387 and 0.0488 respectively—falling below the 0.0569 test base rate. This demonstrates why pooled test metrics mask catastrophic regime cliffs.",
  },
  {
    id: "fig3",
    label: "Figure 3",
    title: "Drift Lead-Time Audit: Feature-Mean Drift vs. Score PSI",
    src: "/paper-figures/fig3_drift_psi.png",
    suite: "H3 · Drift Audit",
    keyMetric: "Feature Drift: None (0-step lead) · Score PSI ≥ 0.25 at Step 43",
    analysis:
      "Figure 3 tests whether unsupervised covariate drift detectors provide advance warning before the Step-43 collapse (H3). Feature-Mean Drift remains silent across all test steps (first_alert_step = None), while Score PSI crosses its 0.25 alert threshold only at Step 43—simultaneously with the precision collapse. Zero-step lead time confirms that post-shift label or market-closure events cannot be anticipated by covariate-mean monitoring alone.",
  },
  {
    id: "fig4",
    label: "Figure 4",
    title: "Post-Hoc Calibration & Selective Abstention Risk-Coverage",
    src: "/paper-figures/fig4_calibration_abstention.png",
    suite: "E7 · E8 · E9 · H4",
    keyMetric: "Platt ECE 0.0242 · Isotonic 0.0183 · Risk 0.0073 at 0.50 cov",
    analysis:
      "Figure 4 evaluates validation-fitted calibration (steps 35–39) and selective abstention. Platt scaling (0.0242 ECE), Isotonic regression (0.0183), and out-of-fold StateAwareFusion (0.0174 ECE, 0.7193 F1) more than halve uncalibrated XGBoost ECE (0.0479). Abstaining inside the [0.25, 0.65] probability band cuts selective risk nearly fourfold from 0.0281 (always predict) to 0.0073 at 0.50 coverage, though 95% bootstrap CIs overlap at the 0.9874 operating point (H4 Partial).",
  },
  {
    id: "fig5",
    label: "Figure 5",
    title: "Missing-Attribute Stress Sweep & Policy Gate Cutoff",
    src: "/paper-figures/fig5_missingness_e15.png",
    suite: "E5 · Robustness",
    keyMetric: "AP 0.6710 (0%) → 0.2237 (50%) · 0.00047 ms/tx",
    analysis:
      "Figure 5 measures model degradation under controlled feature masking (0%, 10%, 30%, 50%) and zeroed neighborhood aggregates (0.6356 AP) at 0.00047 ms/tx batch latency. Because AP drops sharply past 20% missingness (to 0.3961 at 30% and 0.2237 at 50%), ChainGuard-TRACE enforces a hard 20% missingness cap in Gate g(x) to withhold degraded predictions for human triage.",
  },
  {
    id: "fig6",
    label: "Reliability",
    title: "Calibration Reliability Diagrams: Pre-Shift vs. Post-Shift",
    src: "/paper-figures/fig5_reliability_diagrams.png",
    suite: "E4 · phase8_v2",
    keyMetric: "Platt pre-shift slope 0.72 → post-shift 0.24",
    analysis:
      "Pre-shift (steps 40–42), Platt scaling achieves near-zero intercept (+0.0646, slope 0.7248, ECE 0.0171), whereas Isotonic already compresses logits (intercept −1.1226, slope 0.4526). Post-shift (43–49), all calibrators suffer severe negative intercept shifts and slope compression (0.22–0.26), demonstrating that low pooled ECE masks tail overconfidence under regime shift.",
  },
  {
    id: "fig7",
    label: "Risk-Cov",
    title: "Full Selective Risk–Coverage Curve (0.50–1.00)",
    src: "/paper-figures/fig6_risk_coverage.png",
    suite: "E4 · 500-Block CI",
    keyMetric: "0.0073 (0.50) → 0.0251 (0.9874) vs. 0.0281 Always",
    analysis:
      "Selective risk rises monotonically from 0.0073 [0.0024, 0.0154] at 0.50 coverage to 0.0216 at 0.90 and 0.0251 [0.0154, 0.0391] at the 0.9874 operating point, compared with 0.0281 [0.0182, 0.0422] when always predicting. Combining confidence gating with Score PSI drift alerts abstains on 100% of post-shift steps.",
  },
  {
    id: "fig8",
    label: "Architecture",
    title: "ChainGuard-TRACE End-to-End System Architecture",
    src: "/paper-figures/fig9_architecture.png",
    suite: "System · v2",
    keyMetric: "Validation → Calibration → Drift → Gate g(x) → verify_report",
    analysis:
      "Illustrates how data validation and leakage guards feed risk scoring, validation-only calibration, multi-indicator drift monitoring (L2, KS, Wasserstein, Score PSI), the abstention gate g(x), and deterministic verify_report claim grounding, bounded by HTTP 422 allowlists and SHA-256 artifact checks.",
  },
];


