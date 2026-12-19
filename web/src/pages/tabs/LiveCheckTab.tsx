import { useEffect, useState } from "react";
import { InteractiveGraphView } from "../../components/InteractiveGraphView";
import { apiUrl, fetchWithRetry, formatApiError } from "../../lib/api";

interface LiveStatus {
  provider: { configured: boolean; provider_host?: string; circuit_open?: boolean };
  live_model: { enabled: boolean; status: string; message: string };
}

interface PatternStatusItem {
  detector_name: string;
  pattern_status: string;
  note: string;
  matched_structure: string;
  coinjoin_caution: string;
  validation_status: string;
  evaluation_card?: {
    precision: number | null;
    recall: number | null;
    base_rate: number | null;
    evaluation_setting: string;
  };
}

interface LiveCheckResult {
  report_schema?: string;
  generated_at?: number;
  subject_type: string;
  subject_id: string;
  input_sha256?: string;
  facts_sha256?: string;
  decision_status: string;
  live_model: { enabled: boolean; status: string; message: string };
  on_chain_facts: {
    provider_host?: string;
    fetched_at?: number;
    confirmed?: boolean;
    block_height?: number;
    fee_sats?: number;
    size_bytes?: number;
    in_count?: number;
    out_count?: number;
    tx_count?: number;
    funded_txo_sum_sats?: number;
    spent_txo_sum_sats?: number;
    truncated?: boolean;
    edges?: { source: string; target: string; amount: number; tx_id?: string }[];
  };
  pattern_statuses: PatternStatusItem[];
  public_source_matches: {
    list_id: string;
    publisher: string;
    date_retrieved: string;
    licence: string;
    file_hash: string;
    display_text: string;
  }[];
  non_claims: string[];
}

async function sha256Hex(text: string): Promise<string> {
  if (typeof window === "undefined" || !window.crypto?.subtle) return "unavailable";
  const buf = await window.crypto.subtle.digest("SHA-256", new TextEncoder().encode(text));
  return Array.from(new Uint8Array(buf))
    .map((b) => b.toString(16).padStart(2, "0"))
    .join("");
}

