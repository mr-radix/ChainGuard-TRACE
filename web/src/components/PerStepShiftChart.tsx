import { useState } from "react";

export interface StepPoint {
  step: number;
  ap: number | null;
  f1: number | null;
  base_rate: number | null;
  sample_count: number;
  drift_score: number | null;
  score_psi: number | null;
}

interface Props {
  series: StepPoint[];
}

export function PerStepShiftChart({ series }: Props) {
  const [showTable, setShowTable] = useState(false);
  const [selectedStep, setSelectedStep] = useState<number>(43);

  const w = 680;
  const h = 240;
  const padL = 48;
  const padR = 20;
  const padT = 24;
  const padB = 34;
  const innerW = w - padL - padR;
  const innerH = h - padT - padB;

  const xForIdx = (i: number) =>
    padL + (series.length > 1 ? (i / (series.length - 1)) * innerW : innerW / 2);
  const yForVal = (v: number) => padT + (1 - Math.max(0, Math.min(1, v))) * innerH;

  const apPath = series
    .map((pt, i) => `${i === 0 ? "M" : "L"} ${xForIdx(i).toFixed(1)} ${yForVal(pt.ap ?? 0).toFixed(1)}`)
    .join(" ");

  const step43Idx = series.findIndex((s) => s.step === 43);
  const step43X = step43Idx >= 0 ? xForIdx(step43Idx) : null;
  const activePt = series.find((s) => s.step === selectedStep) ?? series[0];

  return (
    <div className="card">
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 8 }}>
        <div>
          <h3 style={{ margin: 0, fontSize: "1rem" }}>
            Per-Step XGBoost Average Precision (Test Steps 40–49)
          </h3>
          <p className="muted" style={{ margin: "4px 0 0", fontSize: "0.82rem" }}>
            Pre-shift (40–42) AP 0.8870 collapses to 0.0387 post-shift (43–49). Hover or click any step node to inspect.
          </p>
        </div>
        <button
          type="button"
          className="btn btn-sm no-print"
          onClick={() => setShowTable((v) => !v)}
          aria-expanded={showTable}
        >
          {showTable ? "Show Chart" : "Show Data Table"}
        </button>
      </div>

      {activePt && !showTable && (
        <div
          className="banner banner-info"
          style={{ marginTop: 12, display: "flex", flexWrap: "wrap", gap: 16, fontSize: "0.82rem" }}
          aria-live="polite"
        >
          <span><strong>Step {activePt.step}</strong>{activePt.step >= 43 ? " (Post-Shift)" : " (Pre-Shift)"}</span>
          <span className="mono">AP: {activePt.ap?.toFixed(4) ?? "N/A"}</span>
          <span className="mono">F1: {activePt.f1?.toFixed(4) ?? "N/A"}</span>
          <span className="mono">Base Rate: {activePt.base_rate?.toFixed(4) ?? "N/A"}</span>
          <span className="mono">Feature Drift: {activePt.drift_score?.toFixed(4) ?? "N/A"}</span>
          <span className="mono">Score PSI: {activePt.score_psi?.toFixed(4) ?? "N/A"}</span>
        </div>
      )}

      {!showTable ? (
        <div style={{ marginTop: 14, overflowX: "auto" }}>
          <svg
            viewBox={`0 0 ${w} ${h}`}
            role="img"
            aria-label="Interactive line chart of XGBoost Average Precision across Elliptic test steps 40 to 49 showing collapse at step 43"
            style={{ width: "100%", maxWidth: 680, height: "auto", display: "block" }}
          >
            {[0, 0.25, 0.5, 0.75, 1.0].map((tick) => {
              const y = yForVal(tick);
              return (
                <g key={tick}>
                  <line x1={padL} y1={y} x2={w - padR} y2={y} stroke="var(--glass-border)" strokeDasharray="3 3" />
                  <text x={padL - 8} y={y + 4} textAnchor="end" fontSize="11" fill="var(--fg-muted)">
                    {tick.toFixed(2)}
                  </text>
                </g>
              );
            })}

            {step43X !== null && (
              <g>
                <line
                  x1={step43X}
                  y1={padT}
                  x2={step43X}
                  y2={h - padB}
                  stroke="var(--danger)"
                  strokeWidth="2"
                  strokeDasharray="5 4"
                />
                <text x={step43X + 6} y={padT + 14} fontSize="11" fontWeight="700" fill="var(--danger)">
                  Step 43 shift
                </text>
              </g>
            )}

            <path d={apPath} fill="none" stroke="var(--accent-strong)" strokeWidth="3" />

            {series.map((pt, i) => {
              const x = xForIdx(i);
              const y = yForVal(pt.ap ?? 0);
              const isSelected = pt.step === selectedStep;
              return (
                <g
                  key={pt.step}
                  style={{ cursor: "pointer" }}
                  onMouseEnter={() => setSelectedStep(pt.step)}
                  onClick={() => setSelectedStep(pt.step)}
                >
                  {isSelected && (
                    <circle cx={x} cy={y} r="10" fill="none" stroke="var(--accent-strong)" strokeWidth="2" opacity="0.65" />
                  )}
                  <circle cx={x} cy={y} r={isSelected ? 6.5 : 5} fill={pt.step >= 43 ? "var(--danger)" : "var(--accent-strong)"} />
                  <text x={x} y={h - 10} textAnchor="middle" fontSize="11" fontWeight={isSelected ? 700 : 400} fill="var(--fg-muted)">
                    {pt.step}
                  </text>
                </g>
              );
            })}
          </svg>
        </div>
      ) : (
        <div style={{ marginTop: 14, overflowX: "auto" }}>
          <table>
            <caption className="muted" style={{ textAlign: "left", marginBottom: 6 }}>
              Per-step XGBoost metrics and drift scores (Elliptic test steps 40–49)
            </caption>
            <thead>
              <tr>
                <th>Step</th>
                <th>AP</th>
                <th>F1</th>
                <th>Base Rate</th>
                <th>Samples</th>
                <th>Feature Drift</th>
                <th>Score PSI</th>
              </tr>
            </thead>
            <tbody>
              {series.map((pt) => (
                <tr key={pt.step}>
                  <td className="mono">{pt.step}{pt.step === 43 ? " (shift)" : ""}</td>
                  <td className="mono">{pt.ap?.toFixed(4) ?? "N/A"}</td>
                  <td className="mono">{pt.f1?.toFixed(4) ?? "N/A"}</td>
                  <td className="mono">{pt.base_rate?.toFixed(4) ?? "N/A"}</td>
                  <td className="mono">{pt.sample_count}</td>
                  <td className="mono">{pt.drift_score?.toFixed(4) ?? "N/A"}</td>
                  <td className="mono">{pt.score_psi?.toFixed(4) ?? "N/A"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
