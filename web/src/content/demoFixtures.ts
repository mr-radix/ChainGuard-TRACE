import type { EvidenceObject } from "../types/evidence";

export interface DemoBenchmarkPreset {
  tx_id: string;
  time_step: number;
  label: string;
  evidence: EvidenceObject;
  subgraph: {
    center_tx_id: string;
    time_step: number;
    capped: boolean;
    nodes: { id: string }[];
    edges: { source: string; target: string }[];
  };
}

const STANDING_NON_CLAIMS = [
  "Outputs are risk assessments and investigative leads, not findings of fact.",
  "Dataset labels are annotations from a data provider, not ground truth.",
  "Clusters and heuristics are probabilistic; they can be wrong, especially with CoinJoin or custodial patterns.",
  "Performance on historical benchmarks does not predict performance on future or different data.",
  "Only Bitcoin on the listed datasets is validated.",
];

export const DEMO_BENCHMARK_PRESETS: DemoBenchmarkPreset[] = [
  {
    tx_id: "syn-tx-4001",
    time_step: 40,
    label: "Step 40 · High-Risk Lead",
    evidence: {
      case_id: "demo-syn-4001",
      subject_type: "transaction",
      subject_id: "syn-tx-4001",
      versions: { schema_version: "1.0.0", code_version: "0.1.0-trace", split_id: "fixed_chronological" },
      decision: { status: "flag_for_review", calibrated_risk: 0.814 },
      components: [
        {
          component_type: "tabular",
          model_id: "synthetic_demo_xgb_platt",
          version: "demo-fixture",
          evaluation_state: "evaluated",
          calibrated_score: 0.814,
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
          description: "Local_feature_53 attribution (synthetic demo fixture)",
          value: 0.248,
          direction: "increases_risk",
          magnitude: 0.248,
          explainer: "local_perturbation",
          source_pointers: ["synthetic:demo-4001:Local_feature_53"],
        },
        {
          evidence_id: "ev-2",
          evidence_type: "feature",
          description: "Local_feature_18 attribution (synthetic demo fixture)",
          value: 0.163,
          direction: "increases_risk",
          magnitude: 0.163,
          explainer: "local_perturbation",
          source_pointers: ["synthetic:demo-4001:Local_feature_18"],
        },
      ],
      heuristic_hits: [
        {
          detector_name: "fanout_ge_10",
          parameters: { min_fan_degree: 10 },
          matched_structure: "none (synthetic demo)",
          confidence_qualifier: "validated_low_precision",
          validation_status: "validated_low_precision",
        },
      ],
      data_quality: {
        missing_fraction: 0.0,
        period_reliability: "nominal",
        note: "Synthetic demo fixture (Decision D-28).",
      },
      limitations: ["synthetic_example_only", "dataset_label_uncertainty", "no_live_chain_ingestion"],
      non_claims: STANDING_NON_CLAIMS,
      review: { state: "pending", reviewer_role: null, timestamp: null },
    },
    subgraph: {
      center_tx_id: "syn-tx-4001",
      time_step: 40,
      capped: false,
      nodes: [
        { id: "syn-tx-4001" },
        { id: "syn-in-101" },
        { id: "syn-in-102" },
        { id: "syn-out-201" },
        { id: "syn-out-202" },
      ],
      edges: [
        { source: "syn-in-101", target: "syn-tx-4001" },
        { source: "syn-in-102", target: "syn-tx-4001" },
        { source: "syn-tx-4001", target: "syn-out-201" },
        { source: "syn-tx-4001", target: "syn-out-202" },
      ],
    },
  },
  {
    tx_id: "syn-tx-4002",
    time_step: 41,
    label: "Step 41 · Low-Risk",
    evidence: {
      case_id: "demo-syn-4002",
      subject_type: "transaction",
      subject_id: "syn-tx-4002",
      versions: { schema_version: "1.0.0", code_version: "0.1.0-trace", split_id: "fixed_chronological" },
      decision: { status: "low_risk_no_flag", calibrated_risk: 0.062 },
      components: [
        {
          component_type: "tabular",
          model_id: "synthetic_demo_xgb_platt",
          version: "demo-fixture",
          evaluation_state: "evaluated",
          calibrated_score: 0.062,
          calibration_status: "fitted",
          data_source: "synthetic_demo_fixture",
        },
      ],
      evidence_records: [
        {
          evidence_id: "ev-1",
          evidence_type: "feature",
          description: "Local_feature_12 attribution (synthetic demo fixture)",
          value: -0.184,
          direction: "decreases_risk",
          magnitude: 0.184,
          explainer: "local_perturbation",
          source_pointers: ["synthetic:demo-4002:Local_feature_12"],
        },
      ],
      heuristic_hits: [],
      data_quality: {
        missing_fraction: 0.0,
        period_reliability: "nominal",
        note: "Synthetic demo fixture (Decision D-28).",
      },
      limitations: ["synthetic_example_only", "dataset_label_uncertainty"],
      non_claims: STANDING_NON_CLAIMS,
      review: { state: "pending", reviewer_role: null, timestamp: null },
    },
    subgraph: {
      center_tx_id: "syn-tx-4002",
      time_step: 41,
      capped: false,
      nodes: [
        { id: "syn-tx-4002" },
        { id: "syn-in-301" },
        { id: "syn-out-302" },
        { id: "syn-out-303" },
      ],
      edges: [
        { source: "syn-in-301", target: "syn-tx-4002" },
        { source: "syn-tx-4002", target: "syn-out-302" },
        { source: "syn-tx-4002", target: "syn-out-303" },
      ],
    },
  },
  {
    tx_id: "syn-tx-4003",
    time_step: 42,
    label: "Step 42 · Abstain (Uncertain)",
    evidence: {
      case_id: "demo-syn-4003",
      subject_type: "transaction",
      subject_id: "syn-tx-4003",
      versions: { schema_version: "1.0.0", code_version: "0.1.0-trace", split_id: "fixed_chronological" },
      decision: { status: "insufficient_evidence", calibrated_risk: 0.412 },
      components: [
        {
          component_type: "tabular",
          model_id: "synthetic_demo_xgb_platt",
          version: "demo-fixture",
          evaluation_state: "evaluated",
          calibrated_score: 0.412,
          calibration_status: "fitted",
          data_source: "synthetic_demo_fixture",
        },
      ],
      evidence_records: [
        {
          evidence_id: "ev-1",
          evidence_type: "feature",
          description: "Score falls inside [0.25, 0.65] abstention band (synthetic demo fixture)",
          value: 0.041,
          direction: "neutral",
          magnitude: 0.041,
          explainer: "abstention_policy",
          source_pointers: ["synthetic:demo-4003:abstention_band"],
        },
      ],
      heuristic_hits: [],
      data_quality: {
        missing_fraction: 0.0,
        period_reliability: "nominal",
        note: "Synthetic demo fixture (Decision D-28).",
      },
      limitations: ["synthetic_example_only", "uncertainty_band_abstention"],
      non_claims: STANDING_NON_CLAIMS,
      review: { state: "pending", reviewer_role: null, timestamp: null },
    },
    subgraph: {
      center_tx_id: "syn-tx-4003",
      time_step: 42,
      capped: false,
      nodes: [{ id: "syn-tx-4003" }, { id: "syn-in-401" }, { id: "syn-out-402" }],
      edges: [
        { source: "syn-in-401", target: "syn-tx-4003" },
        { source: "syn-tx-4003", target: "syn-out-402" },
      ],
    },
  },
  {
    tx_id: "syn-tx-4501",
    time_step: 45,
    label: "Step 45 · Post-Shift Period",
    evidence: {
      case_id: "demo-syn-4501",
      subject_type: "transaction",
      subject_id: "syn-tx-4501",
      versions: { schema_version: "1.0.0", code_version: "0.1.0-trace", split_id: "fixed_chronological" },
      decision: { status: "unreliable_period", calibrated_risk: 0.184 },
      components: [
        {
          component_type: "tabular",
          model_id: "synthetic_demo_xgb_platt",
          version: "demo-fixture",
          evaluation_state: "evaluated",
          calibrated_score: 0.184,
          calibration_status: "fitted",
          data_source: "synthetic_demo_fixture",
        },
      ],
      evidence_records: [
        {
          evidence_id: "ev-1",
          evidence_type: "feature",
          description: "Step 45 sits after step-43 shift collapse (AP 0.8870 -> 0.0387)",
          value: -0.112,
          direction: "neutral",
          magnitude: 0.112,
          explainer: "score_drift_monitor",
          source_pointers: ["synthetic:demo-4501:step_45_shift"],
        },
      ],
      heuristic_hits: [],
      data_quality: {
        missing_fraction: 0.0,
        period_reliability: "degraded_post_shift",
        note: "Synthetic demo fixture illustrating post-step-43 abstention.",
      },
      limitations: ["synthetic_example_only", "post_step43_shift"],
      non_claims: STANDING_NON_CLAIMS,
      review: { state: "pending", reviewer_role: null, timestamp: null },
    },
    subgraph: {
      center_tx_id: "syn-tx-4501",
      time_step: 45,
      capped: false,
      nodes: [
        { id: "syn-tx-4501" },
        { id: "syn-in-501" },
        { id: "syn-out-502" },
        { id: "syn-out-503" },
      ],
      edges: [
        { source: "syn-in-501", target: "syn-tx-4501" },
        { source: "syn-tx-4501", target: "syn-out-502" },
        { source: "syn-tx-4501", target: "syn-out-503" },
      ],
    },
  },
];

