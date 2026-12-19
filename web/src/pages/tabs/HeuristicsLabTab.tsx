import { useState } from "react";
import { InteractiveGraphView } from "../../components/InteractiveGraphView";
import { fetchWithRetry, formatApiError } from "../../lib/api";

interface DetectorResult {
  detector_name: string;
  pattern_status: "matched" | "not_matched" | "not_evaluable";
  note: string;
  parameters: Record<string, unknown>;
  matched_structure: string;
  confidence_qualifier: string;
  truncated: boolean;
  coinjoin_caution: string;
  validation_status: string;
  evaluation_card: {
    precision: number | null;
    recall: number | null;
    base_rate: number | null;
    evaluation_setting: string;
    what_it_does_not_mean: string;
  };
}

const SYNTHETIC_DEMOS: Record<string, object> = {
  "SYNTHETIC: Peel Chain": {
    source_node: "syn-A",
    edges: [
      { source: "syn-A", target: "syn-B", amount: 10.0, timestamp: 1 },
      { source: "syn-B", target: "syn-C", amount: 9.4, timestamp: 2 },
      { source: "syn-C", target: "syn-D", amount: 8.8, timestamp: 3 },
      { source: "syn-D", target: "syn-E", amount: 8.2, timestamp: 4 },
    ],
  },
  "SYNTHETIC: Equal-Output CoinJoin": {
    source_node: "syn-cj-tx",
    num_input_addresses: 4,
    num_output_addresses: 4,
    equal_output_count: 4,
    edges: [
      { source: "syn-cj-tx", target: "syn-out1", amount: 0.5, timestamp: 1 },
      { source: "syn-cj-tx", target: "syn-out2", amount: 0.5, timestamp: 1 },
      { source: "syn-cj-tx", target: "syn-out3", amount: 0.5, timestamp: 1 },
      { source: "syn-cj-tx", target: "syn-out4", amount: 0.5, timestamp: 1 },
    ],
  },
  "SYNTHETIC: High Fan-Out (12)": {
    source_node: "syn-hub",
    edges: Array.from({ length: 12 }, (_, i) => ({
      source: "syn-hub",
      target: `syn-leaf-${i + 1}`,
      amount: Number((1.2 - i * 0.05).toFixed(2)),
      timestamp: i + 1,
    })),
  },
  "SYNTHETIC: High Fan-In (10)": {
    source_node: "syn-in-1",
    edges: Array.from({ length: 10 }, (_, i) => ({
      source: `syn-in-${i + 1}`,
      target: "syn-sink",
      amount: Number((0.75 + i * 0.1).toFixed(2)),
      timestamp: i + 1,
    })),
  },
};

