import { useEffect, useState } from "react";

interface LiveStatus {
  provider: { configured: boolean; provider_host?: string; circuit_open?: boolean };
  live_model: { enabled: boolean; status: string; message: string };
}

interface LiveCheckResult {
  subject_type: string;
  subject_id: string;
  decision_status: string;
  live_model: { enabled: boolean; status: string; message: string };
  on_chain_facts: Record<string, unknown>;
  pattern_statuses: {
    detector_name: string;
    pattern_status: string;
    note: string;
    validation_status: string;
  }[];
  public_source_matches: {
    list_id: string;
    publisher: string;
    date_retrieved: string;
    licence: string;
    display_text: string;
  }[];
  non_claims: string[];
}

export function LiveCheckTab() {
  const [status, setStatus] = useState<LiveStatus | null>(null);
  const [chain, setChain] = useState<"BTC" | "ETH">("BTC");
  const [subjectType, setSubjectType] = useState<"address" | "transaction">("address");
  const [subjectId, setSubjectId] = useState<string>("");
  const [result, setResult] = useState<LiveCheckResult | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    fetch("/v1/public/live/status")
      .then((r) => r.json())
      .then((d) => setStatus(d as LiveStatus))
      .catch(() => setStatus(null));
  }, []);

  async function runCheck() {
    setLoading(true);
    setError(null);
    setResult(null);
    try {
      const res = await fetch("/v1/public/live/check", {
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
      setError(String(err));
    } finally {
      setLoading(false);
    }
  }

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
                style={{ padding: "6px 10px", borderRadius: 6, border: "1px solid var(--border)", background: "var(--surface-alt)", color: "var(--fg)" }}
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
                style={{ padding: "6px 10px", borderRadius: 6, border: "1px solid var(--border)", background: "var(--surface-alt)", color: "var(--fg)" }}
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
                style={{ padding: "6px 10px", borderRadius: 6, border: "1px solid var(--border)", background: "var(--surface-alt)", color: "var(--fg)", width: "100%" }}
              />
            </div>
            <button type="button" className="btn btn-primary" disabled={loading || !subjectId.trim()} onClick={runCheck}>
              {loading ? "Checking..." : "Run Live Check"}
            </button>
          </div>
          <p className="muted" style={{ margin: 0, fontSize: "0.8rem" }}>
            Queries are sent to the configured provider ({status?.provider.provider_host ?? "Esplora"}). Results are ephemeral and not publicly shareable by link.
          </p>
        </div>
      )}

      {error && <div className="banner banner-warn" role="alert">{error}</div>}

      {result && (
        <div style={{ display: "grid", gap: 16 }}>
          <div className="card">
            <h3 style={{ margin: "0 0 8px", fontSize: "1rem" }}>
              On-Chain Facts ({result.subject_type}: <span className="mono">{result.subject_id}</span>)
            </h3>
            <pre className="mono" style={{ margin: 0, overflowX: "auto", fontSize: "0.8rem" }}>
              {JSON.stringify(result.on_chain_facts, null, 2)}
            </pre>
          </div>

          <div className="card">
            <h3 style={{ margin: "0 0 8px", fontSize: "1rem" }}>Public Source Matches (Exact-Match Only)</h3>
            {result.public_source_matches.length === 0 ? (
              <p className="muted" style={{ margin: 0 }}>No matches in imported public lists (or no lists imported).</p>
            ) : (
              <ul style={{ margin: 0, paddingLeft: 18 }}>
                {result.public_source_matches.map((m) => (
                  <li key={m.list_id}>
                    {m.display_text} <span className="muted">(Publisher: {m.publisher}, Licence: {m.licence})</span>
                  </li>
                ))}
              </ul>
            )}
          </div>

          <div className="card">
            <h3 style={{ margin: "0 0 8px", fontSize: "1rem" }}>Pattern Statuses (Heuristics)</h3>
            <ul style={{ margin: 0, paddingLeft: 18 }}>
              {result.pattern_statuses.map((p) => (
                <li key={p.detector_name}>
                  <span className="mono">{p.detector_name}</span>: <strong>{p.pattern_status}</strong> — {p.note} ({p.validation_status})
                </li>
              ))}
            </ul>
          </div>
        </div>
      )}
    </div>
  );
}
