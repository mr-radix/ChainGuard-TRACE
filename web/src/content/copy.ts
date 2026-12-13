import type { EvidenceObject } from "../types/evidence";

export const SITE_COPY = {
  githubUrl: "https://github.com/mr-radix/ChainGuard-TRACE",
  brandWordmark: "CHAINGUARD / TRACE",
  demoBanner:
    "DEMO, NOT LAUNCHED: Free research demo for testing only. Outputs are risk assessments and leads for human review, never findings of fact.",
  hero: {
    eyebrow: "Free research demo",
    title: "Follow the flow. Know when to doubt it.",
    subtitle:
      "Most tools hand you a score. This project studies when a score can be trusted, and says so when it cannot.",
    primaryCta: "Playground",
    secondaryCta: "Evidence",
    notice:
      "Bitcoin-only research demo. Outputs are leads for human review, not identity, ownership, or guilt statements.",
  },
  northline: {
    scene1: {
      id: "scene-overview",
      kicker: "Free research demo",
      titleLines: ["Follow the flow.", "Know when to doubt it."],
      intro:
        "Most tools hand you a score. This project studies when a score can be trusted, and says so when it cannot.",
      canvasDescription:
        "Interactive graphite-and-silver winter horizon with subtle silver particles representing Bitcoin transaction flows over time.",
    },
    scene2: {
      id: "scene-principles",
      kicker: "Introducing",
      title: "ChainGuard-TRACE",
      subtitle: "Calibrated, explainable, evidence-linked risk leads",
      text: "A research project on Bitcoin transaction risk models: honest temporal evaluation, calibrated probabilities, abstention, and a traceable evidence record for every result.",
      ctaLabel: "Playground",
      blockTitle: "Three ideas behind every result",
      ideas: [
        {
          name: "Calibration",
          desc: "Probabilities are calibrated against validation windows and checked for drift rather than presented as raw, overconfident scores.",
        },
        {
          name: "Abstention",
          desc: "When evidence is incomplete, out-of-distribution, or conflicting, the model abstains with insufficient_evidence instead of guessing.",
        },
        {
          name: "Evidence trail",
          desc: "Every result packages model version, evaluated vs. not_evaluated components, data-quality flags, and standing non-claims.",
        },
      ],
    },
    scene3: {
      id: "scene-shift",
      kicker: "Temporal evaluation",
      title: "When the data changes",
      text: "Models trained on the past can fail when the world shifts. In our benchmark tests performance collapsed after time step 43. We show it instead of hiding it.",
      ctaLabel: "Inspect Evaluation Card",
      magnifierTitle: "Evidence record",
      magnifierSub: "traceable to source",
      blockTitle: "Every output carries its evidence",
      blockText:
        "Each output records the exact model version, which components were evaluated versus not_evaluated, and known dataset caveats such as pre-SegWit time spans and live-model deferral.",
    },
    scene4: {
      id: "scene-tools",
      kicker: "Four tools, honest limits",
      title: "Four tools, honest limits",
      tools: [
        {
          name: "Benchmark Explorer",
          tab: "benchmark" as const,
          desc: "Inspect audited Elliptic benchmark predictions and abstention reasons; no raw feature vectors or live data.",
        },
        {
          name: "Model Lab",
          tab: "model-lab" as const,
          desc: "Compare tabular baselines, lower-performing GraphSAGE and hybrid models, calibration curves, and the step-43 shift collapse.",
        },
        {
          name: "Pattern Lab",
          tab: "heuristics" as const,
          desc: "Run descriptive structural detectors with explicit pattern status; heuristics are not proof of identity or guilt.",
        },
        {
          name: "Live Check",
          tab: "live" as const,
          desc: "Query Bitcoin addresses or transactions for on-chain facts and pattern status; live model scoring is not enabled.",
        },
      ],
      closingTitle: "Try it, question it",
    },
  },
  whatItIs: {
    title: "What ChainGuard-TRACE Is (and Is Not)",
    is: [
      "A free, non-commercial research platform demonstrating calibrated tabular risk scoring, abstention under uncertainty, and step-level drift monitoring on Bitcoin transaction graphs.",
      "An evidence-linked workspace where every output carries provenance pointers, data-quality flags, and standing non-claims.",
      "A transparent benchmark reporting negative results (GNNs vs tabular, drift lead-time, and heuristic precision) with equal prominence.",
    ],
    isNot: [
      "Not an attribution, identity, ownership, control, or guilt determination tool.",
      "Not a live 2026 chain risk oracle: the experimental live model is disabled (no validated model for current chain data).",
      "Not multi-chain: Bitcoin only; other chains are rejected as not supported.",
    ],
  },
  toolsSummary: [
    {
      name: "Benchmark Explorer",
      desc: "Inspect audited Elliptic benchmark predictions, abstention reasons, drift status, and feature-index attributions (no raw feature vectors or bulk export).",
    },
    {
      name: "Model Lab",
      desc: "Compare tabular baselines, lower-performing GraphSAGE/hybrid comparisons, calibration curves, risk-coverage trade-offs, and step-43 shift collapse.",
    },
    {
      name: "Try Your Own Data (Rows)",
      desc: "Score CSV or pasted rows in the benchmark feature schema with strict OOD abstention and downloadable JSON/CSV output.",
    },
    {
      name: "Heuristics Lab",
      desc: "Run structural detectors (common-input grouping, taint policies, peel chain, fan-in/out, drift) with explicit pattern status and benchmark Evaluation Cards.",
    },
    {
      name: "Live On-Chain Check",
      desc: "Query Bitcoin addresses or transactions via a configured Esplora provider (hidden if unconfigured); live model scoring stays disabled until validation gates pass.",
    },
    {
      name: "Graph Upload (Deferred)",
      desc: "Deferred until an audited inductive GNN artifact exists (Decision D-29).",
    },
  ],
  howItWorks: [
    "1. Validate input & chain (Bitcoin only; reject caller-supplied score keys).",
    "2. Check data quality, neighborhood completeness, and step-level feature/score drift.",
    "3. Run SHA-256 verified tabular model + validation-fitted Platt calibrator.",
    "4. Apply AbstentionPolicy (flag_for_review, low_risk_no_flag, insufficient_evidence, unreliable_period).",
    "5. Package EvidenceObject v1 with source pointers, explicit not_evaluated states, and standing non-claims.",
  ],
  reliabilityByDesign: [
    {
      title: "Calibration (E7)",
      text: "Validation-fitted Platt scaling reduces Elliptic test ECE from 0.0479 (raw) to 0.0242, though calibration still degrades post-shift (0.0294).",
    },
    {
      title: "Abstention (H4)",
      text: "Insufficient evidence is a first-class outcome triggered by low confidence, missingness, component disagreement, or out-of-distribution inputs.",
    },
    {
      title: "Drift & Shift Collapse (H3 / E5)",
      text: "XGBoost AP drops from 0.8870 (steps 40..42) to 0.0387 (steps 43..49). Unsupervised feature-mean drift did not fire before step 43 (H3 negative).",
    },
    {
      title: "Validated Horizon (D-25)",
      text: "No live model is enabled for current 2026 chain data. Benchmark models never score live on-chain queries.",
    },
  ],
  limitations: [
    "No identity, ownership, control, or guilt statements: common-input grouping is a heuristic and can fail on CoinJoin, PayJoin, and custodial wallets.",
    "Bitcoin only: other chains return not supported.",
    "Chronological split with feature-level leakage caveats (Decision D-26): Elliptic spans 2016-01 to 2017-10 (mostly pre-SegWit), its local features include address-level aggregates computed at block 575,059, and train/test share addresses.",
    "Elliptic++ is excluded from public serving (Decision D-27).",
    "Models go stale: historical benchmark performance does not predict future or live performance.",
  ],
  faq: [
    {
      q: "Can I get a risk score for any live Bitcoin wallet or transaction?",
      a: "No. Experimental live model scoring is disabled (no validated model for current chain data). Benchmark models trained on Elliptic never score live data. When a provider is configured, Live On-Chain Check shows on-chain facts, descriptive heuristic pattern statuses, and exact-match public source lookups only.",
    },
    {
      q: "Can ChainGuard-TRACE tell me who owns or controls a wallet?",
      a: "No. The system never attributes an address to a person or organization. Common-input grouping only means addresses were spent together in a transaction, which can be wrong for CoinJoin, PayJoin, or custodial wallets.",
    },
    {
      q: "Is an output proof of crime or a finding of fact?",
      a: "Never. All outputs are probabilistic risk assessments, pattern reports, and investigative leads for human review.",
    },
    {
      q: "Can I upload a transaction graph?",
      a: "Graph Upload for GNN scoring is currently deferred until an audited inductive GNN artifact exists (Decision D-29). You can test small graphs with descriptive structural detectors in Heuristics Lab or score tabular rows in Try Your Own Data (Rows).",
    },
  ],
  attribution: {
    source: "Elliptic Data Set (Weber et al., 2019)",
    licence: "CC BY-NC-ND 4.0 (Non-Commercial, No-Derivatives)",
    url: "https://www.kaggle.com/datasets/ellipticco/elliptic-data-set",
    statement:
      "Used strictly for free, non-commercial research and testing. Dataset annotations are provider labels, not ground truth.",
  },
  legal: {
    licenceSummary:
      "Codebase licensed under Non-Commercial Personal & Educational Use License. Free research demo only; no commercial use or paid tiers.",
    privacySummary:
      "DRAFT (aligned with DPDP Act 2023 / Rules 2025; core obligations effective 13 May 2027, subject to Gazette verification): 18+ only. Inputs are processed ephemerally by default and never logged, stored without explicit opt-in, or used to train/tune/calibrate models. Live results have no public share links.",
    takedownContact:
      "Takedown & misuse contact: research-takedown@chainguard-trace.example (placeholder: confirm monitored address in the Release Checklist).",
  },
};

