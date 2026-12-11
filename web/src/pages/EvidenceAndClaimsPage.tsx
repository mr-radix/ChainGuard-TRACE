import { useState, type ReactNode } from "react";
import claimsData from "../generated/claimsData.json";
import { SITE_COPY, SYNTHETIC_EVIDENCE_EXAMPLE } from "../content/copy";
import { AttributionBanner } from "../components/AttributionBanner";
import { EvaluationCard } from "../components/EvaluationCard";
import { EvidenceView } from "../components/EvidenceView";
import { PerStepShiftChart } from "../components/PerStepShiftChart";
import { useInViewOnce } from "../hooks/useRevealOnScroll";
import type { EvaluationCardData } from "../types/evidence";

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

function RevealSection({ id, children, style }: { id?: string; children: ReactNode; style?: React.CSSProperties }) {
  const { ref, visible } = useInViewOnce<HTMLElement>(0.08);
  return (
    <section
      id={id}
      ref={ref}
      className={`section reveal-section ${visible ? "is-visible" : ""}`}
      style={style}
    >
      {children}
    </section>
  );
}

export function EvidenceAndClaimsPage({ onOpenPlayground }: { onOpenPlayground: () => void }) {
  const cards = claimsData.evaluation_cards as EvaluationCardData[];
  const [activeStep, setActiveStep] = useState<number>(0);
  const [covIdx, setCovIdx] = useState<number>(0);
  const [showGuide, setShowGuide] = useState<boolean>(false);
  const [openFaq, setOpenFaq] = useState<number | null>(0);
  const [scopeTab, setScopeTab] = useState<"both" | "is" | "isNot">("both");

  const activeCov = COVERAGE_POINTS[covIdx] ?? COVERAGE_POINTS[0];

  return (
    <div className="tab-panel-enter">
      <section className="section">
        <div className="hero-glass">
          <div className="muted mono" style={{ fontSize: "0.78rem", letterSpacing: "0.05em" }}>
            FULL SCIENTIFIC DETAILS · CLAIMS REGISTER · EVIDENCE
          </div>
          <h1 style={{ margin: "8px 0 10px", fontSize: "clamp(1.5rem, 3.5vw, 2.1rem)" }}>
            Measured Results, Negative Findings &amp; Traceable Evidence
          </h1>
          <p className="muted" style={{ maxWidth: 740, margin: "0 0 14px" }}>
            Every numeric claim below is generated directly from clean-HEAD experiment manifests and mapped to{" "}
            <span className="mono">docs/CLAIMS.md</span>.
          </p>
          <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
            <a href="#measured" className="btn btn-sm">Evaluation Cards</a>
            <a href="#shift-chart" className="btn btn-sm">Step-43 Shift</a>
            <a href="#abstention" className="btn btn-sm">Abstention (H4)</a>
            <a href="#evidence-example" className="btn btn-sm">EvidenceObject</a>
            <a href="#limitations" className="btn btn-sm">Limitations</a>
            <a href="#faq" className="btn btn-sm">FAQ</a>
            <button type="button" className="btn btn-sm btn-primary" onClick={onOpenPlayground}>
              Open Playground
            </button>
          </div>
        </div>
      </section>

      {/* What it is / is not */}
      <RevealSection id="what-it-is">
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 10 }}>
          <h2 className="section-title" style={{ margin: 0 }}>{SITE_COPY.whatItIs.title}</h2>
          <div style={{ display: "flex", gap: 6 }}>
            {(["both", "is", "isNot"] as const).map((mode) => (
              <button
                key={mode}
                type="button"
                className={`btn btn-sm ${scopeTab === mode ? "btn-primary" : ""}`}
                onClick={() => setScopeTab(mode)}
              >
                {mode === "both" ? "Compare Both" : mode === "is" ? "What It Is" : "What It Is Not"}
              </button>
            ))}
          </div>
        </div>
        <div className="grid-2" style={{ marginTop: 14 }}>
          {scopeTab !== "isNot" && (
            <div className="card tab-panel-enter">
              <h3 style={{ margin: "0 0 8px", fontSize: "1rem", color: "var(--ok)" }}>What It Is</h3>
              <ul style={{ margin: 0, paddingLeft: 18 }}>
                {SITE_COPY.whatItIs.is.map((item) => (
                  <li key={item} style={{ marginBottom: 6 }}>{item}</li>
                ))}
              </ul>
            </div>
          )}
          {scopeTab !== "is" && (
            <div className="card tab-panel-enter">
              <h3 style={{ margin: "0 0 8px", fontSize: "1rem", color: "var(--danger)" }}>What It Is Not</h3>
              <ul style={{ margin: 0, paddingLeft: 18 }}>
                {SITE_COPY.whatItIs.isNot.map((item) => (
                  <li key={item} style={{ marginBottom: 6 }}>{item}</li>
                ))}
              </ul>
            </div>
          )}
        </div>
      </RevealSection>

      {/* Interactive Pipeline */}
      <RevealSection id="how-it-works">
        <h2 className="section-title">How It Works (5-Stage Pipeline)</h2>
        <div style={{ display: "flex", gap: 8, flexWrap: "wrap", marginTop: 12 }}>
          {SITE_COPY.howItWorks.map((_, idx) => (
            <button
              key={idx}
              type="button"
              className={`btn btn-sm ${activeStep === idx ? "btn-primary" : ""}`}
              onClick={() => setActiveStep(idx)}
            >
              Step {idx + 1}
            </button>
          ))}
        </div>
        <div key={activeStep} className="card tab-panel-enter" style={{ marginTop: 12 }}>
          <div className="muted mono" style={{ fontSize: "0.78rem" }}>
            STAGE {activeStep + 1} OF {SITE_COPY.howItWorks.length}
          </div>
          <p style={{ margin: "6px 0 0", fontSize: "1.02rem", fontWeight: 600 }}>
            {SITE_COPY.howItWorks[activeStep]}
          </p>
        </div>
      </RevealSection>

      {/* What we measured */}
      <RevealSection id="measured">
        <AttributionBanner />
        <h2 className="section-title">Evaluation Cards &amp; Negative Results</h2>
        <div className="banner banner-warn" style={{ marginBottom: 16 }}>
          <strong>Live Model Status ({claimsData.live_model_status.decision}):</strong>{" "}
          {claimsData.live_model_status.label}
        </div>
        <div className="grid-2" style={{ marginBottom: 18 }}>
          {cards.map((card) => (
            <EvaluationCard key={card.id} card={card} />
          ))}
        </div>

        <div id="shift-chart">
          <PerStepShiftChart series={claimsData.per_step_series} />
        </div>

        <div id="abstention" className="card" style={{ marginTop: 18 }}>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 8 }}>
            <h3 style={{ margin: 0, fontSize: "1rem" }}>Interactive Abstention &amp; Selective Risk (H4 / E8)</h3>
            <button type="button" className="btn btn-sm" onClick={() => setShowGuide((v) => !v)} aria-expanded={showGuide}>
              {showGuide ? "Hide Guide" : "How to Read This"}
            </button>
          </div>
          {showGuide && (
            <p className="muted" style={{ margin: "10px 0 0", fontSize: "0.84rem" }}>
              Coverage is the fraction of transactions where the model predicts instead of abstaining. Lowering coverage abstains on uncertain cases and lowers selective risk, but increases abstentions.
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

        <div className="card" style={{ marginTop: 18 }}>
          <h3 style={{ margin: "0 0 10px", fontSize: "1rem" }}>
            Published Negative &amp; Inconclusive Results
          </h3>
          <ul style={{ margin: 0, paddingLeft: 18 }}>
            {claimsData.negative_results.map((nr) => (
              <li key={nr.id} style={{ marginBottom: 6 }}>
                <strong>{nr.id} — {nr.title}:</strong> {nr.summary}
              </li>
            ))}
          </ul>
        </div>
      </RevealSection>

      {/* Reliability by design */}
      <RevealSection id="reliability">
        <h2 className="section-title">Reliability by Design</h2>
        <div className="grid-2" style={{ marginTop: 12 }}>
          {SITE_COPY.reliabilityByDesign.map((item) => (
            <div key={item.title} className="card">
              <h3 style={{ margin: "0 0 6px", fontSize: "0.98rem" }}>{item.title}</h3>
              <p className="muted" style={{ margin: 0, fontSize: "0.86rem" }}>{item.text}</p>
            </div>
          ))}
        </div>
      </RevealSection>

      {/* Traceable evidence */}
      <RevealSection id="evidence-example">
        <h2 className="section-title">Traceable Evidence (Synthetic Example)</h2>
        <p className="muted" style={{ marginTop: 0 }}>
          Every model-backed result renders through one Evidence view with explicit component states, source pointers, and standing non-claims. (Synthetic fixture shown; no real Elliptic rows are preloaded per Decision D-28.)
        </p>
        <EvidenceView evidence={SYNTHETIC_EVIDENCE_EXAMPLE} title="Synthetic Demo EvidenceObject" />
      </RevealSection>

      {/* Limitations */}
      <RevealSection id="limitations">
        <h2 className="section-title">Limitations &amp; Responsible Use</h2>
        <ul style={{ margin: "10px 0 0", paddingLeft: 20 }}>
          {SITE_COPY.limitations.map((lim) => (
            <li key={lim} style={{ marginBottom: 6 }}>{lim}</li>
          ))}
        </ul>
      </RevealSection>

      {/* FAQ */}
      <RevealSection id="faq">
        <h2 className="section-title">Frequently Asked Questions</h2>
        <div style={{ display: "grid", gap: 10, marginTop: 12 }}>
          {SITE_COPY.faq.map((item, idx) => {
            const isOpen = openFaq === idx;
            return (
              <div key={item.q} className="faq-item">
                <button
                  type="button"
                  className="faq-trigger"
                  aria-expanded={isOpen}
                  onClick={() => setOpenFaq(isOpen ? null : idx)}
                >
                  <span>{item.q}</span>
                  <span className={`faq-chevron ${isOpen ? "open" : ""}`} aria-hidden="true">▼</span>
                </button>
                {isOpen && <div className="faq-body muted">{item.a}</div>}
              </div>
            );
          })}
        </div>
      </RevealSection>

      {/* Licence, Privacy & Takedown */}
      <RevealSection style={{ borderBottom: 0 }}>
        <h2 className="section-title">Licence, Privacy &amp; Takedown</h2>
        <div className="grid-3" style={{ marginTop: 12 }}>
          <div className="card">
            <h3 style={{ margin: "0 0 6px", fontSize: "0.95rem" }}>Licence</h3>
            <p className="muted" style={{ margin: 0, fontSize: "0.84rem" }}>{SITE_COPY.legal.licenceSummary}</p>
          </div>
          <div className="card">
            <h3 style={{ margin: "0 0 6px", fontSize: "0.95rem" }}>Privacy (DRAFT)</h3>
            <p className="muted" style={{ margin: 0, fontSize: "0.84rem" }}>{SITE_COPY.legal.privacySummary}</p>
          </div>
          <div className="card">
            <h3 style={{ margin: "0 0 6px", fontSize: "0.95rem" }}>Takedown &amp; Misuse</h3>
            <p className="muted" style={{ margin: 0, fontSize: "0.84rem" }}>{SITE_COPY.legal.takedownContact}</p>
          </div>
        </div>
      </RevealSection>
    </div>
  );
}
