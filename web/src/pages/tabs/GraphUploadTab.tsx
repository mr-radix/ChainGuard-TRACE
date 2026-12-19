import { useState } from "react";
import { InteractiveGraphView } from "../../components/InteractiveGraphView";
import { fetchWithRetry, formatApiError } from "../../lib/api";

interface GraphScoreNode {
  node_id: string;
  decision_status: string;
  abstention_reason: string;
  calibrated_score: number;
  raw_score: number;
}

interface GraphScoreResponse {
  model_id: string;
  version: string;
  role: string;
  edge_direction: string;
  label: string;
  graph_checks: {
    node_count: number;
    edge_count: number;
    mean_degree: number;
    mean_feature_z: number;
    graph_ood_triggered: boolean;
  };
  nodes: GraphScoreNode[];
}

type GraphPresetId = "default4" | "peel5" | "fanout6" | "cycle6";

const GRAPH_PRESETS: { id: GraphPresetId; label: string }[] = [
  { id: "default4", label: "Sample 1: 4-Node Default" },
  { id: "peel5", label: "Sample 2: 5-Node Peel Chain" },
  { id: "fanout6", label: "Sample 3: 6-Node Fan-Out Star" },
  { id: "cycle6", label: "Sample 4: 6-Node Mixing Cycle" },
];

function buildGraphPreset(
  baseFeatures: Record<string, number>,
  preset: GraphPresetId,
): { nodes: { id: string; features: Record<string, number> }[]; edges: { source: string; target: string }[] } {
  const scaleFeatures = (factor: number): Record<string, number> => {
    const out: Record<string, number> = {};
    for (const [k, v] of Object.entries(baseFeatures)) {
      out[k] = Number((v * factor).toFixed(4));
    }
    return out;
  };
  if (preset === "peel5") {
    const ids = ["syn-p1", "syn-p2", "syn-p3", "syn-p4", "syn-p5"];
    return {
      nodes: ids.map((id, i) => ({ id, features: scaleFeatures(0.8 + i * 0.15) })),
      edges: [
        { source: "syn-p1", target: "syn-p2" },
        { source: "syn-p2", target: "syn-p3" },
        { source: "syn-p3", target: "syn-p4" },
        { source: "syn-p4", target: "syn-p5" },
      ],
    };
  }
  if (preset === "fanout6") {
    const leaves = ["syn-l1", "syn-l2", "syn-l3", "syn-l4", "syn-l5"];
    return {
      nodes: [
        { id: "syn-hub", features: scaleFeatures(1.4) },
        ...leaves.map((id, i) => ({ id, features: scaleFeatures(0.6 + i * 0.1) })),
      ],
      edges: leaves.map((id) => ({ source: "syn-hub", target: id })),
    };
  }
  const ids = ["syn-c1", "syn-c2", "syn-c3", "syn-c4", "syn-c5", "syn-c6"];
  return {
    nodes: ids.map((id, i) => ({ id, features: scaleFeatures(0.9 + i * 0.12) })),
    edges: [
      { source: "syn-c1", target: "syn-c2" },
      { source: "syn-c2", target: "syn-c3" },
      { source: "syn-c3", target: "syn-c4" },
      { source: "syn-c4", target: "syn-c5" },
      { source: "syn-c5", target: "syn-c6" },
      { source: "syn-c6", target: "syn-c1" },
      { source: "syn-c2", target: "syn-c5" },
    ],
  };
}

