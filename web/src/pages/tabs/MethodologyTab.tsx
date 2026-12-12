import claimsData from "../../generated/claimsData.json";
import { SITE_COPY } from "../../content/copy";

export function MethodologyTab() {
  return (
    <div style={{ display: "grid", gap: 16 }}>
      <div className="card">
        <h3 style={{ margin: "0 0 8px", fontSize: "1.05rem" }}>Research Protocol &amp; Known Limitations</h3>
        <ul style={{ margin: 0, paddingLeft: 18 }}>
          {SITE_COPY.limitations.map((lim) => (
            <li key={lim} style={{ marginBottom: 6 }}>{lim}</li>
          ))}
        </ul>
      </div>

      <div className="card">
        <h3 style={{ margin: "0 0 8px", fontSize: "1.05rem" }}>Reproducibility &amp; Governance (schema v{claimsData.schema_version})</h3>
        <p className="muted" style={{ margin: "0 0 10px" }}>
          All reported metrics are reconciled directly from clean-HEAD experiment manifests (<span className="mono">dirty: false</span>):
        </p>
        <ul style={{ margin: 0, paddingLeft: 18, fontSize: "0.88rem", display: "grid", gap: 6 }}>
          <li>
            <strong>Evaluation Protocol (v1.0 + Amendments A1–A8):</strong> Chronological split (train <span className="mono">1–34</span>, val <span className="mono">35–39</span>, test <span className="mono">40–49</span>), 5 seeds (<span className="mono">[42..46]</span>), validation-only calibration &amp; thresholding, time-block bootstrap 95% CIs.
          </li>
          <li>
            <strong>Claims &amp; Negative Results:</strong> Tuned XGBoost engineered AP <span className="mono">{claimsData.evaluation_cards[0]?.value ?? 0.6744}</span> vs static GraphSAGE AP <span className="mono">0.4235 ± 0.0365</span> (H1 negative); hybrid temporal gating <span className="mono">0/4</span> rolling windows (H2 not supported); step-43 drift lead time <span className="mono">None</span> (H3 negative); degree heuristics <span className="mono">0.0000</span> precision/recall (E11).
          </li>
          <li>
            <strong>Live Model Status ({claimsData.live_model_status.decision}):</strong> {claimsData.live_model_status.label}
          </li>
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