export const DEMO_GRAPH_PRESETS: Record<
  string,
  { nodes: { id: string; features: Record<string, number> }[]; edges: { source: string; target: string }[] }
> = {
  "SYNTHETIC: 4-Node Peel Chain": {
    nodes: [
      { id: "syn-n1", features: { Local_feature_1: 0.12, Local_feature_2: -0.34, Local_feature_53: 0.81 } },
      { id: "syn-n2", features: { Local_feature_1: 0.25, Local_feature_2: -0.18, Local_feature_53: 0.44 } },
      { id: "syn-n3", features: { Local_feature_1: -0.09, Local_feature_2: 0.22, Local_feature_53: 0.19 } },
      { id: "syn-n4", features: { Local_feature_1: -0.41, Local_feature_2: 0.65, Local_feature_53: -0.27 } },
    ],
    edges: [
      { source: "syn-n1", target: "syn-n2" },
      { source: "syn-n2", target: "syn-n3" },
      { source: "syn-n3", target: "syn-n4" },
    ],
  },
  "SYNTHETIC: 5-Node Fan-Out": {
    nodes: [
      { id: "syn-hub", features: { Local_feature_1: 0.74, Local_feature_2: -0.52, Local_feature_53: 0.91 } },
      { id: "syn-leaf-1", features: { Local_feature_1: 0.18, Local_feature_2: 0.04, Local_feature_53: 0.21 } },
      { id: "syn-leaf-2", features: { Local_feature_1: 0.22, Local_feature_2: -0.11, Local_feature_53: 0.15 } },
      { id: "syn-leaf-3", features: { Local_feature_1: -0.14, Local_feature_2: 0.31, Local_feature_53: -0.08 } },
      { id: "syn-leaf-4", features: { Local_feature_1: -0.33, Local_feature_2: 0.47, Local_feature_53: -0.22 } },
    ],
    edges: [
      { source: "syn-hub", target: "syn-leaf-1" },
      { source: "syn-hub", target: "syn-leaf-2" },
      { source: "syn-hub", target: "syn-leaf-3" },
      { source: "syn-hub", target: "syn-leaf-4" },
    ],
  },
  "SYNTHETIC: 6-Node Mixed Cluster": {
    nodes: [
      { id: "syn-a", features: { Local_feature_1: 0.45, Local_feature_2: -0.21, Local_feature_53: 0.62 } },
      { id: "syn-b", features: { Local_feature_1: 0.31, Local_feature_2: -0.12, Local_feature_53: 0.48 } },
      { id: "syn-c", features: { Local_feature_1: 0.05, Local_feature_2: 0.19, Local_feature_53: 0.11 } },
      { id: "syn-d", features: { Local_feature_1: -0.28, Local_feature_2: 0.41, Local_feature_53: -0.19 } },
      { id: "syn-e", features: { Local_feature_1: -0.52, Local_feature_2: 0.58, Local_feature_53: -0.34 } },
      { id: "syn-f", features: { Local_feature_1: 0.11, Local_feature_2: 0.02, Local_feature_53: 0.27 } },
    ],
    edges: [
      { source: "syn-a", target: "syn-b" },
      { source: "syn-b", target: "syn-c" },
      { source: "syn-b", target: "syn-d" },
      { source: "syn-c", target: "syn-e" },
      { source: "syn-f", target: "syn-b" },
    ],
  },
};

export function buildDemoRows(variant: "normal" | "ood" | "missing"): Record<string, number | null>[] {
  const row: Record<string, number | null> = {};
  for (let i = 1; i <= 165; i++) {
    const key = i <= 93 ? `Local_feature_${i}` : `Aggregate_feature_${i - 93}`;
    if (variant === "missing" && i % 2 === 0) {
      row[key] = null;
    } else if (variant === "ood") {
      row[key] = Number((Math.sin(i) * 4.5).toFixed(4));
    } else {
      row[key] = Number((Math.sin(i) * 0.25).toFixed(4));
    }
  }
  return [row];
}
