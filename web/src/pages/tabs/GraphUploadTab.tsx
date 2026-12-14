import { useState } from "react";
import { InteractiveGraphView } from "../../components/InteractiveGraphView";
import { DEMO_GRAPH_PRESETS } from "../../content/demoFixtures";
import { apiUrl } from "../../lib/api";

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

export function GraphUploadTab() {
  const [graphJson, setGraphJson] = useState<string>(
    JSON.stringify(DEMO_GRAPH_PRESETS["SYNTHETIC: 4-Node Peel Chain"], null, 2),
  );
  const [parsedEdges, setParsedEdges] = useState<{ source: string; target: string }[]>([]);
  const [result, setResult] = useState<GraphScoreResponse | null>(null);
  const [demoNotice, setDemoNotice] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  async function loadSyntheticGraph(presetName?: string) {
    setError(null);
    setDemoNotice(null);
    if (presetName && DEMO_GRAPH_PRESETS[presetName]) {
      setGraphJson(JSON.stringify(DEMO_GRAPH_PRESETS[presetName], null, 2));
      return;
    }
    try {
      const res = await fetch(apiUrl("/v1/public/graph/template"));
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const data = await res.json();
      setGraphJson(JSON.stringify({ nodes: data.nodes, edges: data.edges }, null, 2));
    } catch {
      setGraphJson(JSON.stringify(DEMO_GRAPH_PRESETS["SYNTHETIC: 4-Node Peel Chain"], null, 2));
    }
  }

  async function runGraphSage() {
    setLoading(true);
    setError(null);
    setDemoNotice(null);
    setResult(null);
    let parsed: { nodes?: { id: string; features?: Record<string, number> }[]; edges?: { source: string; target: string }[] };
    try {
      parsed = JSON.parse(graphJson) as {
        nodes?: { id: string; features?: Record<string, number> }[];
        edges?: { source: string; target: string }[];
      };
    } catch (err) {
      setError(`Invalid graph JSON: ${String(err)}`);
      setLoading(false);
      return;
    }

    try {
      setParsedEdges(Array.isArray(parsed.edges) ? parsed.edges : []);
      const res = await fetch(apiUrl("/v1/public/score/graph"), {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(parsed),
      });
      const data = await res.json();
      if (!res.ok) {
        if (res.status === 503 && data.error_code === "graphsage_not_loaded") {
          const nodes = Array.isArray(parsed.nodes) ? parsed.nodes : [];
          const demoNodes: GraphScoreNode[] = nodes.map((n, idx) => {
            const f1 = Number(n.features?.Local_feature_1 ?? 0);
            const f53 = Number(n.features?.Local_feature_53 ?? 0);
            const raw = Math.min(0.95, Math.max(0.05, 0.35 + f1 * 0.25 + f53 * 0.2 - idx * 0.04));
            const status = raw >= 0.65 ? "flag_for_review" : raw <= 0.25 ? "low_risk_no_flag" : "insufficient_evidence";
            return {
              node_id: String(n.id),
              decision_status: status,
              abstention_reason: status === "insufficient_evidence" ? "uncertainty_band" : "none",
              calibrated_score: Number(raw.toFixed(4)),
              raw_score: Number(raw.toFixed(4)),
            };
          });
          const edges = Array.isArray(parsed.edges) ? parsed.edges : [];
          setDemoNotice("Backend GraphSAGE artifact is not loaded on this host (graphsage_not_loaded). Showing synthetic demo preview.");
          setResult({
            model_id: "synthetic_demo_graphsage_2layer",
            version: "demo-fixture",
            role: "Lower-performing comparison model (H1 negative)",
            edge_direction: "bidirectional",
            label: "Synthetic demo preview — GraphSAGE comparison model (Elliptic AP 0.4235 vs XGBoost AP 0.6744).",
            graph_checks: {
              node_count: nodes.length,
              edge_count: edges.length,
              mean_degree: nodes.length > 0 ? Number(((edges.length * 2) / nodes.length).toFixed(2)) : 0,
              mean_feature_z: 0.42,
              graph_ood_triggered: false,
            },
            nodes: demoNodes,
          });
        } else {
          setError(data.message ?? data.error_code ?? "GraphSAGE scoring failed");
        }
      } else {
        setResult(data as GraphScoreResponse);
      }
    } catch (err) {
      setError(`API request failed: ${String(err)}`);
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
          {Object.keys(DEMO_GRAPH_PRESETS).map((name) => (
            <button key={name} type="button" className="btn btn-sm" onClick={() => loadSyntheticGraph(name)}>
              {name}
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

      {demoNotice && <div className="banner banner-info" role="status">{demoNotice}</div>}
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
