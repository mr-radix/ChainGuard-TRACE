import { SITE_COPY } from "../../content/copy";

export function MethodologyTab() {
  return (
    <div style={{ display: "grid", gap: 16 }}>
      <div className="card">
        <h3 style={{ margin: "0 0 8px", fontSize: "1.05rem" }}>Research Protocol & Known Limitations</h3>
        <ul style={{ margin: 0, paddingLeft: 18 }}>
          {SITE_COPY.limitations.map((lim) => (
            <li key={lim} style={{ marginBottom: 6 }}>{lim}</li>
          ))}
        </ul>
      </div>

      <div className="card">
        <h3 style={{ margin: "0 0 8px", fontSize: "1.05rem" }}>Reproducibility & Governance</h3>
        <p className="muted" style={{ margin: "0 0 8px" }}>
          All reported metrics are reconciled against clean-HEAD manifests (<span className="mono">dirty: false</span>) and <span className="mono">docs/CLAIMS.md</span>.
        </p>
        <ul style={{ margin: 0, paddingLeft: 18, fontSize: "0.88rem" }}>
          <li><span className="mono">PROTOCOL.md</span> — Pre-registered hypotheses H1–H6, splits, and Amendments A1–A8.</li>
          <li><span className="mono">docs/CLAIMS.md</span> — Locked claims register (<span className="mono">v0.1.1-trace</span>).</li>
          <li><span className="mono">docs/MODEL_CARD_elliptic_trace.md</span> — Quantitative results & known failure modes.</li>
          <li><span className="mono">docs/LIVE_MODEL_FEASIBILITY.md</span> — Track L0 spike & Path B deferral (<span className="mono">Decision D-25</span>).</li>
        </ul>
      </div>

      <div className="card">
        <h3 style={{ margin: "0 0 8px", fontSize: "1.05rem" }}>Privacy, Legal & Takedown (DRAFT)</h3>
        <p className="muted" style={{ margin: "0 0 8px" }}>{SITE_COPY.legal.privacySummary}</p>
        <p className="muted" style={{ margin: 0 }}>{SITE_COPY.legal.takedownContact}</p>
      </div>
    </div>
  );
}
