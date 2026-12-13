import { useState } from "react";
import claimsData from "../generated/claimsData.json";

interface StepPoint {
  step: number;
  ap: number;
  f1: number;
  base_rate: number;
  sample_count: number;
  drift_score: number;
  score_psi: number;
}

export function ModelComparisonChart() {
  const [showTable, setShowTable] = useState(false);
  const rows = [
    { label: "XGBoost (Engineered, E2)", ap: 0.6744, f1: 0.7078, role: "Primary Tabular" },
    { label: "Random Forest (Engineered, E2)", ap: 0.6644, f1: 0.7177, role: "Tabular Baseline" },
    { label: "Hybrid Gated (H2 Not Supported)", ap: 0.5248, f1: 0.5191, role: "Comparison" },
    { label: "GraphSAGE 2-Layer (H1 Negative)", ap: 0.4235, f1: 0.4441, role: "Comparison" },
    { label: "Fan-Out >= 10 Heuristic (E11)", ap: 0.0, f1: 0.0, role: "Negative Result" },
  ];
  const baseRate = 0.0569;
  const w = 680;
  const h = 230;
  const left = 225;
  const right = 58;
  const plotW = w - left - right;

  return (
    <div className="card">
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 8, marginBottom: 10 }}>
        <div>
          <h3 style={{ margin: 0, fontSize: "1rem" }}>Model Ladder Comparison (Elliptic Test 40–49, Base Rate 0.0569)</h3>
          <div className="muted" style={{ fontSize: "0.78rem" }}>
            5-seed Average Precision (AP) from clean-HEAD manifests; chronological split with feature-level leakage caveats (D-26).
          </div>
        </div>
        <button type="button" className="btn btn-sm" onClick={() => setShowTable((v) => !v)}>
          {showTable ? "Show Chart" : "Show Table"}
        </button>
      </div>

      {showTable ? (
        <div style={{ overflowX: "auto" }}>
          <table>
            <thead>
              <tr><th>Model</th><th>Role</th><th>AP</th><th>F1</th></tr>
            </thead>
            <tbody>
              {rows.map((r) => (
                <tr key={r.label}>
                  <td>{r.label}</td>
                  <td>{r.role}</td>
                  <td className="mono">{r.ap.toFixed(4)}</td>
                  <td className="mono">{r.f1.toFixed(4)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : (
        <div style={{ overflowX: "auto" }}>
          <svg viewBox={`0 0 ${w} ${h}`} style={{ width: "100%", height: "auto", display: "block" }} role="img" aria-label="Model comparison Average Precision bar chart">
            <line
              x1={left + baseRate * plotW}
              y1={16}
              x2={left + baseRate * plotW}
              y2={h - 28}
              stroke="var(--warn)"
              strokeDasharray="4 3"
              strokeWidth={1.5}
            />
            <text x={left + baseRate * plotW + 4} y={24} fill="var(--warn)" fontSize={10}>
              Base rate 0.0569
            </text>
            {rows.map((r, i) => {
              const y = 38 + i * 36;
              const barW = Math.max(2, r.ap * plotW);
              const color = i < 2 ? "var(--accent-strong)" : i < 4 ? "var(--muted)" : "var(--danger)";
              return (
                <g key={r.label}>
                  <text x={left - 8} y={y + 15} textAnchor="end" fill="var(--fg)" fontSize={11.5}>
                    {r.label}
                  </text>
                  <rect x={left} y={y} width={plotW} height={22} rx={4} fill="var(--glass-alt)" />
                  <rect x={left} y={y} width={barW} height={22} rx={4} fill={color} opacity={0.9} />
                  <text x={left + barW + 6} y={y + 15} fill="var(--fg)" fontSize={11} className="mono">
                    {r.ap.toFixed(4)}
                  </text>
                </g>
              );
            })}
          </svg>
        </div>
      )}
    </div>
  );
}

export function DriftAndPsiChart() {
  const [showTable, setShowTable] = useState(false);
  const steps = claimsData.per_step_series as StepPoint[];
  const w = 680;
  const h = 210;
  const padL = 46;
  const padR = 20;
  const padT = 20;
  const padB = 34;
  const plotW = w - padL - padR;
  const plotH = h - padT - padB;
  const maxVal = Math.max(...steps.map((s) => Math.max(s.drift_score, s.score_psi)), 1);

  const xAt = (idx: number) => padL + (idx / Math.max(steps.length - 1, 1)) * plotW;
  const yAt = (v: number) => padT + plotH - (v / maxVal) * plotH;

  const driftPath = steps.map((s, i) => `${i === 0 ? "M" : "L"}${xAt(i).toFixed(1)},${yAt(s.drift_score).toFixed(1)}`).join(" ");
  const psiPath = steps.map((s, i) => `${i === 0 ? "M" : "L"}${xAt(i).toFixed(1)},${yAt(s.score_psi).toFixed(1)}`).join(" ");
  const step43Idx = steps.findIndex((s) => s.step === 43);

  return (
    <div className="card">
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 8, marginBottom: 10 }}>
        <div>
          <h3 style={{ margin: 0, fontSize: "1rem" }}>Feature Drift vs Score PSI Across Steps 40–49 (H3 Negative)</h3>
          <div className="muted" style={{ fontSize: "0.78rem" }}>
            Unsupervised feature-mean drift did not fire before step 43 (first_alert_step = None); score PSI crossed alert threshold at step 43.
          </div>
        </div>
        <button type="button" className="btn btn-sm" onClick={() => setShowTable((v) => !v)}>
          {showTable ? "Show Chart" : "Show Table"}
        </button>
      </div>

      {showTable ? (
        <div style={{ overflowX: "auto" }}>
          <table>
            <thead>
              <tr><th>Step</th><th>Feature Drift</th><th>Score PSI</th><th>XGBoost AP</th></tr>
            </thead>
            <tbody>
              {steps.map((s) => (
                <tr key={s.step}>
                  <td className="mono">{s.step}</td>
                  <td className="mono">{s.drift_score.toFixed(4)}</td>
                  <td className="mono">{s.score_psi.toFixed(4)}</td>
                  <td className="mono">{s.ap.toFixed(4)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : (
        <div style={{ overflowX: "auto" }}>
          <svg viewBox={`0 0 ${w} ${h}`} style={{ width: "100%", height: "auto", display: "block" }} role="img" aria-label="Feature drift and Score PSI trace across steps 40 to 49">
            {step43Idx >= 0 && (
              <>
                <line x1={xAt(step43Idx)} y1={padT} x2={xAt(step43Idx)} y2={padT + plotH} stroke="var(--danger)" strokeDasharray="4 3" strokeWidth={1.5} />
                <text x={xAt(step43Idx) + 5} y={padT + 12} fill="var(--danger)" fontSize={10}>
                  Step 43 Shift
                </text>
              </>
            )}
            <path d={driftPath} fill="none" stroke="var(--accent-strong)" strokeWidth={2.2} />
            <path d={psiPath} fill="none" stroke="var(--warn)" strokeWidth={2.2} />
            {steps.map((s, i) => (
              <g key={s.step}>
                <circle cx={xAt(i)} cy={yAt(s.drift_score)} r={3.5} fill="var(--accent-strong)" />
                <circle cx={xAt(i)} cy={yAt(s.score_psi)} r={3.5} fill="var(--warn)" />
                <text x={xAt(i)} y={h - 10} textAnchor="middle" fill="var(--fg-muted)" fontSize={10.5} className="mono">
                  {s.step}
                </text>
              </g>
            ))}
            <text x={padL} y={14} fill="var(--accent-strong)" fontSize={10.5}>● Feature Drift</text>
            <text x={padL + 95} y={14} fill="var(--warn)" fontSize={10.5}>● Score PSI</text>
          </svg>
        </div>
      )}
    </div>
  );
}

export function MissingnessChart({ activeIdx }: { activeIdx: number }) {
  const levels = [
    { pct: "0% (Clean)", ap: claimsData.robustness_e15.clean_ap },
    { pct: "10% Missing", ap: 0.6042 },
    { pct: "30% Missing", ap: 0.3961 },
    { pct: "50% Missing", ap: claimsData.robustness_e15.missing_50pct_ap },
  ];
  const w = 640;
  const h = 155;
  const left = 115;
  const plotW = w - left - 65;

  return (
    <div style={{ overflowX: "auto", marginTop: 12 }}>
      <svg viewBox={`0 0 ${w} ${h}`} style={{ width: "100%", height: "auto", display: "block" }} role="img" aria-label="Missingness E15 AP degradation chart">
        {levels.map((lv, i) => {
          const y = 14 + i * 34;
          const bw = Math.max(4, lv.ap * plotW);
          const isActive = i === activeIdx;
          return (
            <g key={lv.pct}>
              <text x={left - 8} y={y + 15} textAnchor="end" fill={isActive ? "var(--fg)" : "var(--fg-muted)"} fontWeight={isActive ? 700 : 500} fontSize={11.5}>
                {lv.pct}
              </text>
              <rect x={left} y={y} width={plotW} height={22} rx={4} fill="var(--glass-alt)" />
              <rect x={left} y={y} width={bw} height={22} rx={4} fill={isActive ? "var(--warn)" : "var(--accent-strong)"} opacity={isActive ? 1 : 0.72} />
              <text x={left + bw + 6} y={y + 15} fill="var(--fg)" fontSize={11} className="mono">
                AP {lv.ap.toFixed(4)}
              </text>
            </g>
          );
        })}
      </svg>
    </div>
  );
}

export function CalibrationChart({ activeIdx }: { activeIdx: number }) {
  const methods = [
    { name: "Uncalibrated Raw", ece: 0.0479, brier: 0.0414 },
    { name: "Platt (Served)", ece: 0.0242, brier: 0.0265 },
    { name: "Isotonic", ece: 0.0183, brier: 0.0257 },
  ];
  const w = 640;
  const h = 135;
  const left = 135;
  const plotW = w - left - 120;
  const maxErr = 0.055;

  return (
    <div style={{ overflowX: "auto", marginTop: 12 }}>
      <svg viewBox={`0 0 ${w} ${h}`} style={{ width: "100%", height: "auto", display: "block" }} role="img" aria-label="Calibration ECE comparison chart">
        {methods.map((m, i) => {
          const y = 16 + i * 36;
          const bw = Math.max(4, (m.ece / maxErr) * plotW);
          const isActive = i === activeIdx;
          return (
            <g key={m.name}>
              <text x={left - 8} y={y + 15} textAnchor="end" fill={isActive ? "var(--fg)" : "var(--fg-muted)"} fontWeight={isActive ? 700 : 500} fontSize={11.5}>
                {m.name}
              </text>
              <rect x={left} y={y} width={plotW} height={22} rx={4} fill="var(--glass-alt)" />
              <rect x={left} y={y} width={bw} height={22} rx={4} fill={isActive ? "var(--accent-strong)" : "var(--muted)"} opacity={isActive ? 1 : 0.72} />
              <text x={left + bw + 6} y={y + 15} fill="var(--fg)" fontSize={11} className="mono">
                ECE {m.ece.toFixed(4)} · Brier {m.brier.toFixed(4)}
              </text>
            </g>
          );
        })}
      </svg>
    </div>
  );
}

export function DataAuditCharts() {
  const [showTable, setShowTable] = useState(false);
  const datasets = [
    { name: "Elliptic (203,769 txs)", illicit: 2.23, licit: 20.62, unknown: 77.15 },
    { name: "Elliptic++ Actors (1,268,260)", illicit: 2.26, licit: 26.72, unknown: 71.03 },
    { name: "BitcoinHeist (2,916,697)", illicit: 1.42, licit: 98.58, unknown: 0.0 },
  ];
  const beforeAfter = [
    { label: "E13 Actor XGB (Elliptic++)", before: 0.3358, after: 0.2693, note: "Median-impute leak fixed (preserve_nan)" },
    { label: "E2 LogReg (Native)", before: 0.2103, after: 0.2086, note: "Train-only scaling (7493c99)" },
  ];
  const w = 680;
  const h = 150;
  const left = 200;
  const plotW = w - left - 40;

  return (
    <div className="card">
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 8, marginBottom: 10 }}>
        <div>
          <h3 style={{ margin: 0, fontSize: "1rem" }}>Interactive Dataset Label Composition &amp; Before/After Preprocessing</h3>
          <div className="muted" style={{ fontSize: "0.78rem" }}>
            Audited from E0_DATA_AUDIT.md and clean-HEAD manifests (commits 849b901 / 7493c99).
          </div>
        </div>
        <button type="button" className="btn btn-sm" onClick={() => setShowTable((v) => !v)}>
          {showTable ? "Show Chart" : "Show Table"}
        </button>
      </div>

      {showTable ? (
        <div style={{ overflowX: "auto" }}>
          <table>
            <thead>
              <tr><th>Benchmark</th><th>Before</th><th>After (Clean-HEAD)</th><th>Root Cause</th></tr>
            </thead>
            <tbody>
              {beforeAfter.map((r) => (
                <tr key={r.label}>
                  <td>{r.label}</td>
                  <td className="mono">{r.before.toFixed(4)}</td>
                  <td className="mono">{r.after.toFixed(4)}</td>
                  <td>{r.note}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : (
        <div style={{ overflowX: "auto" }}>
          <svg viewBox={`0 0 ${w} ${h}`} style={{ width: "100%", height: "auto", display: "block" }} role="img" aria-label="Dataset label composition stacked bar chart">
            {datasets.map((d, i) => {
              const y = 18 + i * 38;
              const w1 = (d.illicit / 100) * plotW;
              const w2 = (d.licit / 100) * plotW;
              const w3 = (d.unknown / 100) * plotW;
              return (
                <g key={d.name}>
                  <text x={left - 8} y={y + 15} textAnchor="end" fill="var(--fg)" fontSize={11}>
                    {d.name}
                  </text>
                  <rect x={left} y={y} width={Math.max(3, w1)} height={22} fill="var(--danger)" />
                  <rect x={left + w1} y={y} width={w2} height={22} fill="var(--accent-strong)" />
                  <rect x={left + w1 + w2} y={y} width={w3} height={22} fill="var(--muted)" opacity={0.55} />
                  <text x={left + plotW + 6} y={y + 15} fill="var(--fg-muted)" fontSize={10} className="mono">
                    {d.unknown > 0 ? `${d.unknown.toFixed(0)}% unk` : "PU"}
                  </text>
                </g>
              );
            })}
            <text x={left} y={142} fill="var(--danger)" fontSize={10}>■ Illicit / Ransomware</text>
            <text x={left + 130} y={142} fill="var(--accent-strong)" fontSize={10}>■ Licit / White</text>
            <text x={left + 235} y={142} fill="var(--fg-muted)" fontSize={10}>■ Unknown (never treated as licit)</text>
          </svg>
        </div>
      )}
    </div>
  );
}
