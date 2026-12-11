import { useState, type ReactNode } from "react";
import claimsData from "../generated/claimsData.json";
import { SITE_COPY, SYNTHETIC_EVIDENCE_EXAMPLE } from "../content/copy";
import { AttributionBanner } from "../components/AttributionBanner";
import { EvaluationCard } from "../components/EvaluationCard";
import { EvidenceView } from "../components/EvidenceView";
import { PerStepShiftChart } from "../components/PerStepShiftChart";
import { useInViewOnce } from "../hooks/useRevealOnScroll";
import type { EvaluationCardData } from "../types/evidence";
import type { TabId } from "./CheckCenter";

interface Props {
  onOpenCheckCenter: (tab?: TabId) => void;
}

const TOOL_TAB_MAP: Record<string, TabId | undefined> = {
  "Benchmark Explorer": "benchmark",
  "Model Lab": "model-lab",
  "Try Your Own Data — Rows": "rows",
  "Heuristics Lab": "heuristics",
  "Live On-Chain Check": "live",
};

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

export function LandingPage({ onOpenCheckCenter }: Props) {
  const cards = claimsData.evaluation_cards as EvaluationCardData[];
  const [activeStep, setActiveStep] = useState<number>(0);
  const [openFaq, setOpenFaq] = useState<number | null>(0);
  const [scopeTab, setScopeTab] = useState<"both" | "is" | "isNot">("both");

  return (
    <div>
      {/* Hero */}
      <section className="section">
        <div className="hero-glass">
          <div className="muted mono" style={{ fontSize: "0.78rem", letterSpacing: "0.05em" }}>
            {SITE_COPY.hero.eyebrow}
          </div>
          <h1 style={{ margin: "10px 0 12px", fontSize: "clamp(1.75rem, 4vw, 2.55rem)", lineHeight: 1.15 }}>
            {SITE_COPY.hero.title}
          </h1>
          <p className="muted" style={{ maxWidth: 740, fontSize: "1.05rem", margin: "0 0 18px" }}>
            {SITE_COPY.hero.subtitle}
          </p>
          <div className="banner banner-info" style={{ marginBottom: 18 }}>
            <strong>Notice:</strong> {SITE_COPY.hero.notice}
          </div>
          <div style={{ display: "flex", gap: 12, flexWrap: "wrap", marginBottom: 16 }}>
            <button type="button" className="btn btn-primary" onClick={() => onOpenCheckCenter("benchmark")}>
              {SITE_COPY.hero.primaryCta}
            </button>
            <a href="#measured" className="btn">
              {SITE_COPY.hero.secondaryCta}
            </a>
          </div>
          <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }} aria-label="Section quick links">
            <a href="#what-it-is" className="btn btn-sm">Scope</a>
            <a href="#tools" className="btn btn-sm">Tools</a>
            <a href="#how-it-works" className="btn btn-sm">Pipeline</a>
            <a href="#measured" className="btn btn-sm">Measured Results</a>
            <a href="#reliability" className="btn btn-sm">Reliability</a>
            <a href="#faq" className="btn btn-sm">FAQ</a>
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

      {/* Interactive Check Center Tools */}
      <RevealSection id="tools">
        <h2 className="section-title">Check Center Tools</h2>
        <p className="muted" style={{ margin: "0 0 12px", fontSize: "0.88rem" }}>
          Click any active tool card to launch it directly in the Check Center.
        </p>
        <div className="grid-3" style={{ marginTop: 12 }}>
          {SITE_COPY.toolsSummary.map((tool) => {
            const targetTab = TOOL_TAB_MAP[tool.name];
            return (
              <div
                key={tool.name}
                className={`card ${targetTab ? "card-interactive" : ""}`}
                onClick={targetTab ? () => onOpenCheckCenter(targetTab) : undefined}
                role={targetTab ? "button" : undefined}
                tabIndex={targetTab ? 0 : undefined}
                onKeyDown={
                  targetTab
                    ? (e) => {
                        if (e.key === "Enter" || e.key === " ") {
                          e.preventDefault();
                          onOpenCheckCenter(targetTab);
                        }
                      }
                    : undefined
                }
              >
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 8 }}>
                  <h3 style={{ margin: "0 0 6px", fontSize: "0.98rem" }}>{tool.name}</h3>
                  {targetTab ? (
                    <span className="badge badge-ok">Launch</span>
                  ) : (
                    <span className="badge badge-muted">Deferred</span>
                  )}
                </div>
                <p className="muted" style={{ margin: 0, fontSize: "0.86rem" }}>{tool.desc}</p>
              </div>
            );
          })}
        </div>
      </RevealSection>

      {/* Interactive How It Works Stepper */}
      <RevealSection id="how-it-works">
        <h2 className="section-title">How It Works (Interactive Pipeline)</h2>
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
        <h2 className="section-title">What We Measured</h2>
        <p className="muted" style={{ marginTop: 0 }}>
          All numbers below are generated directly from clean-HEAD experiment manifests and{" "}
          <span className="mono">docs/CLAIMS.md</span>.
        </p>

        <div className="banner banner-warn" style={{ marginBottom: 16 }}>
          <strong>Live Model Status ({claimsData.live_model_status.decision}):</strong>{" "}
          {claimsData.live_model_status.label}
        </div>

        <div className="grid-2" style={{ marginBottom: 18 }}>
          {cards.map((card) => (
            <EvaluationCard key={card.id} card={card} />
          ))}
        </div>

        <PerStepShiftChart series={claimsData.per_step_series} />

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

      {/* Traceable evidence (synthetic example) */}
      <RevealSection>
        <h2 className="section-title">Traceable Evidence (Synthetic Example)</h2>
        <p className="muted" style={{ marginTop: 0 }}>
          Every model-backed result renders through one Evidence view with explicit component states, source pointers, and standing non-claims. (Synthetic fixture shown; no real Elliptic rows are preloaded per Decision D-28.)
        </p>
        <EvidenceView evidence={SYNTHETIC_EVIDENCE_EXAMPLE} title="Synthetic Demo EvidenceObject" />
      </RevealSection>

      {/* Limitations */}
      <RevealSection>
        <h2 className="section-title">Limitations &amp; Responsible Use</h2>
        <ul style={{ margin: "10px 0 0", paddingLeft: 20 }}>
          {SITE_COPY.limitations.map((lim) => (
            <li key={lim} style={{ marginBottom: 6 }}>{lim}</li>
          ))}
        </ul>
      </RevealSection>

      {/* Interactive Accordion FAQ */}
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
                {isOpen && (
                  <div className="faq-body muted">
                    {item.a}
                  </div>
                )}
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