export function GraphUploadTab() {
  const [graphJson, setGraphJson] = useState<string>("");
  const [parsedEdges, setParsedEdges] = useState<{ source: string; target: string }[]>([]);
  const [result, setResult] = useState<GraphScoreResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  async function loadSyntheticGraph(preset: GraphPresetId = "default4") {
    setError(null);
    try {
      const res = await fetchWithRetry("/v1/public/graph/template");
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const data = await res.json();
      if (preset === "default4") {
        setGraphJson(JSON.stringify({ nodes: data.nodes, edges: data.edges }, null, 2));
      } else {
        const baseFeatures = (data.nodes?.[0]?.features ?? {}) as Record<string, number>;
        setGraphJson(JSON.stringify(buildGraphPreset(baseFeatures, preset), null, 2));
      }
    } catch (err) {
      setError(formatApiError(err, "Graph template load"));
    }
  }

  async function runGraphSage() {
    setLoading(true);
    setError(null);
    setResult(null);
    let parsed: { nodes?: unknown; edges?: { source: string; target: string }[] };
    try {
      parsed = JSON.parse(graphJson) as { nodes?: unknown; edges?: { source: string; target: string }[] };
    } catch (err) {
      setError(`Invalid graph JSON: ${String(err)}`);
      setLoading(false);
      return;
    }

    try {
      setParsedEdges(Array.isArray(parsed.edges) ? parsed.edges : []);
      const res = await fetchWithRetry("/v1/public/score/graph", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(parsed),
      });
      const data = await res.json();
      if (!res.ok) {
        setError(data.message ?? data.error_code ?? "GraphSAGE scoring failed");
      } else {
        setResult(data as GraphScoreResponse);
      }
    } catch (err) {
      setError(formatApiError(err, "GraphSAGE scoring"));
    } finally {
      setLoading(false);
    }
  }

  return (
    <div style={{ display: "grid", gap: 16 }}>
      <div className="banner banner-warn">
        <strong>Lower-Performing Comparison Model (H1 Negative):</strong> Inductive 2-layer GraphSAGE (bidirectional edges, SHA-256 verified <span className="mono">weights_only=True</span>). On Elliptic, 5-seed GraphSAGE (AP 0.4235) did not beat tuned tabular XGBoost (AP 0.6744). Transductive-only GNNs are excluded.
      </div>

      <div className="banner banner-info">
        <strong>Graph supplied by you; scores depend on the neighbors you provide.</strong> Max 100 nodes and 300 edges. Graph-level OOD checks trigger <span className="mono">insufficient_evidence (graph_ood_abstain)</span> when node features or degree deviate far from training step graphs.
      </div>

      <div className="card" style={{ display: "grid", gap: 12 }}>
        <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
          {GRAPH_PRESETS.map((p) => (
            <button key={p.id} type="button" className="btn btn-sm" onClick={() => void loadSyntheticGraph(p.id)}>
              {p.label}
            </button>
          ))}
        </div>

        <label htmlFor="graphsage-input" style={{ fontSize: "0.85rem", fontWeight: 600 }}>
          Nodes (165-feature benchmark schema) &amp; Directed Edges JSON
        </label>
        <textarea
          id="graphsage-input"
          rows={9}
          value={graphJson}
          onChange={(e) => setGraphJson(e.target.value)}
          placeholder='{"nodes": [{"id": "n1", "features": {...}}], "edges": [{"source": "n1", "target": "n2"}]}'
          className="mono"
          style={{ width: "100%", padding: 10, borderRadius: 8, border: "1px solid var(--glass-border)", background: "var(--glass-alt)", color: "var(--fg)" }}
        />

        <div>
          <button type="button" className="btn btn-primary" disabled={loading || !graphJson.trim()} onClick={runGraphSage}>
            {loading ? "Running GraphSAGE..." : "Score Graph with GraphSAGE"}
          </button>
        </div>
      </div>

      {error && <div className="banner banner-warn" role="alert">{error}</div>}

      {result && (
        <div style={{ display: "grid", gap: 16 }} className="tab-panel-enter">
          <div className="card">
            <div style={{ display: "flex", justifyContent: "space-between", flexWrap: "wrap", gap: 8, marginBottom: 10 }}>
              <div>
                <div className="muted mono" style={{ fontSize: "0.78rem" }}>
                  {result.model_id} ({result.version}) · edge_direction={result.edge_direction}
                </div>
                <div style={{ fontWeight: 700, marginTop: 4 }}>{result.label}</div>
              </div>
              <span className={`badge ${result.graph_checks.graph_ood_triggered ? "badge-warn" : "badge-ok"}`}>
                {result.graph_checks.graph_ood_triggered ? "Graph OOD Abstained" : "Graph Checks Nominal"}
              </span>
            </div>

            <div className="muted mono" style={{ fontSize: "0.8rem" }}>
              Nodes: {result.graph_checks.node_count} · Edges: {result.graph_checks.edge_count} · Mean Degree: {result.graph_checks.mean_degree} · Mean Feature |z|: {result.graph_checks.mean_feature_z}
            </div>
          </div>

          <InteractiveGraphView
            title="GraphSAGE Scored Subgraph Visual"
            nodes={result.nodes.map((n) => ({
              id: n.node_id,
              score: n.calibrated_score,
              status: n.decision_status,
            }))}
            edges={parsedEdges}
          />

          <div className="card" style={{ overflowX: "auto" }}>
            <table>
              <thead>
                <tr>
                  <th>Node ID</th>
                  <th>Decision Status</th>
                  <th>Reason</th>
                  <th>Calibrated Score</th>
                  <th>Raw Sigmoid</th>
                </tr>
              </thead>
              <tbody>
                {result.nodes.map((n) => (
                  <tr key={n.node_id}>
                    <td className="mono">{n.node_id}</td>
                    <td className="mono">{n.decision_status}</td>
                    <td className="mono">{n.abstention_reason}</td>
                    <td className="mono">{n.calibrated_score.toFixed(4)}</td>
                    <td className="mono">{n.raw_score.toFixed(4)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
}
