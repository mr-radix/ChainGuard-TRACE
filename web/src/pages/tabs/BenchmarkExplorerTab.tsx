import { useEffect, useState } from "react";
import { AttributionBanner } from "../../components/AttributionBanner";
import { EvidenceView } from "../../components/EvidenceView";
import { InteractiveGraphView } from "../../components/InteractiveGraphView";
import { apiUrl, fetchWithRetry, formatApiError } from "../../lib/api";
import type { EvidenceObject } from "../../types/evidence";

interface BrowseItem {
  tx_id: string;
  time_step: number;
}

interface SubgraphData {
  center_tx_id: string;
  time_step: number | null;
  nodes: { id: string }[];
  edges: { source: string; target: string }[];
  capped: boolean;
}

const NON_CLAIMS = [
  "Outputs are risk assessments and investigative leads, not findings of fact.",
  "Dataset labels are annotations from a data provider, not ground truth.",
  "Clusters and heuristics are probabilistic; they can be wrong, especially with CoinJoin or custodial patterns.",
  "Performance on historical benchmarks does not predict performance on future or different data.",
  "Only Bitcoin on the listed datasets is validated.",
];

const BENCHMARK_DEMO_SAMPLES: {
  tx_id: string;
  time_step: number;
  label: string;
  evidence: EvidenceObject;
  subgraph: SubgraphData;
}[] = [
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
          version: "demo-sample",
          evaluation_state: "evaluated",
          calibrated_score: 0.814,
          calibration_status: "fitted",
          data_source: "synthetic_demo_sample",
        },
      ],
      evidence_records: [
        {
          evidence_id: "ev-1",
          evidence_type: "feature",
          description: "Local_feature_53 attribution (synthetic benchmark sample)",
          value: 0.248,
          direction: "increases_risk",
          magnitude: 0.248,
          explainer: "local_perturbation",
          source_pointers: ["synthetic:bench-4001:Local_feature_53"],
        },
      ],
      heuristic_hits: [],
      data_quality: { missing_fraction: 0.0, period_reliability: "nominal", note: "Synthetic Benchmark Explorer sample (Decision D-28)." },
      limitations: ["synthetic_example_only", "elliptic_raw_index_withheld"],
      non_claims: NON_CLAIMS,
      review: { state: "pending", reviewer_role: null, timestamp: null },
    },
    subgraph: {
      center_tx_id: "syn-tx-4001",
      time_step: 40,
      capped: false,
      nodes: [{ id: "syn-tx-4001" }, { id: "syn-in-101" }, { id: "syn-in-102" }, { id: "syn-out-201" }],
      edges: [
        { source: "syn-in-101", target: "syn-tx-4001" },
        { source: "syn-in-102", target: "syn-tx-4001" },
        { source: "syn-tx-4001", target: "syn-out-201" },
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
          version: "demo-sample",
          evaluation_state: "evaluated",
          calibrated_score: 0.062,
          calibration_status: "fitted",
          data_source: "synthetic_demo_sample",
        },
      ],
      evidence_records: [
        {
          evidence_id: "ev-1",
          evidence_type: "feature",
          description: "Local_feature_12 attribution (synthetic benchmark sample)",
          value: -0.184,
          direction: "decreases_risk",
          magnitude: 0.184,
          explainer: "local_perturbation",
          source_pointers: ["synthetic:bench-4002:Local_feature_12"],
        },
      ],
      heuristic_hits: [],
      data_quality: { missing_fraction: 0.0, period_reliability: "nominal", note: "Synthetic Benchmark Explorer sample (Decision D-28)." },
      limitations: ["synthetic_example_only", "elliptic_raw_index_withheld"],
      non_claims: NON_CLAIMS,
      review: { state: "pending", reviewer_role: null, timestamp: null },
    },
    subgraph: {
      center_tx_id: "syn-tx-4002",
      time_step: 41,
      capped: false,
      nodes: [{ id: "syn-tx-4002" }, { id: "syn-in-301" }, { id: "syn-out-302" }],
      edges: [
        { source: "syn-in-301", target: "syn-tx-4002" },
        { source: "syn-tx-4002", target: "syn-out-302" },
      ],
    },
  },
  {
    tx_id: "syn-tx-4003",
    time_step: 42,
    label: "Step 42 · Abstain",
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
          version: "demo-sample",
          evaluation_state: "evaluated",
          calibrated_score: 0.412,
          calibration_status: "fitted",
          data_source: "synthetic_demo_sample",
        },
      ],
      evidence_records: [
        {
          evidence_id: "ev-1",
          evidence_type: "feature",
          description: "Score falls inside [0.25, 0.65] abstention band (synthetic benchmark sample)",
          value: 0.041,
          direction: "neutral",
          magnitude: 0.041,
          explainer: "abstention_policy",
          source_pointers: ["synthetic:bench-4003:abstention_band"],
        },
      ],
      heuristic_hits: [],
      data_quality: { missing_fraction: 0.0, period_reliability: "nominal", note: "Synthetic Benchmark Explorer sample (Decision D-28)." },
      limitations: ["synthetic_example_only", "elliptic_raw_index_withheld"],
      non_claims: NON_CLAIMS,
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
    tx_id: "syn-tx-4301",
    time_step: 43,
    label: "Step 43 · Post-Shift Drift",
    evidence: {
      case_id: "demo-syn-4301",
      subject_type: "transaction",
      subject_id: "syn-tx-4301",
      versions: { schema_version: "1.0.0", code_version: "0.1.0-trace", split_id: "fixed_chronological" },
      decision: { status: "unreliable_period", calibrated_risk: 0.742 },
      components: [
        {
          component_type: "tabular",
          model_id: "synthetic_demo_xgb_platt",
          version: "demo-sample",
          evaluation_state: "evaluated",
          calibrated_score: 0.742,
          calibration_status: "fitted",
          data_source: "synthetic_demo_sample",
        },
      ],
      evidence_records: [
        {
          evidence_id: "ev-1",
          evidence_type: "feature",
          description: "Score PSI crossed 0.25 regime-shift threshold at step 43 (synthetic benchmark sample)",
          value: 0.312,
          direction: "increases_risk",
          magnitude: 0.312,
          explainer: "score_psi_drift_gate",
          source_pointers: ["synthetic:bench-4301:score_psi"],
        },
      ],
      heuristic_hits: [],
      data_quality: { missing_fraction: 0.0, period_reliability: "drifted", note: "Post-shift regime (steps 43–49); predictions gated as unreliable_period." },
      limitations: ["synthetic_example_only", "elliptic_raw_index_withheld", "post_shift_regime"],
      non_claims: NON_CLAIMS,
      review: { state: "pending", reviewer_role: null, timestamp: null },
    },
    subgraph: {
      center_tx_id: "syn-tx-4301",
      time_step: 43,
      capped: false,
      nodes: [{ id: "syn-tx-4301" }, { id: "syn-in-501" }, { id: "syn-in-502" }, { id: "syn-out-503" }, { id: "syn-out-504" }],
      edges: [
        { source: "syn-in-501", target: "syn-tx-4301" },
        { source: "syn-in-502", target: "syn-tx-4301" },
        { source: "syn-tx-4301", target: "syn-out-503" },
        { source: "syn-tx-4301", target: "syn-out-504" },
      ],
    },
  },
  {
    tx_id: "syn-tx-4502",
    time_step: 45,
    label: "Step 45 · Missing Features",
    evidence: {
      case_id: "demo-syn-4502",
      subject_type: "transaction",
      subject_id: "syn-tx-4502",
      versions: { schema_version: "1.0.0", code_version: "0.1.0-trace", split_id: "fixed_chronological" },
      decision: { status: "insufficient_evidence", calibrated_risk: 0.388 },
      components: [
        {
          component_type: "tabular",
          model_id: "synthetic_demo_xgb_platt",
          version: "demo-sample",
          evaluation_state: "evaluated",
          calibrated_score: 0.388,
          calibration_status: "fitted",
          data_source: "synthetic_demo_sample",
        },
      ],
      evidence_records: [
        {
          evidence_id: "ev-1",
          evidence_type: "feature",
          description: "42% of local features missing; abstention triggered (synthetic benchmark sample)",
          value: 0.42,
          direction: "neutral",
          magnitude: 0.42,
          explainer: "missingness_gate",
          source_pointers: ["synthetic:bench-4502:missing_fraction"],
        },
      ],
      heuristic_hits: [],
      data_quality: { missing_fraction: 0.42, period_reliability: "drifted", note: "High feature missingness + post-shift regime." },
      limitations: ["synthetic_example_only", "elliptic_raw_index_withheld", "high_missingness"],
      non_claims: NON_CLAIMS,
      review: { state: "pending", reviewer_role: null, timestamp: null },
    },
    subgraph: {
      center_tx_id: "syn-tx-4502",
      time_step: 45,
      capped: false,
      nodes: [{ id: "syn-tx-4502" }, { id: "syn-in-601" }, { id: "syn-out-602" }],
      edges: [
        { source: "syn-in-601", target: "syn-tx-4502" },
        { source: "syn-tx-4502", target: "syn-out-602" },
      ],
    },
  },
  {
    tx_id: "syn-tx-4801",
    time_step: 48,
    label: "Step 48 · Late Window + Peel",
    evidence: {
      case_id: "demo-syn-4801",
      subject_type: "transaction",
      subject_id: "syn-tx-4801",
      versions: { schema_version: "1.0.0", code_version: "0.1.0-trace", split_id: "fixed_chronological" },
      decision: { status: "unreliable_period", calibrated_risk: 0.891 },
      components: [
        {
          component_type: "tabular",
          model_id: "synthetic_demo_xgb_platt",
          version: "demo-sample",
          evaluation_state: "evaluated",
          calibrated_score: 0.891,
          calibration_status: "fitted",
          data_source: "synthetic_demo_sample",
        },
      ],
      evidence_records: [
        {
          evidence_id: "ev-1",
          evidence_type: "feature",
          description: "Local_feature_89 attribution in late step 48 (synthetic benchmark sample)",
          value: 0.341,
          direction: "increases_risk",
          magnitude: 0.341,
          explainer: "local_perturbation",
          source_pointers: ["synthetic:bench-4801:Local_feature_89"],
        },
      ],
      heuristic_hits: [
        {
          detector_name: "peel_chain",
          parameters: { min_hops: 3 },
          matched_structure: "syn-tx-4801 -> syn-out-701 -> syn-out-702",
          confidence_qualifier: "pattern_only",
          validation_status: "unvalidated",
        },
      ],
      data_quality: { missing_fraction: 0.0, period_reliability: "drifted", note: "Late test window (step 48); treat as unreliable_period." },
      limitations: ["synthetic_example_only", "elliptic_raw_index_withheld", "post_shift_regime"],
      non_claims: NON_CLAIMS,
      review: { state: "pending", reviewer_role: null, timestamp: null },
    },
    subgraph: {
      center_tx_id: "syn-tx-4801",
      time_step: 48,
      capped: false,
      nodes: [{ id: "syn-tx-4801" }, { id: "syn-in-700" }, { id: "syn-out-701" }, { id: "syn-out-702" }],
      edges: [
        { source: "syn-in-700", target: "syn-tx-4801" },
        { source: "syn-tx-4801", target: "syn-out-701" },
        { source: "syn-out-701", target: "syn-out-702" },
      ],
    },
  },
];

