export type DecisionStatus =
  | "flag_for_review"
  | "low_risk_no_flag"
  | "insufficient_evidence"
  | "unreliable_period";

export interface ComponentOutput {
  component_type: string;
  model_id: string | null;
  version: string | null;
  evaluation_state: "evaluated" | "not_evaluated";
  calibrated_score: number | null;
  calibration_status: "fitted" | "stale" | "unavailable";
  data_source: string | null;
  evaluated_at?: string | null;
}

export interface EvidenceRecord {
  evidence_id: string;
  evidence_type: string;
  description: string;
  value: unknown;
  direction: "increases_risk" | "decreases_risk" | "neutral";
  magnitude: number;
  explainer: string;
  source_pointers: string[];
}

export interface HeuristicHit {
  detector_name: string;
  parameters: Record<string, unknown>;
  matched_structure: string;
  confidence_qualifier: string;
  validation_status: "validated" | "unvalidated" | "validated_low_precision";
}

export interface EvidenceObject {
  case_id: string;
  subject_type: string;
  subject_id: string;
  versions: {
    schema_version: string;
    code_version: string;
    split_id: string;
    [key: string]: string;
  };
  decision: {
    status: DecisionStatus;
    calibrated_risk: number;
    [key: string]: unknown;
  };
  components: ComponentOutput[];
  evidence_records: EvidenceRecord[];
  heuristic_hits: HeuristicHit[];
  data_quality: Record<string, unknown>;
  limitations: string[];
  non_claims: string[];
  review: {
    state: string;
    reviewer_role: string | null;
    timestamp: string | null;
  };
}

export interface EvaluationCardData {
  id: string;
  title: string;
  role: string;
  metric_name: string;
  value: number | null;
  std?: number | null;
  f1?: number | null;
  recall?: number | null;
  ci_95?: [number | null, number | null] | null;
  base_rate: number | null;
  seeds: number | null;
  evaluation_period: string;
  split: string;
  operating_point: string;
  what_it_does_not_mean: string;
}