export const SYNTHETIC_EVIDENCE_EXAMPLE: EvidenceObject = {
  case_id: "synthetic-demo-001",
  subject_type: "transaction",
  subject_id: "synthetic-tx-example-001",
  versions: {
    schema_version: "1.0.0",
    code_version: "0.1.0-trace",
    split_id: "fixed_chronological",
  },
  decision: {
    status: "insufficient_evidence",
    calibrated_risk: 0.412,
  },
  components: [
    {
      component_type: "tabular",
      model_id: "elliptic_xgb_platt_champion",
      version: "seed-42",
      evaluation_state: "evaluated",
      calibrated_score: 0.412,
      calibration_status: "fitted",
      data_source: "synthetic_demo_fixture",
    },
    {
      component_type: "gnn",
      model_id: null,
      version: null,
      evaluation_state: "not_evaluated",
      calibrated_score: null,
      calibration_status: "unavailable",
      data_source: null,
    },
  ],
  evidence_records: [
    {
      evidence_id: "ev-1",
      evidence_type: "feature",
      description: "Local_feature_53 attribution (synthetic fixture)",
      value: 0.142,
      direction: "increases_risk",
      magnitude: 0.142,
      explainer: "local_perturbation",
      source_pointers: ["synthetic:demo-001:Local_feature_53"],
    },
    {
      evidence_id: "ev-2",
      evidence_type: "feature",
      description: "Local_feature_12 attribution (synthetic fixture)",
      value: -0.095,
      direction: "decreases_risk",
      magnitude: 0.095,
      explainer: "local_perturbation",
      source_pointers: ["synthetic:demo-001:Local_feature_12"],
    },
  ],
  heuristic_hits: [
    {
      detector_name: "fanout_ge_10",
      parameters: { min_fan_degree: 10 },
      matched_structure: "none (synthetic example)",
      confidence_qualifier: "validated_low_precision",
      validation_status: "validated_low_precision",
    },
  ],
  data_quality: {
    missing_fraction: 0.0,
    period_reliability: "nominal",
    note: "Synthetic example fixture (not a real Elliptic row per Decision D-28).",
  },
  limitations: [
    "synthetic_example_only",
    "dataset_label_uncertainty",
    "no_live_chain_ingestion",
  ],
  non_claims: [
    "Outputs are risk assessments and investigative leads, not findings of fact.",
    "Dataset labels are annotations from a data provider, not ground truth.",
    "Clusters and heuristics are probabilistic; they can be wrong, especially with CoinJoin or custodial patterns.",
    "Performance on historical benchmarks does not predict performance on future or different data.",
    "Only Bitcoin on the listed datasets is validated.",
  ],
  review: {
    state: "pending",
    reviewer_role: null,
    timestamp: null,
  },
};