export function BenchmarkExplorerTab({ authToken }: { authToken: string | null }) {
  const [step, setStep] = useState<number>(40);
  const [items, setItems] = useState<BrowseItem[]>([]);
  const [txId, setTxId] = useState<string>("");
  const [evidence, setEvidence] = useState<EvidenceObject | null>(null);
  const [subgraph, setSubgraph] = useState<SubgraphData | null>(null);
  const [sampleNotice, setSampleNotice] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    let active = true;
    setError(null);
    fetch(apiUrl(`/v1/public/benchmark/browse?step=${step}`))
      .then((r) => {
        if (!r.ok) throw new Error(`HTTP ${r.status}`);
        return r.json();
      })
      .then((d) => {
        if (!active) return;
        const list = (d.items ?? []) as BrowseItem[];
        setItems(list);
        if (list.length > 0 && !txId) {
          setTxId(list[0].tx_id);
        }
      })
      .catch((err) => {
        if (active) {
          setItems([]);
          setError(formatApiError(err, "Benchmark index load"));
        }
      });
    return () => {
      active = false;
    };
  }, [step]);

  async function scoreTx(targetId: string) {
    const trimmed = targetId.trim();
    if (!trimmed) return;
    setLoading(true);
    setError(null);
    setSampleNotice(null);

    const sample = BENCHMARK_DEMO_SAMPLES.find((s) => s.tx_id === trimmed);
    if (sample) {
      setEvidence(sample.evidence);
      setSubgraph(sample.subgraph);
      setSampleNotice("Showing local synthetic Benchmark Explorer sample (raw Elliptic feature index is withheld from public redistribution under CC BY-NC-ND 4.0). Any custom ID you enter queries the live backend directly.");
      setLoading(false);
      return;
    }

    try {
      const res = await fetchWithRetry("/v1/public/score", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ blockchain: "BTC", subject_type: "transaction", subject_id: trimmed }),
      });
      const data = await res.json();
      if (!res.ok) {
        setError(data.message ?? data.error_code ?? "Scoring failed");
        setEvidence(null);
      } else {
        setEvidence(data.evidence as EvidenceObject);
      }

      const subRes = await fetch(apiUrl(`/v1/public/benchmark/subgraph/${encodeURIComponent(trimmed)}`));
      if (subRes.ok) {
        setSubgraph((await subRes.json()) as SubgraphData);
      } else {
        setSubgraph(null);
      }
    } catch (err) {
      setError(formatApiError(err, "Transaction scoring"));
    } finally {
      setLoading(false);
    }
  }

  async function saveCurrent() {
    if (!authToken || !evidence) return;
    await fetch(apiUrl("/v1/account/sessions"), {
      method: "POST",
      headers: { "Content-Type": "application/json", Authorization: `Bearer ${authToken}` },
      body: JSON.stringify({
        title: `Benchmark tx ${evidence.subject_id}`,
        tool: "benchmark",
        result: evidence,
      }),
    });
  }

  return (
    <div style={{ display: "grid", gap: 16 }}>
      <AttributionBanner />
      <div className="banner banner-info">
        <strong>Benchmark Scope (Decision D-28):</strong> Displays <span className="mono">txId</span>, time step, calibrated model output, abstention reason, drift/period status, and feature-index attributions only. Raw feature vectors and bulk export are disabled; dataset annotations are hidden by default.
      </div>

      <div className="card" style={{ display: "flex", flexWrap: "wrap", gap: 12, alignItems: "end" }}>
        <div>
          <label htmlFor="bench-step" style={{ display: "block", fontSize: "0.82rem", fontWeight: 600 }}>
            Time Step (1–49)
          </label>
          <input
            id="bench-step"
            type="number"
            min={1}
            max={49}
            value={step}
            onChange={(e) => setStep(Number(e.target.value) || 40)}
            style={{ padding: "6px 10px", borderRadius: 6, border: "1px solid var(--border)", background: "var(--surface-alt)", color: "var(--fg)", width: 90 }}
          />
        </div>

        <div style={{ flex: "1 1 220px" }}>
          <label htmlFor="bench-txid" style={{ display: "block", fontSize: "0.82rem", fontWeight: 600 }}>
            Elliptic Transaction ID
          </label>
          <input
            id="bench-txid"
            type="text"
            value={txId}
            onChange={(e) => setTxId(e.target.value)}
            placeholder="Select below or enter txId"
            style={{ padding: "6px 10px", borderRadius: 6, border: "1px solid var(--border)", background: "var(--surface-alt)", color: "var(--fg)", width: "100%" }}
          />
        </div>

        <button type="button" className="btn btn-primary" disabled={loading} onClick={() => scoreTx(txId)}>
          {loading ? "Scoring..." : "Score Transaction"}
        </button>

        {authToken && evidence && (
          <button type="button" className="btn" onClick={saveCurrent}>
            Save to My Sessions
          </button>
        )}
      </div>

      {items.length > 0 ? (
        <div className="card">
          <div className="muted" style={{ fontSize: "0.82rem", marginBottom: 8 }}>
            Sampled index entries for step {step} (click to load):
          </div>
          <div style={{ display: "flex", flexWrap: "wrap", gap: 6 }}>
            {items.slice(0, 12).map((it) => (
              <button
                key={it.tx_id}
                type="button"
                className="btn btn-sm mono"
                onClick={() => {
                  setTxId(it.tx_id);
                  void scoreTx(it.tx_id);
                }}
              >
                {it.tx_id}
              </button>
            ))}
          </div>
        </div>
      ) : (
        <div className="card" style={{ display: "grid", gap: 10 }}>
          <div className="banner banner-info" style={{ margin: 0 }}>
            <strong>Benchmark Samples Only (Real-Time Everywhere Else):</strong> Only the synthetic Elliptic samples below are pre-packaged here because the raw <span className="mono">41 MB</span> Elliptic feature matrix is withheld under <span className="mono">CC BY-NC-ND 4.0</span>. Any custom ID you enter above—and all other tools (<strong>Your Data (Rows)</strong>, <strong>GraphSAGE</strong>, <strong>Heuristics Lab</strong>, <strong>Live On-Chain Check</strong>, <strong>API Sandbox</strong>)—run in <strong>real time</strong> against the live backend.
          </div>
          <div style={{ display: "flex", flexWrap: "wrap", gap: 10, alignItems: "center" }}>
            <label htmlFor="bench-sample-select" style={{ fontSize: "0.82rem", fontWeight: 600 }}>
              Select Sample:
            </label>
            <select
              id="bench-sample-select"
              value={BENCHMARK_DEMO_SAMPLES.some((s) => s.tx_id === txId) ? txId : ""}
              onChange={(e) => {
                const chosen = BENCHMARK_DEMO_SAMPLES.find((s) => s.tx_id === e.target.value);
                if (!chosen) return;
                setStep(chosen.time_step);
                setTxId(chosen.tx_id);
                void scoreTx(chosen.tx_id);
              }}
              style={{ padding: "6px 10px", borderRadius: 6, border: "1px solid var(--border)", background: "var(--surface-alt)", color: "var(--fg)", minWidth: 260 }}
            >
              <option value="">-- Choose a synthetic benchmark sample --</option>
              {BENCHMARK_DEMO_SAMPLES.map((s) => (
                <option key={s.tx_id} value={s.tx_id}>
                  {s.tx_id} · {s.label}
                </option>
              ))}
            </select>
          </div>
          <div style={{ display: "flex", flexWrap: "wrap", gap: 8 }}>
            {BENCHMARK_DEMO_SAMPLES.map((s) => (
              <button
                key={s.tx_id}
                type="button"
                className={`btn btn-sm ${txId === s.tx_id ? "btn-primary" : ""}`}
                onClick={() => {
                  setStep(s.time_step);
                  setTxId(s.tx_id);
                  void scoreTx(s.tx_id);
                }}
              >
                <span className="mono">{s.tx_id}</span> · {s.label}
              </button>
            ))}
          </div>
        </div>
      )}

      {sampleNotice && (
        <div className="banner banner-info" role="status">
          {sampleNotice}
        </div>
      )}

      {error && (
        <div className="banner banner-warn" role="alert">
          {error}
        </div>
      )}

      {evidence && <EvidenceView evidence={evidence} title={`Benchmark Result: ${evidence.subject_id}`} />}

      {subgraph && (
        <InteractiveGraphView
          title={`Capped 1-Hop Neighborhood (${subgraph.center_tx_id}${subgraph.capped ? ", capped" : ""})`}
          nodes={subgraph.nodes.map((n) => ({
            id: n.id,
            isCenter: n.id === subgraph.center_tx_id,
          }))}
          edges={subgraph.edges}
          onSelectNode={(id) => {
            if (id !== subgraph.center_tx_id) {
              setTxId(id);
              void scoreTx(id);
            }
          }}
        />
      )}
    </div>
  );
}
