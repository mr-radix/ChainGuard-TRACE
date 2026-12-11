import { useEffect, useState } from "react";
import { AttributionBanner } from "../../components/AttributionBanner";
import { EvidenceView } from "../../components/EvidenceView";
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

export function BenchmarkExplorerTab({ authToken }: { authToken: string | null }) {
  const [step, setStep] = useState<number>(40);
  const [items, setItems] = useState<BrowseItem[]>([]);
  const [txId, setTxId] = useState<string>("");
  const [evidence, setEvidence] = useState<EvidenceObject | null>(null);
  const [subgraph, setSubgraph] = useState<SubgraphData | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    let active = true;
    fetch(`/v1/public/benchmark/browse?step=${step}`)
      .then((r) => r.json())
      .then((d) => {
        if (!active) return;
        const list = (d.items ?? []) as BrowseItem[];
        setItems(list);
        if (list.length > 0 && !txId) {
          setTxId(list[0].tx_id);
        }
      })
      .catch(() => {
        if (active) setItems([]);
      });
    return () => {
      active = false;
    };
  }, [step]);

  async function scoreTx(targetId: string) {
    if (!targetId.trim()) return;
    setLoading(true);
    setError(null);
    try {
      const res = await fetch("/v1/public/score", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ blockchain: "BTC", subject_type: "transaction", subject_id: targetId.trim() }),
      });
      const data = await res.json();
      if (!res.ok) {
        setError(data.message ?? data.error_code ?? "Scoring failed");
        setEvidence(null);
      } else {
        setEvidence(data.evidence as EvidenceObject);
      }

      const subRes = await fetch(`/v1/public/benchmark/subgraph/${encodeURIComponent(targetId.trim())}`);
      if (subRes.ok) {
        setSubgraph((await subRes.json()) as SubgraphData);
      } else {
        setSubgraph(null);
      }
    } catch (err) {
      setError(String(err));
    } finally {
      setLoading(false);
    }
  }

  async function saveCurrent() {
    if (!authToken || !evidence) return;
    await fetch("/v1/account/sessions", {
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

      {items.length > 0 && (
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
      )}

      {error && (
        <div className="banner banner-warn" role="alert">
          {error}
        </div>
      )}

      {evidence && <EvidenceView evidence={evidence} title={`Benchmark Result: ${evidence.subject_id}`} />}

      {subgraph && (
        <div className="card">
          <h3 style={{ margin: "0 0 8px", fontSize: "1rem" }}>
            Capped 1-Hop Neighborhood ({subgraph.nodes.length} nodes, {subgraph.edges.length} edges{subgraph.capped ? ", capped" : ""})
          </h3>
          {subgraph.edges.length === 0 ? (
            <p className="muted" style={{ margin: 0 }}>No 1-hop edges recorded for this transaction in the edgelist.</p>
          ) : (
            <table>
              <thead>
                <tr>
                  <th>Source txId</th>
                  <th>Target txId</th>
                </tr>
              </thead>
              <tbody>
                {subgraph.edges.map((e, i) => (
                  <tr key={`${e.source}-${e.target}-${i}`}>
                    <td className="mono">{e.source}</td>
                    <td className="mono">{e.target}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      )}
    </div>
  );
}
