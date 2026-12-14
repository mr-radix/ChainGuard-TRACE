import { useState } from "react";
import { apiUrl } from "../../lib/api";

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
];

export function ApiSandboxTab() {
  const [selected, setSelected] = useState(0);
  const [response, setResponse] = useState<string>("");
  const [loading, setLoading] = useState(false);

  const ex = EXAMPLES[selected];

  async function runRequest() {
    setLoading(true);
    setResponse("");
    const targetUrl = apiUrl(ex.path);
    const reqInit: RequestInit = {
      method: ex.method,
      headers: ex.method === "POST" ? { "Content-Type": "application/json" } : undefined,
      body: ex.method === "POST" ? ex.body : undefined,
    };

    try {
      let res: Response;
      try {
        res = await fetch(targetUrl, reqInit);
      } catch {
        // Retry once after 2s in case a free-tier backend is waking from idle
        await new Promise((r) => setTimeout(r, 2000));
        res = await fetch(targetUrl, reqInit);
      }
      const text = await res.text();
      try {
        setResponse(`HTTP ${res.status}\n${JSON.stringify(JSON.parse(text), null, 2)}`);
      } catch {
        setResponse(`HTTP ${res.status}\n${text}`);
      }
    } catch (err) {
      setResponse(`Request failed (${targetUrl}): ${String(err)}\nIf the Render backend is waking from idle, wait ~20 seconds and click Send Request again.`);
    } finally {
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
          <button type="button" className="btn btn-primary btn-sm" disabled={loading} onClick={runRequest}>
            {loading ? "Sending..." : "Send Request"}
          </button>
        </div>
      </div>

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
