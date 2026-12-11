import { useEffect, useState } from "react";
import claimsData from "../../generated/claimsData.json";
import { AttributionBanner } from "../../components/AttributionBanner";
import { EvaluationCard } from "../../components/EvaluationCard";
import { PerStepShiftChart } from "../../components/PerStepShiftChart";
import type { EvaluationCardData } from "../../types/evidence";

export function ModelLabTab() {
  const [data, setData] = useState(claimsData);

  useEffect(() => {
    let active = true;
    fetch("/v1/public/lab/comparison")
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

  return (
    <div style={{ display: "grid", gap: 16 }}>
      <AttributionBanner />

      <div className="banner banner-warn">
        <strong>Live Model Status ({data.live_model_status.decision}):</strong>{" "}
        {data.live_model_status.label}
      </div>

      <div className="grid-2">
        {cards.map((c) => (
          <EvaluationCard key={c.id} card={c} />
        ))}
      </div>

      <PerStepShiftChart series={data.per_step_series} />

      <div className="card">
        <h3 style={{ margin: "0 0 8px", fontSize: "1rem" }}>
          Negative Results & Reporting / Robustness Summary
        </h3>
        <ul style={{ margin: 0, paddingLeft: 18 }}>
          {data.negative_results.map((nr) => (
            <li key={nr.id} style={{ marginBottom: 6 }}>
              <strong>{nr.id} — {nr.title}:</strong> {nr.summary}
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
