import type { EvidenceObject } from "../types/evidence";
import { ReliabilityBanner } from "./ReliabilityBanner";

interface Props {
  evidence: EvidenceObject;
  title?: string;
}

function statusBadgeClass(status: string): string {
  switch (status) {
    case "flag_for_review":
      return "badge badge-warn";
    case "low_risk_no_flag":
      return "badge badge-ok";
    case "unreliable_period":
      return "badge badge-danger";
    default:
      return "badge badge-muted";
  }
}

export function EvidenceView({ evidence, title }: Props) {
  const periodRel = String(evidence.data_quality?.period_reliability ?? "unknown");

  return (
    <section className="card" aria-label={title ?? `Evidence Object ${evidence.case_id}`}>
      <ReliabilityBanner
        periodReliability={periodRel}
        isOod={evidence.limitations.includes("ood_abstain")}
      />

      <div style={{ display: "flex", justifyContent: "space-between", flexWrap: "wrap", gap: 10 }}>
        <div>
          <div className="muted" style={{ fontSize: "0.75rem" }}>
            Case <span className="mono">{evidence.case_id}</span> · Subject{" "}
            <span className="mono">{evidence.subject_type}:{evidence.subject_id}</span>
          </div>
          <h3 style={{ margin: "4px 0 0", fontSize: "1.1rem" }}>
            {title ?? "EvidenceObject v1"}
          </h3>
        </div>
        <div style={{ display: "flex", gap: 8, alignItems: "center", flexWrap: "wrap" }}>
          <span className={statusBadgeClass(evidence.decision.status)}>
            Decision: {evidence.decision.status}
          </span>
          <span className="badge badge-muted">
            Review: {evidence.review.state}
          </span>
        </div>
      </div>

      <div className="grid-2" style={{ marginTop: 16 }}>
        <div className="card" style={{ background: "var(--surface-alt)" }}>
          <div className="muted" style={{ fontSize: "0.75rem" }}>Calibrated Risk (Investigative Lead)</div>
          <div style={{ fontSize: "1.5rem", fontWeight: 800 }}>
            {evidence.decision.status === "insufficient_evidence" &&
            evidence.components.every((c) => c.evaluation_state === "not_evaluated")
              ? "not evaluated"
              : evidence.decision.calibrated_risk.toFixed(4)}
          </div>
          <div className="muted" style={{ fontSize: "0.75rem", marginTop: 4 }}>
            Schema {evidence.versions.schema_version} · Code {evidence.versions.code_version} · Split{" "}
            <span className="mono">{evidence.versions.split_id}</span>
          </div>
        </div>

        <div className="card" style={{ background: "var(--surface-alt)" }}>
          <div className="muted" style={{ fontSize: "0.75rem", marginBottom: 6 }}>Components</div>
          <ul style={{ margin: 0, paddingLeft: 18, fontSize: "0.85rem" }}>
            {evidence.components.map((c) => (
              <li key={c.component_type}>
                <strong>{c.component_type}</strong>:{" "}
                {c.evaluation_state === "not_evaluated" ? (
                  <span className="muted">not evaluated</span>
                ) : (
                  <>
                    <span className="mono">{c.calibrated_score?.toFixed(4)}</span> ({c.model_id}{" "}
                    {c.version}, cal: {c.calibration_status})
                  </>
                )}
              </li>
            ))}
          </ul>
        </div>
      </div>

      <div style={{ marginTop: 16 }}>
        <h4 style={{ margin: "0 0 8px", fontSize: "0.95rem" }}>Evidence Records & Source Pointers</h4>
        <div style={{ overflowX: "auto", maxWidth: "100%" }}>
          <table>
          <thead>
            <tr>
              <th>ID</th>
              <th>Description</th>
              <th>Direction</th>
              <th>Value</th>
              <th>Source Pointers</th>
            </tr>
          </thead>
          <tbody>
            {evidence.evidence_records.map((rec) => (
              <tr key={rec.evidence_id}>
                <td className="mono">{rec.evidence_id}</td>
                <td>{rec.description}</td>
                <td>{rec.direction}</td>
                <td className="mono">{String(rec.value)}</td>
                <td className="mono">{rec.source_pointers.join(", ")}</td>
              </tr>
            ))}
            </tbody>
          </table>
        </div>
      </div>

      <div className="grid-2" style={{ marginTop: 16 }}>
        <div>
          <h4 style={{ margin: "0 0 6px", fontSize: "0.9rem" }}>Limitations</h4>
          <ul style={{ margin: 0, paddingLeft: 18, fontSize: "0.82rem" }} className="muted">
            {evidence.limitations.map((lim) => (
              <li key={lim} className="mono">{lim}</li>
            ))}
          </ul>
        </div>
        <div>
          <h4 style={{ margin: "0 0 6px", fontSize: "0.9rem" }}>Standing Non-Claims</h4>
          <ul style={{ margin: 0, paddingLeft: 18, fontSize: "0.82rem" }} className="muted">
            {evidence.non_claims.map((nc) => (
              <li key={nc}>{nc}</li>
            ))}
          </ul>
        </div>
      </div>
    </section>
  );
}
