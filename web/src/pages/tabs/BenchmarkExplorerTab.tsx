import { useEffect, useState } from "react";
import { AttributionBanner } from "../../components/AttributionBanner";
import { EvidenceView } from "../../components/EvidenceView";
import { InteractiveGraphView } from "../../components/InteractiveGraphView";
import { DEMO_BENCHMARK_PRESETS } from "../../content/demoFixtures";
import { apiUrl } from "../../lib/api";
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
  const [demoNotice, setDemoNotice] = useState<string | null>(null);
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
          setError(`Could not load benchmark index: ${String(err)}`);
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
    setDemoNotice(null);

    const preset = DEMO_BENCHMARK_PRESETS.find((p) => p.tx_id === trimmed);
    if (preset) {
      setEvidence(preset.evidence);
      setSubgraph(preset.subgraph);
      setDemoNotice("Showing synthetic demo fixture (Decision D-28).");
      setLoading(false);
      return;
    }

    try {
      const res = await fetch(apiUrl("/v1/public/score"), {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ blockchain: "BTC", subject_type: "transaction", subject_id: trimmed }),
      });
      const data = await res.json();
      if (!res.ok) {
        if (res.status === 503 && data.error_code === "no_runtime") {
          const fallback = DEMO_BENCHMARK_PRESETS[0];
          setEvidence({
            ...fallback.evidence,
            case_id: `demo-${trimmed}`,
            subject_id: trimmed,
            decision: { status: "insufficient_evidence", calibrated_risk: 0.412 },
          });
          setSubgraph({ ...fallback.subgraph, center_tx_id: trimmed });
          setDemoNotice("Backend model artifact is not loaded on this host (no_runtime). Showing synthetic demo fallback.");
        } else {
          setError(data.message ?? data.error_code ?? "Scoring failed");
          setEvidence(null);
        }
        setLoading(false);
        return;
      }

      setEvidence(data.evidence as EvidenceObject);
      const subRes = await fetch(apiUrl(`/v1/public/benchmark/subgraph/${encodeURIComponent(trimmed)}`));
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
        <div className="card">
          <div className="muted" style={{ fontSize: "0.82rem", marginBottom: 8 }}>
            Synthetic demo transactions (click any option to inspect EvidenceObject &amp; 1-hop subgraph):
          </div>
          <div style={{ display: "flex", flexWrap: "wrap", gap: 8 }}>
            {DEMO_BENCHMARK_PRESETS.map((preset) => (
              <button
                key={preset.tx_id}
                type="button"
                className="btn btn-sm"
                onClick={() => {
                  setStep(preset.time_step);
                  setTxId(preset.tx_id);
                  void scoreTx(preset.tx_id);
                }}
              >
                <span className="mono">{preset.tx_id}</span> · {preset.label}
              </button>
            ))}
          </div>
        </div>
      )}

      {demoNotice && (
        <div className="banner banner-info" role="status">
          {demoNotice}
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
