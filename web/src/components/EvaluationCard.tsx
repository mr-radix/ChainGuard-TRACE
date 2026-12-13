import type { EvaluationCardData } from "../types/evidence";
import { AnimatedNumber } from "./AnimatedNumber";

interface Props {
  card: EvaluationCardData;
}

export function EvaluationCard({ card }: Props) {
  return (
    <article className="card" aria-label={`Evaluation Card: ${card.title}`}>
      <div style={{ display: "flex", justifyContent: "space-between", gap: 8, flexWrap: "wrap" }}>
        <h3 style={{ margin: 0, fontSize: "1rem" }}>{card.title}</h3>
        <span className="badge badge-muted">{card.role}</span>
      </div>
      <div style={{ marginTop: 12, display: "flex", gap: 18, flexWrap: "wrap", alignItems: "baseline" }}>
        <div>
          <div className="muted" style={{ fontSize: "0.75rem" }}>{card.metric_name}</div>
          <div style={{ fontSize: "1.6rem", fontWeight: 800 }}>
            {card.value !== null ? <AnimatedNumber value={card.value} decimals={4} /> : "not evaluated"}
            {card.std != null && (
              <span className="muted" style={{ fontSize: "0.85rem", fontWeight: 500 }}>
                {" "}± {card.std.toFixed(4)}
              </span>
            )}
          </div>
        </div>
        {card.f1 != null && (
          <div>
            <div className="muted" style={{ fontSize: "0.75rem" }}>F1</div>
            <div style={{ fontSize: "1.1rem", fontWeight: 700 }}>{card.f1.toFixed(4)}</div>
          </div>
        )}
        {card.recall != null && (
          <div>
            <div className="muted" style={{ fontSize: "0.75rem" }}>Recall</div>
            <div style={{ fontSize: "1.1rem", fontWeight: 700 }}>{card.recall.toFixed(4)}</div>
          </div>
        )}
        {card.base_rate != null && (
          <div>
            <div className="muted" style={{ fontSize: "0.75rem" }}>Base Rate</div>
            <div style={{ fontSize: "1.1rem", fontWeight: 700 }}>{card.base_rate.toFixed(4)}</div>
          </div>
        )}
      </div>

      <dl style={{ margin: "12px 0 0", fontSize: "0.8125rem", display: "grid", gap: 4 }}>
        {card.ci_95 && card.ci_95[0] != null && card.ci_95[1] != null && (
          <div>
            <dt style={{ display: "inline", fontWeight: 700 }}>95% Time-Block CI: </dt>
            <dd style={{ display: "inline", margin: 0 }} className="mono">
              [{card.ci_95[0].toFixed(4)}, {card.ci_95[1].toFixed(4)}]
            </dd>
          </div>
        )}
        <div>
          <dt style={{ display: "inline", fontWeight: 700 }}>Seeds: </dt>
          <dd style={{ display: "inline", margin: 0 }}>{card.seeds ?? "N/A"}</dd>
        </div>
        <div>
          <dt style={{ display: "inline", fontWeight: 700 }}>Period: </dt>
          <dd style={{ display: "inline", margin: 0 }}>{card.evaluation_period}</dd>
        </div>
        <div>
          <dt style={{ display: "inline", fontWeight: 700 }}>Split: </dt>
          <dd style={{ display: "inline", margin: 0 }}>{card.split}</dd>
        </div>
        <div>
          <dt style={{ display: "inline", fontWeight: 700 }}>Operating Point: </dt>
          <dd style={{ display: "inline", margin: 0 }}>{card.operating_point}</dd>
        </div>
      </dl>

      <p className="muted" style={{ margin: "10px 0 0", fontSize: "0.8rem", borderTop: "1px solid var(--border)", paddingTop: 8 }}>
        <strong>What this does not mean:</strong> {card.what_it_does_not_mean}
      </p>
    </article>
  );
}
