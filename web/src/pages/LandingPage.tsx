import claimsData from "../generated/claimsData.json";
import { SITE_COPY, SYNTHETIC_EVIDENCE_EXAMPLE } from "../content/copy";
import { AttributionBanner } from "../components/AttributionBanner";
import { EvaluationCard } from "../components/EvaluationCard";
import { EvidenceView } from "../components/EvidenceView";
import { PerStepShiftChart } from "../components/PerStepShiftChart";
import type { EvaluationCardData } from "../types/evidence";

interface Props {
  onOpenCheckCenter: () => void;
}

export function LandingPage({ onOpenCheckCenter }: Props) {
  const cards = claimsData.evaluation_cards as EvaluationCardData[];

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
            <button type="button" className="btn btn-primary" onClick={onOpenCheckCenter}>
              {SITE_COPY.hero.primaryCta}
            </button>
            <a href="#measured" className="btn">
              {SITE_COPY.hero.secondaryCta}
            </a>
          </div>
          <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }} aria-label="Section quick links">
            <a href="#what-it-is" className="btn btn-sm">Scope</a>
            <a href="#tools" className="btn btn-sm">Tools</a>
            <a href="#measured" className="btn btn-sm">Measured Results</a>
            <a href="#reliability" className="btn btn-sm">Reliability</a>
            <a href="#faq" className="btn btn-sm">FAQ</a>
          </div>
        </div>
      </section>

      {/* What it is / is not */}
      <section id="what-it-is" className="section">
        <h2 className="section-title">{SITE_COPY.whatItIs.title}</h2>
        <div className="grid-2" style={{ marginTop: 12 }}>
          <div className="card">
            <h3 style={{ margin: "0 0 8px", fontSize: "1rem", color: "var(--ok)" }}>What It Is</h3>
            <ul style={{ margin: 0, paddingLeft: 18 }}>
              {SITE_COPY.whatItIs.is.map((item) => (
                <li key={item} style={{ marginBottom: 6 }}>{item}</li>
              ))}
            </ul>
          </div>
          <div className="card">
            <h3 style={{ margin: "0 0 8px", fontSize: "1rem", color: "var(--danger)" }}>What It Is Not</h3>
            <ul style={{ margin: 0, paddingLeft: 18 }}>
              {SITE_COPY.whatItIs.isNot.map((item) => (
                <li key={item} style={{ marginBottom: 6 }}>{item}</li>
              ))}
            </ul>
          </div>
        </div>
      </section>

      {/* Check Center Tools */}
      <section id="tools" className="section">
        <h2 className="section-title">Check Center Tools</h2>
        <div className="grid-3" style={{ marginTop: 12 }}>
          {SITE_COPY.toolsSummary.map((tool) => (
            <div key={tool.name} className="card">
              <h3 style={{ margin: "0 0 6px", fontSize: "0.98rem" }}>{tool.name}</h3>
              <p className="muted" style={{ margin: 0, fontSize: "0.86rem" }}>{tool.desc}</p>
            </div>
          ))}
        </div>
      </section>

      {/* How it works */}
      <section className="section">
        <h2 className="section-title">How It Works</h2>
        <ol style={{ margin: "10px 0 0", paddingLeft: 20 }}>
          {SITE_COPY.howItWorks.map((step) => (
            <li key={step} style={{ marginBottom: 6 }}>{step}</li>
          ))}
        </ol>
      </section>

      {/* What we measured */}
      <section id="measured" className="section">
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
            Published Negative & Inconclusive Results
          </h3>
          <ul style={{ margin: 0, paddingLeft: 18 }}>
            {claimsData.negative_results.map((nr) => (
              <li key={nr.id} style={{ marginBottom: 6 }}>
                <strong>{nr.id} — {nr.title}:</strong> {nr.summary}
              </li>
            ))}
          </ul>
        </div>
      </section>

      {/* Reliability by design */}
      <section id="reliability" className="section">
        <h2 className="section-title">Reliability by Design</h2>
        <div className="grid-2" style={{ marginTop: 12 }}>
          {SITE_COPY.reliabilityByDesign.map((item) => (
            <div key={item.title} className="card">
              <h3 style={{ margin: "0 0 6px", fontSize: "0.98rem" }}>{item.title}</h3>
              <p className="muted" style={{ margin: 0, fontSize: "0.86rem" }}>{item.text}</p>
            </div>
          ))}
        </div>
      </section>

      {/* Traceable evidence (synthetic example) */}
      <section className="section">
        <h2 className="section-title">Traceable Evidence (Synthetic Example)</h2>
        <p className="muted" style={{ marginTop: 0 }}>
          Every model-backed result renders through one Evidence view with explicit component states, source pointers, and standing non-claims. (Synthetic fixture shown; no real Elliptic rows are preloaded per Decision D-28.)
        </p>
        <EvidenceView evidence={SYNTHETIC_EVIDENCE_EXAMPLE} title="Synthetic Demo EvidenceObject" />
      </section>

      {/* Limitations */}
      <section className="section">
        <h2 className="section-title">Limitations & Responsible Use</h2>
        <ul style={{ margin: "10px 0 0", paddingLeft: 20 }}>
          {SITE_COPY.limitations.map((lim) => (
            <li key={lim} style={{ marginBottom: 6 }}>{lim}</li>
          ))}
        </ul>
      </section>

      {/* FAQ */}
      <section id="faq" className="section">
        <h2 className="section-title">Frequently Asked Questions</h2>
        <div className="grid-2" style={{ marginTop: 12 }}>
          {SITE_COPY.faq.map((item) => (
            <div key={item.q} className="card">
              <h3 style={{ margin: "0 0 6px", fontSize: "0.98rem" }}>{item.q}</h3>
              <p className="muted" style={{ margin: 0, fontSize: "0.86rem" }}>{item.a}</p>
            </div>
          ))}
        </div>
      </section>

      {/* Licence, Privacy & Takedown */}
      <section className="section" style={{ borderBottom: 0 }}>
        <h2 className="section-title">Licence, Privacy & Takedown</h2>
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
            <h3 style={{ margin: "0 0 6px", fontSize: "0.95rem" }}>Takedown & Misuse</h3>
            <p className="muted" style={{ margin: 0, fontSize: "0.84rem" }}>{SITE_COPY.legal.takedownContact}</p>
          </div>
        </div>
      </section>
    </div>
  );
}
