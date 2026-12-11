import claimsData from "../generated/claimsData.json";
import { SITE_COPY } from "../content/copy";
import type { TabId } from "./CheckCenter";

interface Props {
  onOpenPlayground: (tab?: TabId) => void;
  onOpenEvidence: () => void;
}

const TOOL_TAB_MAP: Record<string, TabId | undefined> = {
  "Benchmark Explorer": "benchmark",
  "Model Lab": "model-lab",
  "Try Your Own Data — Rows": "rows",
  "Heuristics Lab": "heuristics",
  "Live On-Chain Check": "live",
};

export function LandingPage({ onOpenPlayground, onOpenEvidence }: Props) {
  return (
    <div className="tab-panel-enter">
      {/* Page 1: Short Intro / Hero Only */}
      <section className="section" style={{ paddingTop: 38, paddingBottom: 34 }}>
        <div className="hero-glass">
          <div className="muted mono" style={{ fontSize: "0.78rem", letterSpacing: "0.05em" }}>
            {SITE_COPY.hero.eyebrow}
          </div>
          <h1 style={{ margin: "12px 0 14px", fontSize: "clamp(1.85rem, 4.4vw, 2.75rem)", lineHeight: 1.12 }}>
            {SITE_COPY.hero.title}
          </h1>
          <p className="muted" style={{ maxWidth: 700, fontSize: "1.06rem", margin: "0 0 20px" }}>
            {SITE_COPY.hero.subtitle}
          </p>

          <div className="banner banner-info" style={{ marginBottom: 20 }}>
            <strong>Notice:</strong> {SITE_COPY.hero.notice}
          </div>

          <div style={{ display: "flex", gap: 12, flexWrap: "wrap" }}>
            <button type="button" className="btn btn-primary" onClick={() => onOpenPlayground("benchmark")}>
              Open Playground →
            </button>
            <button type="button" className="btn" onClick={onOpenEvidence}>
              Full Evidence &amp; Claims →
            </button>
            <a href={SITE_COPY.githubUrl} target="_blank" rel="noreferrer" className="btn">
              GitHub ↗
            </a>
          </div>
        </div>
      </section>

      {/* Compact Playground Quick-Launch */}
      <section className="section">
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "baseline", flexWrap: "wrap", gap: 8 }}>
          <h2 className="section-title" style={{ margin: 0 }}>Playground Tools</h2>
          <span className="muted" style={{ fontSize: "0.84rem" }}>Click any tool to launch it</span>
        </div>
        <div className="grid-3" style={{ marginTop: 14 }}>
          {SITE_COPY.toolsSummary.map((tool) => {
            const targetTab = TOOL_TAB_MAP[tool.name];
            return (
              <div
                key={tool.name}
                className={`card ${targetTab ? "card-interactive" : ""}`}
                onClick={targetTab ? () => onOpenPlayground(targetTab) : undefined}
                role={targetTab ? "button" : undefined}
                tabIndex={targetTab ? 0 : undefined}
                onKeyDown={
                  targetTab
                    ? (e) => {
                        if (e.key === "Enter" || e.key === " ") {
                          e.preventDefault();
                          onOpenPlayground(targetTab);
                        }
                      }
                    : undefined
                }
              >
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 8 }}>
                  <h3 style={{ margin: "0 0 6px", fontSize: "0.96rem" }}>{tool.name}</h3>
                  {targetTab ? (
                    <span className="badge badge-ok">Try</span>
                  ) : (
                    <span className="badge badge-muted">Deferred</span>
                  )}
                </div>
                <p className="muted" style={{ margin: 0, fontSize: "0.84rem" }}>{tool.desc}</p>
              </div>
            );
          })}
        </div>
      </section>

      {/* Concise Status & Navigation Footer Card */}
      <section className="section" style={{ borderBottom: 0 }}>
        <div className="banner banner-warn" style={{ marginBottom: 14 }}>
          <strong>Live Model Status ({claimsData.live_model_status.decision}):</strong>{" "}
          {claimsData.live_model_status.label}
        </div>
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 12 }}>
          <span className="muted" style={{ fontSize: "0.86rem" }}>
            Want the Evaluation Cards, step-43 shift chart, negative results, and EvidenceObject schema?
          </span>
          <button type="button" className="btn btn-sm" onClick={onOpenEvidence}>
            Go to Full Evidence &amp; Claims →
          </button>
        </div>
      </section>
    </div>
  );
}