export function LiveCheckTab() {
  const [status, setStatus] = useState<LiveStatus | null>(null);
  const [chain, setChain] = useState<"BTC" | "ETH">("BTC");
  const [subjectType, setSubjectType] = useState<"address" | "transaction">("address");
  const [subjectId, setSubjectId] = useState<string>("");
  const [liveHash, setLiveHash] = useState<string>("");
  const [viewMode, setViewMode] = useState<"gui" | "json" | "both">("both");
  const [result, setResult] = useState<LiveCheckResult | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    fetch(apiUrl("/v1/public/live/status"))
      .then((r) => {
        if (!r.ok) throw new Error(`HTTP ${r.status}`);
        return r.json();
      })
      .then((d) => setStatus(d as LiveStatus))
      .catch((err) => {
        setStatus(null);
        setError(formatApiError(err, "Live status check"));
      });
  }, []);

  useEffect(() => {
    const trimmed = subjectId.trim();
    if (!trimmed) {
      setLiveHash("");
      return;
    }
    if (/^[0-9a-fA-F]{64}$/.test(trimmed)) {
      setSubjectType("transaction");
    } else if (/^(1|3|bc1)[a-zA-HJ-NP-Z0-9]{20,}$/.test(trimmed)) {
      setSubjectType("address");
    }
    let active = true;
    void sha256Hex(`${chain}:${subjectType}:${trimmed}`).then((h) => {
      if (active) setLiveHash(h);
    });
    return () => {
      active = false;
    };
  }, [chain, subjectType, subjectId]);

  async function runCheck() {
    setLoading(true);
    setError(null);
    setResult(null);
    try {
      const res = await fetchWithRetry("/v1/public/live/check", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ blockchain: chain, subject_type: subjectType, subject_id: subjectId.trim() }),
      });
      const data = await res.json();
      if (!res.ok) {
        setError(data.message ?? data.error_code ?? "Live check failed");
      } else {
        setResult(data as LiveCheckResult);
      }
    } catch (err) {
      setError(formatApiError(err, "Live check"));
    } finally {
      setLoading(false);
    }
  }

  function downloadJson() {
    if (!result) return;
    const blob = new Blob([JSON.stringify(result, null, 2)], { type: "application/json;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `chainguard_live_${result.subject_id.slice(0, 12)}.json`;
    a.click();
    URL.revokeObjectURL(url);
  }

  const trimmed = subjectId.trim();
  const formatHint = !trimmed
    ? "Enter a Bitcoin address (1..., 3..., bc1...) or 64-hex transaction ID."
    : chain !== "BTC"
      ? "Unsupported chain: only Bitcoin (BTC) is validated."
      : subjectType === "transaction" && !/^[0-9a-fA-F]{64}$/.test(trimmed)
        ? "Transaction ID must be 64 hexadecimal characters."
        : subjectType === "address" && !/^(1|3|bc1)[a-zA-HJ-NP-Z0-9]{20,}$/.test(trimmed)
          ? "Address does not match standard Bitcoin Base58/Bech32 format."
          : "Valid format ready for real-time lookup.";

  return (
    <div style={{ display: "grid", gap: 16 }}>
      <div className="banner banner-warn">
        <strong>Live Model Status:</strong>{" "}
        {status?.live_model.message ??
          "Experimental live model: not enabled: no validated model for current chain data"}
      </div>

      {status && !status.provider.configured ? (
        <div className="card">
          <h3 style={{ margin: "0 0 6px", fontSize: "1rem" }}>Live On-Chain Check Not Configured</h3>
          <p className="muted" style={{ margin: 0 }}>
            No Esplora-compatible provider URL (<span className="mono">CHAINGUARD_ESPLORA_URL</span>) is configured on this server. Live on-chain queries are disabled.
          </p>
        </div>
      ) : (
        <div className="card" style={{ display: "grid", gap: 12 }}>
          <div style={{ display: "flex", gap: 12, flexWrap: "wrap", alignItems: "end" }}>
            <div>
              <label htmlFor="live-chain" style={{ display: "block", fontSize: "0.82rem", fontWeight: 600 }}>Chain</label>
              <select
                id="live-chain"
                value={chain}
                onChange={(e) => setChain(e.target.value as "BTC" | "ETH")}
                style={{ padding: "6px 10px", borderRadius: 6, border: "1px solid var(--glass-border)", background: "var(--glass-alt)", color: "var(--fg)" }}
              >
                <option value="BTC">Bitcoin (BTC)</option>
                <option value="ETH">Ethereum (Unsupported)</option>
              </select>
            </div>
            <div>
              <label htmlFor="live-type" style={{ display: "block", fontSize: "0.82rem", fontWeight: 600 }}>Type</label>
              <select
                id="live-type"
                value={subjectType}
                onChange={(e) => setSubjectType(e.target.value as "address" | "transaction")}
                style={{ padding: "6px 10px", borderRadius: 6, border: "1px solid var(--glass-border)", background: "var(--glass-alt)", color: "var(--fg)" }}
              >
                <option value="address">Address</option>
                <option value="transaction">Transaction (txid)</option>
              </select>
            </div>
            <div style={{ flex: "1 1 260px" }}>
              <label htmlFor="live-id" style={{ display: "block", fontSize: "0.82rem", fontWeight: 600 }}>Identifier</label>
              <input
                id="live-id"
                type="text"
                value={subjectId}
                onChange={(e) => setSubjectId(e.target.value)}
                placeholder="Bitcoin address or 64-hex txid"
                style={{ padding: "6px 10px", borderRadius: 6, border: "1px solid var(--glass-border)", background: "var(--glass-alt)", color: "var(--fg)", width: "100%" }}
              />
            </div>
            <button type="button" className="btn btn-primary" disabled={loading || !trimmed} onClick={runCheck}>
              {loading ? "Checking..." : "Run Live Check"}
            </button>
          </div>

          <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
            <button
              type="button"
              className="btn btn-sm"
              onClick={() => {
                setChain("BTC");
                setSubjectType("address");
                setSubjectId("1A1zP1eP5QGefi2DMPTfTL5SLmv7DivfNa");
              }}
            >
              Sample Legacy Address
            </button>
            <button
              type="button"
              className="btn btn-sm"
              onClick={() => {
                setChain("BTC");
                setSubjectType("address");
                setSubjectId("bc1qxy2kgdygjrsqtzq2n0yrf2493p83kkfjhx0wlh");
              }}
            >
              Sample Bech32 Address
            </button>
            <button
              type="button"
              className="btn btn-sm"
              onClick={() => {
                setChain("BTC");
                setSubjectType("transaction");
                setSubjectId("4a5e1e4baab89f3a32518a88c31bc87f618f76673e2cc77ab2127b7afdeda33b");
              }}
            >
              Sample Genesis Txid
            </button>
            <button
              type="button"
              className="btn btn-sm"
              onClick={() => {
                setChain("BTC");
                setSubjectType("transaction");
                setSubjectId("a1075db55d416d3ca199f55b6084e2115b9345e16c5cf302fc80e9d5fbf5d48d");
              }}
            >
              Sample Pizza Txid
            </button>
          </div>

          <div style={{ display: "flex", flexWrap: "wrap", gap: 12, fontSize: "0.8rem" }} className="muted">
            <span><strong>Real-Time Check:</strong> {formatHint}</span>
            {liveHash && (
              <span>
                <strong>Input SHA-256:</strong> <span className="mono">{liveHash.slice(0, 24)}…</span>
              </span>
            )}
          </div>

          <p className="muted" style={{ margin: 0, fontSize: "0.8rem" }}>
            Provider: {status?.provider.provider_host ?? "Esplora"} · Ephemeral · Results are not publicly shareable by link.
          </p>
        </div>
      )}

      {error && <div className="banner banner-warn" role="alert">{error}</div>}

      {result && (
        <div style={{ display: "grid", gap: 16 }} className="tab-panel-enter">
          <div className="card" style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 10 }}>
            <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
              {(["both", "gui", "json"] as const).map((m) => (
                <button
                  key={m}
                  type="button"
                  className={`btn btn-sm ${viewMode === m ? "btn-primary" : ""}`}
                  onClick={() => setViewMode(m)}
                >
                  {m === "both" ? "GUI + JSON" : m === "gui" ? "GUI Report" : "JSON Report"}
                </button>
              ))}
            </div>
            <button type="button" className="btn btn-sm" onClick={downloadJson}>
              Download JSON Report
            </button>
          </div>

          {viewMode !== "json" && (
            <div style={{ display: "grid", gap: 16 }}>
              <div className="card">
                <div style={{ display: "flex", justifyContent: "space-between", flexWrap: "wrap", gap: 8, marginBottom: 12 }}>
                  <div>
                    <div className="muted mono" style={{ fontSize: "0.76rem" }}>
                      {result.report_schema ?? "live_check_v1"} · Provider: {result.on_chain_facts.provider_host ?? "Esplora"}
                    </div>
                    <h3 style={{ margin: "4px 0 0", fontSize: "1.08rem" }}>
                      Live On-Chain Report: <span className="mono">{result.subject_id}</span>
                    </h3>
                  </div>
                  <span className="badge badge-muted">Status: {result.decision_status}</span>
                </div>

                <div className="grid-3">
                  <div className="card" style={{ background: "var(--glass-alt)" }}>
                    <div className="muted" style={{ fontSize: "0.75rem" }}>Input SHA-256</div>
                    <div className="mono" style={{ fontSize: "0.78rem", wordBreak: "break-all" }}>
                      {result.input_sha256 ?? "N/A"}
                    </div>
                  </div>
                  <div className="card" style={{ background: "var(--glass-alt)" }}>
                    <div className="muted" style={{ fontSize: "0.75rem" }}>On-Chain Facts SHA-256</div>
                    <div className="mono" style={{ fontSize: "0.78rem", wordBreak: "break-all" }}>
                      {result.facts_sha256 ?? "N/A"}
                    </div>
                  </div>
                  <div className="card" style={{ background: "var(--glass-alt)" }}>
                    <div className="muted" style={{ fontSize: "0.75rem" }}>Summary</div>
                    <div className="mono" style={{ fontSize: "0.85rem" }}>
                      {result.subject_type === "transaction"
                        ? `in=${result.on_chain_facts.in_count ?? 0}, out=${result.on_chain_facts.out_count ?? 0}, fee=${result.on_chain_facts.fee_sats ?? 0} sats`
                        : `txs=${result.on_chain_facts.tx_count ?? 0}, funded=${((result.on_chain_facts.funded_txo_sum_sats ?? 0) / 1e8).toFixed(6)} BTC`}
                    </div>
                  </div>
                </div>
              </div>

              {result.on_chain_facts.edges && result.on_chain_facts.edges.length > 0 && (
                <InteractiveGraphView
                  title={`Live On-Chain Flow Visual (${result.on_chain_facts.edges.length} edges${result.on_chain_facts.truncated ? ", truncated" : ""})`}
                  nodes={Array.from(
                    new Set(result.on_chain_facts.edges.flatMap((e) => [e.source, e.target]))
                  ).map((id) => ({
                    id,
                    isCenter: id === result.subject_id || id === result.subject_id.slice(0, 12),
                  }))}
                  edges={result.on_chain_facts.edges}
                />
              )}

              <div className="card">
                <h3 style={{ margin: "0 0 8px", fontSize: "1rem" }}>Public Source Matches (Exact-Match Only)</h3>
                {result.public_source_matches.length === 0 ? (
                  <p className="muted" style={{ margin: 0 }}>No matches in imported public lists (or no lists imported).</p>
                ) : (
                  <ul style={{ margin: 0, paddingLeft: 18 }}>
                    {result.public_source_matches.map((m) => (
                      <li key={m.list_id}>
                        {m.display_text} <span className="muted">(Publisher: {m.publisher}, Licence: {m.licence}, Hash: <span className="mono">{m.file_hash.slice(0, 12)}…</span>)</span>
                      </li>
                    ))}
                  </ul>
                )}
              </div>

              <div className="grid-2">
                {result.pattern_statuses.map((p) => (
                  <div key={p.detector_name} className="card">
                    <div style={{ display: "flex", justifyContent: "space-between", gap: 8, flexWrap: "wrap" }}>
                      <strong className="mono">{p.detector_name}</strong>
                      <span className={`badge ${p.pattern_status === "matched" ? "badge-warn" : "badge-muted"}`}>
                        {p.pattern_status}
                      </span>
                    </div>
                    <p style={{ margin: "6px 0", fontSize: "0.85rem" }}>{p.note}</p>
                    <div className="muted" style={{ fontSize: "0.78rem" }}>
                      Validation: {p.validation_status} · {p.coinjoin_caution}
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}

          {viewMode !== "gui" && (
            <div className="card">
              <h3 style={{ margin: "0 0 8px", fontSize: "1rem" }}>Raw JSON Report</h3>
              <pre className="mono" style={{ margin: 0, overflowX: "auto", fontSize: "0.8rem", maxHeight: 420 }}>
                {JSON.stringify(result, null, 2)}
              </pre>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
