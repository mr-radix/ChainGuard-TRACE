import { useState } from "react";
import claimsData from "../../generated/claimsData.json";
import { CalibrationChart, MissingnessChart } from "../../components/ManifestCharts";
import { PerStepShiftChart } from "../../components/PerStepShiftChart";

const MISSINGNESS_LEVELS = [
  { pct: "0% (Clean)", ap: claimsData.robustness_e15.clean_ap, note: "Baseline clean test set" },
  { pct: "10% Missing", ap: 0.6042, note: "Moderate degradation" },
  { pct: "30% Missing", ap: 0.3961, note: "Severe degradation" },
  { pct: "50% Missing", ap: claimsData.robustness_e15.missing_50pct_ap, note: "Collapse — triggers missing_features_abstain" },
];

const CALIBRATION_METHODS = [
  { name: "Uncalibrated Raw XGBoost", ece: 0.0479, brier: 0.0414, note: "Overconfident on shifted periods" },
  { name: "Platt Scaling (Served)", ece: 0.0242, brier: 0.0265, note: "Fit on validation 35–39 only" },
  { name: "Isotonic Regression", ece: 0.0183, brier: 0.0257, note: "Lowest pooled ECE on historical test" },
];

export function BreakItLabsTab() {
  const steps = claimsData.per_step_series;
  const [stepIdx, setStepIdx] = useState(3); // Step 43 default
  const [missIdx, setMissIdx] = useState(0);
  const [calIdx, setCalIdx] = useState(1);

  const curStep = steps[stepIdx] ?? steps[0];
  const curMiss = MISSINGNESS_LEVELS[missIdx];
  const curCal = CALIBRATION_METHODS[calIdx];

  return (
    <div style={{ display: "grid", gap: 16 }}>
      <div className="banner banner-info">
        <strong>&ldquo;Break It&rdquo; Educational Labs (Precomputed from Audited Manifests):</strong> Explore how temporal shift, missing attributes, and calibration affect reliability.
      </div>

      {/* (a) Time Machine */}
      <div className="card">
        <h3 style={{ margin: "0 0 8px", fontSize: "1rem" }}>1. Time Machine (Steps 40–49 Shift)</h3>
        <input
          type="range"
          min={0}
          max={Math.max(steps.length - 1, 0)}
          value={stepIdx}
          onChange={(e) => setStepIdx(Number(e.target.value))}
          aria-label="Time step slider"
          style={{ width: "100%" }}
        />
        {curStep && (
          <div className="grid-3" style={{ marginTop: 10 }}>
            <div className="card" style={{ background: "var(--glass-alt)" }}>
              <div className="muted" style={{ fontSize: "0.75rem" }}>Time Step</div>
              <div className="mono" style={{ fontSize: "1.2rem", fontWeight: 800 }}>
                {curStep.step} {curStep.step >= 43 ? "(Post-Shift)" : "(Pre-Shift)"}
              </div>
            </div>
            <div className="card" style={{ background: "var(--glass-alt)" }}>
              <div className="muted" style={{ fontSize: "0.75rem" }}>XGBoost AP / F1</div>
              <div className="mono" style={{ fontSize: "1.1rem", fontWeight: 700 }}>
                {curStep.ap?.toFixed(4)} / {curStep.f1?.toFixed(4)}
              </div>
            </div>
            <div className="card" style={{ background: "var(--glass-alt)" }}>
              <div className="muted" style={{ fontSize: "0.75rem" }}>Feature Drift / Score PSI</div>
              <div className="mono" style={{ fontSize: "1.05rem" }}>
                {curStep.drift_score?.toFixed(4)} / {curStep.score_psi?.toFixed(4)}
              </div>
            </div>
          </div>
        )}
        <div style={{ marginTop: 12 }}>
          <PerStepShiftChart series={steps} />
        </div>
      </div>

      {/* (b) Missing-Data Lab */}
      <div className="card">
        <h3 style={{ margin: "0 0 8px", fontSize: "1rem" }}>2. Missing-Data Robustness Lab (E15)</h3>
        <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
          {MISSINGNESS_LEVELS.map((m, idx) => (
            <button key={m.pct} type="button" className={`btn btn-sm ${missIdx === idx ? "btn-primary" : ""}`} onClick={() => setMissIdx(idx)}>
              {m.pct}
            </button>
          ))}
        </div>
        <div className="banner banner-warn" style={{ marginTop: 10 }}>
          <strong>{curMiss.pct}:</strong> AP <span className="mono">{curMiss.ap.toFixed(4)}</span> — {curMiss.note}
        </div>
        <MissingnessChart activeIdx={missIdx} />
      </div>

      {/* (c) Calibration Lab */}
      <div className="card">
        <h3 style={{ margin: "0 0 8px", fontSize: "1rem" }}>3. Calibration Lab (E7)</h3>
        <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
          {CALIBRATION_METHODS.map((c, idx) => (
            <button key={c.name} type="button" className={`btn btn-sm ${calIdx === idx ? "btn-primary" : ""}`} onClick={() => setCalIdx(idx)}>
              {c.name}
            </button>
          ))}
        </div>
        <div className="banner banner-info" style={{ marginTop: 10 }}>
          <strong>{curCal.name}:</strong> Pooled ECE <span className="mono">{curCal.ece.toFixed(4)}</span> · Brier <span className="mono">{curCal.brier.toFixed(4)}</span> — {curCal.note}
        </div>
        <CalibrationChart activeIdx={calIdx} />
      </div>
    </div>
  );
}
