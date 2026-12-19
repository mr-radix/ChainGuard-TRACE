import { useState } from "react";
import { apiUrl, fetchWithRetry, formatApiError } from "../../lib/api";

const EXAMPLES = [
  {
    name: "Health Check",
    method: "GET",
    path: "/health",
    body: "",
  },
  {
    name: "Browse Benchmark Index (Step 40)",
    method: "GET",
    path: "/v1/public/benchmark/browse?step=40",
    body: "",
  },
  {
    name: "Run Heuristics (SYNTHETIC Peel)",
    method: "POST",
    path: "/v1/public/heuristics",
    body: JSON.stringify({
      source_node: "syn-A",
      taint_policy: "haircut",
      edges: [
        { source: "syn-A", target: "syn-B", amount: 10.0, timestamp: 1 },
        { source: "syn-B", target: "syn-C", amount: 9.4, timestamp: 2 },
        { source: "syn-C", target: "syn-D", amount: 8.8, timestamp: 3 },
        { source: "syn-D", target: "syn-E", amount: 8.2, timestamp: 4 },
      ],
    }, null, 2),
  },
  {
    name: "Live Status (Provider & Live Model Gate)",
    method: "GET",
    path: "/v1/public/live/status",
    body: "",
  },
  {
    name: "Row Schema Template (165 Cols)",
    method: "GET",
    path: "/v1/public/score/rows/template",
    body: "",
  },
  {
    name: "GraphSAGE 4-Node Template",
    method: "GET",
    path: "/v1/public/graph/template",
    body: "",
  },
];

export function ApiSandboxTab() {
  const [selected, setSelected] = useState(0);
  const [response, setResponse] = useState<string>("");
  const [statusMsg, setStatusMsg] = useState<string>("");
  const [loading, setLoading] = useState(false);

  const ex = EXAMPLES[selected];

  async function runRequest() {
    setLoading(true);
    setResponse("");
    setStatusMsg("Sending request to backend...");
    const targetUrl = apiUrl(ex.path);
    const reqInit: RequestInit = {
      method: ex.method,
      headers: ex.method === "POST" ? { "Content-Type": "application/json" } : undefined,
      body: ex.method === "POST" ? ex.body : undefined,
    };

    try {
      const res = await fetchWithRetry(ex.path, reqInit, {
        retryDelaysMs: [3000, 6000, 10000],
        onRetry: (attempt, total, status) => {
          setStatusMsg(
            status
              ? `Backend returned HTTP ${status} (waking from idle) — retrying (${attempt}/${total})...`
              : `Backend may be waking from idle — retrying (${attempt}/${total})...`,
          );
        },
      });

      const text = await res.text();
      try {
        setResponse(`HTTP ${res.status}\n${JSON.stringify(JSON.parse(text), null, 2)}`);
      } catch {
        setResponse(`HTTP ${res.status}\n${text}`);
      }
    } catch (err) {
      setResponse(formatApiError(err, `Request (${targetUrl})`));
    } finally {
      setStatusMsg("");
      setLoading(false);
    }
  }

  return (
    <div style={{ display: "grid", gap: 16 }}>
      <div className="banner banner-info">
        <strong>API Sandbox:</strong> Execute live requests against the rate-limited anonymous endpoints (ephemeral, zero query logging). Signed-in users can create revocable <span className="mono">cg_*</span> keys in the Account tab.
      </div>

      <div className="card" style={{ display: "grid", gap: 10 }}>
        <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
          {EXAMPLES.map((item, idx) => (
            <button key={item.name} type="button" className={`btn btn-sm ${selected === idx ? "btn-primary" : ""}`} onClick={() => setSelected(idx)}>
              {item.name}
            </button>
          ))}
        </div>

        <div className="mono" style={{ fontSize: "0.86rem", padding: 8, borderRadius: 6, background: "var(--glass-alt)" }}>
          {ex.method} {ex.path}
        </div>

        {ex.body && (
          <pre className="mono" style={{ margin: 0, padding: 10, borderRadius: 6, background: "var(--glass-alt)", fontSize: "0.8rem", overflowX: "auto" }}>
            {ex.body}
          </pre>
        )}

        <div>
          <button type="button" className="btn btn-primary btn-sm cg-loading-row" disabled={loading} onClick={runRequest}>
            {loading && <span className="cg-spinner" aria-hidden="true" />}
            <span>{loading ? "Sending..." : "Send Request"}</span>
          </button>
        </div>
      </div>

      {loading && statusMsg && (
        <div className="card" role="status" aria-live="polite">
          <div className="cg-loading-row muted" style={{ fontSize: "0.86rem" }}>
            <span className="cg-spinner cg-spinner-md" aria-hidden="true" />
            <span>{statusMsg}</span>
          </div>
        </div>
      )}

      {response && (
        <div className="card">
          <h3 style={{ margin: "0 0 8px", fontSize: "0.95rem" }}>Response</h3>
          <pre className="mono" style={{ margin: 0, overflowX: "auto", maxHeight: 380, fontSize: "0.8rem" }}>
            {response}
          </pre>
        </div>
      )}
    </div>
  );
}
