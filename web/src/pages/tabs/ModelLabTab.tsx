import { useEffect, useState } from "react";
import claimsData from "../../generated/claimsData.json";
import { AttributionBanner } from "../../components/AttributionBanner";
import { EvaluationCard } from "../../components/EvaluationCard";
import { DriftAndPsiChart, ModelComparisonChart } from "../../components/ManifestCharts";
import { PerStepShiftChart } from "../../components/PerStepShiftChart";
import { apiUrl } from "../../lib/api";
import type { EvaluationCardData } from "../../types/evidence";

const COVERAGE_POINTS = [
  {
    coverage: "0.50",
    selectiveRisk: "0.0073",
    ci95: "[0.0024, 0.0154]",
    alwaysPredictRisk: "0.0281 [0.0182, 0.0422]",
    status: "H4 Supported (non-overlapping 95% CI vs always-predict)",
  },
  {
    coverage: "0.9874 (Operating)",
    selectiveRisk: "0.0251",
    ci95: "[0.0154, 0.0391]",
    alwaysPredictRisk: "0.0281 [0.0182, 0.0422]",
    status: "H4 Inconclusive (overlapping 95% CIs at operating point)",
  },
];

export function ModelLabTab() {
  const [data, setData] = useState(claimsData);
  const [covIdx, setCovIdx] = useState<number>(0);
  const [showGuide, setShowGuide] = useState<boolean>(false);

  useEffect(() => {
    let active = true;
    fetch(apiUrl("/v1/public/lab/comparison"))
      .then((r) => (r.ok ? r.json() : null))
      .then((d) => {
        if (active && d && d.evaluation_cards) setData(d);
      })
      .catch(() => { /* fallback to bundled claimsData */ });
    return () => {
      active = false;
    };
  }, []);

  const cards = data.evaluation_cards as EvaluationCardData[];
  const activeCov = COVERAGE_POINTS[covIdx] ?? COVERAGE_POINTS[0];

  return (
    <div style={{ display: "grid", gap: 16 }}>
      <AttributionBanner />

      <div className="banner banner-warn">
        <strong>Live Model Status ({data.live_model_status.decision}):</strong>{" "}
        {data.live_model_status.label}
      </div>

      <div className="card">
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 8 }}>
          <h3 style={{ margin: 0, fontSize: "1rem" }}>Interactive Abstention &amp; Selective Risk (H4 / E8)</h3>
          <button type="button" className="btn btn-sm" onClick={() => setShowGuide((v) => !v)} aria-expanded={showGuide}>
            {showGuide ? "Hide Guide" : "How to Read This"}
          </button>
        </div>

        {showGuide && (
          <p className="muted" style={{ margin: "10px 0 0", fontSize: "0.84rem" }}>
            Coverage is the fraction of transactions where the model predicts instead of abstaining. Lowering coverage abstains on uncertain cases and lowers selective risk, but increases abstentions. Compare 95% time-block bootstrap CIs against always-predict risk.
          </p>
        )}

        <div style={{ display: "flex", gap: 10, flexWrap: "wrap", marginTop: 12 }}>
          {COVERAGE_POINTS.map((pt, idx) => (
            <button
              key={pt.coverage}
              type="button"
              className={`btn btn-sm ${covIdx === idx ? "btn-primary" : ""}`}
              onClick={() => setCovIdx(idx)}
            >
              Coverage {pt.coverage}
            </button>
          ))}
        </div>

        <div className="grid-3" style={{ marginTop: 14 }}>
          <div className="card" style={{ background: "var(--glass-alt)" }}>
            <div className="muted" style={{ fontSize: "0.75rem" }}>Selective Risk (95% CI)</div>
            <div style={{ fontSize: "1.25rem", fontWeight: 800 }} className="mono">{activeCov.selectiveRisk}</div>
            <div className="muted mono" style={{ fontSize: "0.78rem" }}>{activeCov.ci95}</div>
          </div>
          <div className="card" style={{ background: "var(--glass-alt)" }}>
            <div className="muted" style={{ fontSize: "0.75rem" }}>Always-Predict Risk</div>
            <div style={{ fontSize: "1rem", fontWeight: 700 }} className="mono">{activeCov.alwaysPredictRisk}</div>
          </div>
          <div className="card" style={{ background: "var(--glass-alt)" }}>
            <div className="muted" style={{ fontSize: "0.75rem" }}>Protocol Decision</div>
            <div style={{ fontSize: "0.86rem", fontWeight: 600 }}>{activeCov.status}</div>
          </div>
        </div>
      </div>

      <ModelComparisonChart />

      <div className="grid-2">
        {cards.map((c) => (
          <EvaluationCard key={c.id} card={c} />
        ))}
      </div>

      <PerStepShiftChart series={data.per_step_series} />
      <DriftAndPsiChart />

      <div className="card">
        <h3 style={{ margin: "0 0 8px", fontSize: "1rem" }}>
          Negative Results &amp; Reporting / Robustness Summary
        </h3>
        <ul style={{ margin: 0, paddingLeft: 18 }}>
          {data.negative_results.map((nr) => (
            <li key={nr.id} style={{ marginBottom: 6 }}>
              <strong>{nr.id} ({nr.title}):</strong> {nr.summary}
            </li>
          ))}
          <li style={{ marginBottom: 6 }}>
            <strong>E14 Grounded Reporting (n={data.reporting_e14.n_cases}):</strong>{" "}
            Unsupported-claim rate drops from {data.reporting_e14.s1_unsupported.toFixed(4)} (S1) and{" "}
            {data.reporting_e14.s2_unsupported.toFixed(4)} (S2) to{" "}
            {data.reporting_e14.s3_unsupported.toFixed(4)} (S3 + verifier).
          </li>
          <li>
            <strong>E15 Robustness:</strong> Clean AP {data.robustness_e15.clean_ap.toFixed(4)} degrades to{" "}
            {data.robustness_e15.missing_50pct_ap.toFixed(4)} at 50% missing attributes; batch latency{" "}
            {data.robustness_e15.inference_ms_per_tx} ms/tx.
          </li>
        </ul>
      </div>
    </div>
  );
}