export function HeuristicsLabTab() {
  const [policy, setPolicy] = useState<"haircut" | "poison" | "fifo">("haircut");
  const [graphJson, setGraphJson] = useState<string>(JSON.stringify(SYNTHETIC_DEMOS["SYNTHETIC: Peel Chain"], null, 2));
  const [parsedEdges, setParsedEdges] = useState<{ source: string; target: string; amount?: number }[]>([]);
  const [sourceNode, setSourceNode] = useState<string>("syn-A");
  const [detectors, setDetectors] = useState<DetectorResult[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  async function runHeuristics() {
    setLoading(true);
    setError(null);
    let parsed: Record<string, unknown>;
    try {
      parsed = JSON.parse(graphJson) as Record<string, unknown>;
    } catch (err) {
      setError(`Invalid graph JSON: ${String(err)}`);
      setLoading(false);
      return;
    }

    try {
      setParsedEdges(Array.isArray(parsed.edges) ? (parsed.edges as { source: string; target: string; amount?: number }[]) : []);
      setSourceNode(String(parsed.source_node ?? ""));
      const res = await fetchWithRetry("/v1/public/heuristics", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ ...parsed, taint_policy: policy }),
      });
      const data = await res.json();
      if (!res.ok) {
        setError(data.message ?? data.error_code ?? "Heuristics failed");
        setDetectors(null);
      } else {
        setDetectors(data.detectors as DetectorResult[]);
      }
    } catch (err) {
      setError(formatApiError(err, "Heuristics check"));
    } finally {
      setLoading(false);
    }
  }

  return (
    <div style={{ display: "grid", gap: 16 }}>
      <div className="banner banner-info">
        <strong>Pattern Status Only (Never a Verdict):</strong> Heuristics report structural patterns. A{" "}
        <span className="mono">not_matched</span> status does not indicate safety. Standalone degree rules measured 0.0000 precision and recall in E11.
      </div>

      <div className="card" style={{ display: "grid", gap: 12 }}>
        <div style={{ display: "flex", gap: 8, flexWrap: "wrap", alignItems: "center" }}>
          {Object.entries(SYNTHETIC_DEMOS).map(([label, obj]) => (
            <button key={label} type="button" className="btn btn-sm" onClick={() => setGraphJson(JSON.stringify(obj, null, 2))}>
              {label}
            </button>
          ))}
          <label htmlFor="taint-policy" style={{ fontSize: "0.85rem", fontWeight: 600, marginLeft: "auto" }}>
            Taint Policy:
          </label>
          <select
            id="taint-policy"
            value={policy}
            onChange={(e) => setPolicy(e.target.value as "haircut" | "poison" | "fifo")}
            style={{ padding: "6px 10px", borderRadius: 6, border: "1px solid var(--border)", background: "var(--surface-alt)", color: "var(--fg)" }}
          >
            <option value="haircut">Haircut (proportional)</option>
            <option value="poison">Poison (all outputs)</option>
            <option value="fifo">FIFO (first output)</option>
          </select>
        </div>

        <textarea
          rows={8}
          value={graphJson}
          onChange={(e) => setGraphJson(e.target.value)}
          className="mono"
          aria-label="Transaction graph JSON"
          style={{ width: "100%", padding: 10, borderRadius: 8, border: "1px solid var(--border)", background: "var(--surface-alt)", color: "var(--fg)" }}
        />

        <div>
          <button type="button" className="btn btn-primary" disabled={loading} onClick={runHeuristics}>
            {loading ? "Running..." : "Run Structural Detectors"}
          </button>
        </div>
      </div>

      {error && <div className="banner banner-warn" role="alert">{error}</div>}

      {detectors && (
        <div style={{ display: "grid", gap: 16 }} className="tab-panel-enter">
          {parsedEdges.length > 0 && (
            <InteractiveGraphView
              title="Analyzed Transaction Flow Graph"
              nodes={Array.from(new Set(parsedEdges.flatMap((e) => [e.source, e.target]))).map((id) => ({
                id,
                isCenter: id === sourceNode,
              }))}
              edges={parsedEdges}
            />
          )}
          <div className="grid-2">
            {detectors.map((d) => (
            <article key={d.detector_name} className="card">
              <div style={{ display: "flex", justifyContent: "space-between", gap: 8, flexWrap: "wrap" }}>
                <h3 style={{ margin: 0, fontSize: "1rem" }} className="mono">{d.detector_name}</h3>
                <span className={`badge ${d.pattern_status === "matched" ? "badge-warn" : "badge-muted"}`}>
                  {d.pattern_status}
                </span>
              </div>
              <p style={{ margin: "8px 0", fontSize: "0.86rem" }}>{d.note}</p>
              <div className="muted" style={{ fontSize: "0.8rem" }}>
                <div><strong>Matched structure:</strong> <span className="mono">{d.matched_structure}</span></div>
                <div><strong>Validation:</strong> {d.validation_status}</div>
                <div>
                  <strong>Benchmark Evaluation:</strong>{" "}
                  {d.evaluation_card.precision !== null
                    ? `Precision ${d.evaluation_card.precision.toFixed(4)}, Recall ${d.evaluation_card.recall?.toFixed(4)}, Base Rate ${d.evaluation_card.base_rate?.toFixed(4)}`
                    : "Not evaluated on labeled benchmark"}{" "}
                  ({d.evaluation_card.evaluation_setting})
                </div>
                <div style={{ marginTop: 6 }}><strong>Caution:</strong> {d.coinjoin_caution}</div>
              </div>
            </article>
          ))}
          </div>
        </div>
      )}
    </div>
  );
}
