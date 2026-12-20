import { useState } from "react";
import { ChainGuardLogo } from "../components/ChainGuardLogo";
import { Paper3DStage } from "../components/Paper3DStage";
import "../styles/paper.css";
import {
  BIBTEX,
  CALIBRATION_DATA,
  COVERAGE_DATA,
  HYPOTHESES,
  LADDER_DATA,
  LLM_DATA,
  MISSING_DATA,
  PUBLICATION_FIGURES,
  VERIFIER_CASES,
  WALKTHROUGH_STAGES,
  type CalibrationMethod,
  type CoverageLevel,
  type HypothesisCategory,
  type LadderMode,
  type LlmModelId,
  type MissingLevel,
} from "./paperProtocolData";

type AuditView = "comp" | "fix";
type ShiftView = "perf" | "psi";
type ShiftWindow = "pre" | "post";

const COV_POINTS: { k: CoverageLevel; c: number; r: number }[] = [
  { k: "0.50", c: 0.5, r: 0.0073 },
  { k: "0.70", c: 0.7, r: 0.018 },
  { k: "0.90", c: 0.9, r: 0.0216 },
  { k: "0.9874", c: 0.9874, r: 0.0273 },
  { k: "1.00", c: 1.0, r: 0.0281 },
];

const CAL_KEYS: CalibrationMethod[] = ["raw", "temp", "platt", "iso", "fusion"];

export function PaperPage() {
  const [copiedBib, setCopiedBib] = useState(false);
  const [auditView, setAuditView] = useState<AuditView>("comp");
  const [ladderMode, setLadderMode] = useState<LadderMode>("main");
  const [selectedModelId, setSelectedModelId] = useState<string>("xgb-eng");
  const [shiftView, setShiftView] = useState<ShiftView>("perf");
  const [shiftWindow, setShiftWindow] = useState<ShiftWindow>("pre");
  const [calMethod, setCalMethod] = useState<CalibrationMethod>("platt");
  const [covLevel, setCovLevel] = useState<CoverageLevel>("0.50");
  const [missingLevel, setMissingLevel] = useState<MissingLevel>("0");
  const [llmModel, setLlmModel] = useState<LlmModelId>("pooled");
  const [hypFilter, setHypFilter] = useState<HypothesisCategory>("all");
  const [showFidelityDetails, setShowFidelityDetails] = useState(false);

  // Interactive Policy Gate Simulator state
  const [simProb, setSimProb] = useState<number>(0.82);
  const [simMissing, setSimMissing] = useState<number>(10);
  const [simDrift, setSimDrift] = useState<boolean>(false);

  // Interactive verify_report Claim Pruning Demo state
  const [verifierCaseId, setVerifierCaseId] = useState<"gemma" | "qwen">("gemma");
  const [verifierStage, setVerifierStage] = useState<"s2" | "s3">("s3");

  // Interactive 3D Paper Explorer state
  const [walkStep, setWalkStep] = useState<number>(0);
  const [isAutoPlaying, setIsAutoPlaying] = useState<boolean>(true);
  const [selectedFigId, setSelectedFigId] = useState<string>("fig0");
  const [figZoomed, setFigZoomed] = useState<boolean>(false);

  async function copyBibtex() {
    try {
      await navigator.clipboard.writeText(BIBTEX);
      setCopiedBib(true);
      setTimeout(() => setCopiedBib(false), 2000);
    } catch {
      setCopiedBib(false);
    }
  }

  function handleLadderModeChange(mode: LadderMode) {
    setLadderMode(mode);
    const list = LADDER_DATA[mode];
    if (list.length > 0) setSelectedModelId(list[0].id);
  }

  const ladderItems = LADDER_DATA[ladderMode];
  const selectedModel = ladderItems.find((item) => item.id === selectedModelId) ?? ladderItems[0];
  const maxScale = 0.75;
  const baseRatePct = (0.0569 / maxScale) * 100;

  const xForStep = (s: number) => 64 + ((s - 40) / 9) * 500;
  const x43 = xForStep(43);

  const calDatum = CALIBRATION_DATA[calMethod];
  const covDatum = COVERAGE_DATA[covLevel];
  const missDatum = MISSING_DATA[missingLevel];
  const xCov = (c: number) => 375 + ((c - 0.5) / 0.5) * 225;
  const yRisk = (r: number) => 205 - (r / 0.035) * 155;
  const covPathD = COV_POINTS.map(
    (pt, idx) => `${idx === 0 ? "M" : "L"} ${xCov(pt.c)} ${yRisk(pt.r)}`,
  ).join(" ");

  const llmDatum = LLM_DATA[llmModel];
  const filteredHypotheses = HYPOTHESES.filter((h) => hypFilter === "all" || h.cat === hypFilter);

  // Derived Policy Gate Simulator logic (exact protocol bounds)
  const inUncertaintyBand = simProb >= 0.25 && simProb <= 0.65;
  const overMissingCap = simMissing > 20;
  const gateAbstain = inUncertaintyBand || overMissingCap || simDrift;
  const gateDecision = gateAbstain
    ? "ABSTAIN · Human Triage"
    : simProb > 0.65
      ? "EMIT LEAD · High Illicit Risk"
      : "EMIT LEAD · Low Illicit Risk";

  const verifierCase = VERIFIER_CASES[verifierCaseId];
  const verifierUnsuppRate =
    verifierStage === "s3"
      ? "0.0000"
      : (
          verifierCase.sentences.filter((s) => !s.verified).length /
          verifierCase.sentences.length
        ).toFixed(4);

  return (
    <article className="tab-panel-enter" style={{ maxWidth: 1040, margin: "0 auto" }}>
      {/* Hero Header */}
      <section className="section">
        <div className="hero-glass">
          <div
            style={{
              display: "flex",
              justifyContent: "space-between",
              alignItems: "center",
              flexWrap: "wrap",
              gap: 10,
            }}
          >
            <span className="kicker">
              Pre-Registered Evaluation Protocol · DOI: 10.5281/zenodo.25442788 · v0.1.1-trace
            </span>
            <ChainGuardLogo size={38} variant="stamp" compact />
          </div>

          <h1
            style={{
              margin: "10px 0 10px",
              fontSize: "clamp(1.65rem, 3.6vw, 2.35rem)",
              lineHeight: 1.15,
            }}
          >
            Reliable by Design? A Leakage-Aware Temporal Evaluation, Calibration and Abstention
            Protocol for Bitcoin Transaction Risk Models
          </h1>

          <p className="muted" style={{ margin: "0 0 14px", fontSize: "0.95rem", maxWidth: "74ch" }}>
            Under strict chronological splits (<code className="mono">train 1–34</code>,{" "}
            <code className="mono">val 35–39</code>, <code className="mono">test 40–49</code>),
            tuned tabular trees beat Graph Neural Networks on Bitcoin transaction risk—until Step 43
            breaks every model without warning.
          </p>

          <p className="muted mono" style={{ margin: "0 0 14px", fontSize: "0.8rem" }}>
            Author: Rohit Yadav · Datasets: Elliptic, Elliptic++, BitcoinHeist · Non-commercial
            research &amp; negative-result benchmark
          </p>

          {/* Actions & Quick Navigation */}
          <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }} className="no-print">
            <a
              href="https://doi.org/10.5281/zenodo.25442788"
              target="_blank"
              rel="noreferrer"
              className="btn btn-primary btn-sm"
            >
              Zenodo Preprint ↗
            </a>
            <button type="button" className="btn btn-sm" onClick={() => window.print()}>
              Print / Save PDF
            </button>
            <button type="button" className="btn btn-sm" onClick={copyBibtex}>
              {copiedBib ? "Copied BibTeX ✓" : "Copy BibTeX"}
            </button>
            <a href="/downloads/main.tex" download="chainguard_trace_paper.tex" className="btn btn-sm">
              LaTeX
            </a>
            <a href="/downloads/main.md" download="chainguard_trace_paper.md" className="btn btn-sm">
              Markdown
            </a>
            <a href="/downloads/refs.bib" download="refs.bib" className="btn btn-sm">
              .bib
            </a>
            <a href="#sec-audit" className="btn btn-sm">01 Audit</a>
            <a href="#sec-ladder" className="btn btn-sm">02 Ladder</a>
            <a href="#sec-shift" className="btn btn-sm">03 Step 43</a>
            <a href="#sec-reliability" className="btn btn-sm">04 Reliability</a>
            <a href="#sec-reporting" className="btn btn-sm">05 Grounding</a>
            <a href="#sec-figures" className="btn btn-sm">06 Figures</a>
          </div>

          {/* Key Headline Metrics */}
          <div className="grid-3" style={{ marginTop: 18 }}>
            <div className="panel" style={{ padding: 14 }}>
              <div className="kicker">XGBoost Champion AP (E2)</div>
              <div className="paper-kpi-val" style={{ marginTop: 4 }}>
                0.6744
              </div>
              <div className="muted mono" style={{ fontSize: "0.78rem", marginTop: 4 }}>
                +0.2509 vs. GraphSAGE (0.4235)
              </div>
              <div className="paper-bar-track" aria-hidden="true">
                <div className="paper-bar-fill is-warn" style={{ width: "67.44%" }} />
              </div>
            </div>

            <div className="panel" style={{ padding: 14 }}>
              <div className="kicker">Post-Step-43 Collapse (E5)</div>
              <div className="paper-kpi-val" style={{ marginTop: 4 }}>
                0.8870 → 0.0387
              </div>
              <div className="muted mono" style={{ fontSize: "0.78rem", marginTop: 4 }}>
                0-step lead from feature-mean drift
              </div>
              <div className="paper-bar-track" aria-hidden="true">
                <div className="paper-bar-fill is-danger" style={{ width: "4.4%" }} />
              </div>
            </div>

            <div className="panel" style={{ padding: 14 }}>
              <div className="kicker">Verified LLM Unsupp. Rate (E14)</div>
              <div className="paper-kpi-val" style={{ marginTop: 4 }}>
                0.0000
              </div>
              <div className="muted mono" style={{ fontSize: "0.78rem", marginTop: 4 }}>
                Down from 1.0000 (S1) &amp; 0.9056 (S2)
              </div>
              <div className="paper-bar-track" aria-hidden="true">
                <div className="paper-bar-fill" style={{ width: "100%" }} />
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* INTERACTIVE 3D PAPER EXPLORER */}
      <section className="section no-print" aria-label="Interactive 3D paper explorer">
        <div className="hero-glass" style={{ padding: "clamp(18px, 3vw, 28px)" }}>
          <div
            style={{
              display: "flex",
              justifyContent: "space-between",
              alignItems: "flex-end",
              flexWrap: "wrap",
              gap: 12,
              marginBottom: 14,
            }}
          >
            <div>
              <span className="kicker">Interactive 3D Paper Explorer · Drag to Orbit</span>
              <h2 className="section-title" style={{ marginTop: 4, marginBottom: 0 }}>
                {WALKTHROUGH_STAGES[walkStep].title}
              </h2>
            </div>

            <div style={{ display: "flex", gap: 6, flexWrap: "wrap" }}>
              <button
                type="button"
                className="btn btn-sm"
                onClick={() =>
                  setWalkStep((s) => (s - 1 + WALKTHROUGH_STAGES.length) % WALKTHROUGH_STAGES.length)
                }
              >
                ← Prev
              </button>
              <button
                type="button"
                className={`btn btn-sm ${isAutoPlaying ? "btn-primary" : ""}`}
                aria-pressed={isAutoPlaying}
                onClick={() => setIsAutoPlaying((v) => !v)}
              >
                {isAutoPlaying ? "Pause 3D Orbit" : "Auto-Orbit 3D"}
              </button>
              <button
                type="button"
                className="btn btn-sm"
                onClick={() => setWalkStep((s) => (s + 1) % WALKTHROUGH_STAGES.length)}
              >
                Next →
              </button>
            </div>
          </div>

          {/* Compact 5-Stage Pill Switcher */}
          <div
            role="tablist"
            aria-label="3D protocol stages"
            style={{ display: "flex", gap: 6, flexWrap: "wrap", marginBottom: 14 }}
          >
            {WALKTHROUGH_STAGES.map((st, idx) => (
              <button
                key={st.step}
                type="button"
                role="tab"
                aria-selected={walkStep === idx}
                className={`btn btn-sm ${walkStep === idx ? "btn-primary" : ""}`}
                onClick={() => setWalkStep(idx)}
              >
                {st.shortTitle}
              </button>
            ))}
          </div>

          {/* Full-Width 3D Canvas Stage */}
          <div className="paper-chart-wrap" style={{ padding: 0, overflow: "hidden" }}>
            <Paper3DStage stage={walkStep} isPlaying={isAutoPlaying} />
          </div>

          {/* Clean Summary & Formula Footer */}
          <div
            style={{
              display: "grid",
              gridTemplateColumns: "minmax(0, 1.5fr) minmax(0, 1fr)",
              gap: 16,
              alignItems: "center",
              marginTop: 14,
            }}
          >
            <div>
              <p className="muted" style={{ margin: 0, fontSize: "0.92rem", lineHeight: 1.55 }}>
                {WALKTHROUGH_STAGES[walkStep].plainSummary}
              </p>
              <div className="paper-formula-box" style={{ display: "inline-block" }}>
                {WALKTHROUGH_STAGES[walkStep].formula}
              </div>
            </div>

            <div
              className="panel"
              style={{
                padding: 12,
                display: "flex",
                justifyContent: "space-between",
                alignItems: "center",
                gap: 10,
                flexWrap: "wrap",
              }}
            >
              <div>
                <div className="kicker">{WALKTHROUGH_STAGES[walkStep].takeawayLabel}</div>
                <div className="mono" style={{ fontSize: "0.86rem", fontWeight: 500, marginTop: 3 }}>
                  {WALKTHROUGH_STAGES[walkStep].takeawayValue}
                </div>
              </div>
              <a href={WALKTHROUGH_STAGES[walkStep].anchor} className="btn btn-sm">
                Deep-Dive ↓
              </a>
            </div>
          </div>
        </div>
      </section>

      {/* SECTION 01: DATA AUDIT & LEAKAGE REMEDIATION */}
      <section id="sec-audit" className="section">
        <div
          style={{
            display: "flex",
            justifyContent: "space-between",
            alignItems: "flex-end",
            flexWrap: "wrap",
            gap: 12,
            marginBottom: 14,
          }}
        >
          <div>
            <span className="kicker">01 · Data Audit &amp; Leakage Remediation</span>
            <h2 className="section-title" style={{ marginTop: 4, marginBottom: 4 }}>
              Benchmarks leak future structure before a single model trains
            </h2>
            <p className="muted" style={{ margin: 0, maxWidth: "72ch", fontSize: "0.92rem" }}>
              Clean-HEAD checks verified zero duplicate IDs, self-loops, or cross-step edges across
              Elliptic (<code className="mono">203,769</code> txs), Elliptic++ (
              <code className="mono">1,268,260</code> actor rows), and BitcoinHeist (
              <code className="mono">2,916,697</code> rows). To prevent leakage (Decision D-26),
              unknown Elliptic nodes (77.15%) are excluded, scalers/calibrators fit strictly on
              train/val steps, and Elliptic++ actor models drop{" "}
              <code className="mono">26,789</code> overlapping address rows.
            </p>
          </div>

          <div className="btn-row no-print" role="group" aria-label="Audit view selector" style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
            <button
              type="button"
              className={`btn btn-sm ${auditView === "comp" ? "btn-primary" : ""}`}
              aria-pressed={auditView === "comp"}
              onClick={() => setAuditView("comp")}
            >
              Class &amp; Unknown Share
            </button>
            <button
              type="button"
              className={`btn btn-sm ${auditView === "fix" ? "btn-primary" : ""}`}
              aria-pressed={auditView === "fix"}
              onClick={() => setAuditView("fix")}
            >
              Before vs. After Leakage Fix
            </button>
          </div>
        </div>

        <div className="paper-split">
          <div className="paper-chart-wrap">
            <div className="muted mono" style={{ fontSize: "0.78rem", marginBottom: 8 }}>
              {auditView === "comp"
                ? "Dataset Label Composition & Unknown Share (%)"
                : "Average Precision Before (Pre-849b901) vs. After Clean-HEAD Remediation"}
            </div>
            <svg viewBox="0 0 640 265" role="img" aria-label="Dataset audit chart">
              {auditView === "comp" ? (
                <>
                  {[0, 25, 50, 75, 100].map((pct) => {
                    const y = 210 - (pct / 100) * 165;
                    return (
                      <g key={pct}>
                        <line
                          x1={56}
                          y1={y}
                          x2={600}
                          y2={y}
                          className={pct === 0 ? "paper-svg-base" : "paper-svg-grid"}
                        />
                        <text x={48} y={y + 4} textAnchor="end" className="paper-svg-tick">
                          {pct}%
                        </text>
                      </g>
                    );
                  })}
                  {[
                    { title: "Elliptic", meta: "203,769 txs", focal: 22.85, ctx: 77.15, excl: 0 },
                    { title: "Elliptic++ Actors", meta: "1.27M rows", focal: 28.34, ctx: 69.55, excl: 2.11 },
                    { title: "BitcoinHeist", meta: "2.92M rows", focal: 2.56, ctx: 97.44, excl: 0 },
                  ].map((g, idx) => {
                    const x = 92 + idx * 162;
                    const w = 94;
                    const hF = (g.focal / 100) * 165;
                    const hE = (g.excl / 100) * 165;
                    const hC = (g.ctx / 100) * 165;
                    const yF = 210 - hF;
                    const yE = yF - hE;
                    const yC = yE - hC;
                    return (
                      <g key={g.title}>
                        <rect x={x} y={yF} width={w} height={Math.max(hF, 3)} fill="var(--fg-silver)" />
                        {hE > 0 && (
                          <rect x={x} y={yE} width={w} height={Math.max(hE, 3)} fill="var(--warn)" />
                        )}
                        <rect x={x} y={yC} width={w} height={hC} fill="var(--glass-alt)" stroke="var(--glass-border)" />
                        <text x={x + w / 2} y={232} textAnchor="middle" className="paper-svg-label">
                          {g.title}
                        </text>
                        <text x={x + w / 2} y={248} textAnchor="middle" className="paper-svg-tick">
                          ({g.meta})
                        </text>
                      </g>
                    );
                  })}
                  <rect x={440} y={12} width={11} height={11} fill="var(--glass-alt)" stroke="var(--glass-border)" />
                  <text x={457} y={22} className="paper-svg-tick">Unknown / White</text>
                  <rect x={440} y={30} width={11} height={11} fill="var(--warn)" />
                  <text x={457} y={40} className="paper-svg-warn">Overlap Excluded (26,789)</text>
                  <rect x={440} y={48} width={11} height={11} fill="var(--fg-silver)" />
                  <text x={457} y={58} className="paper-svg-label">Retained / Ransomware</text>
                </>
              ) : (
                <>
                  {[0, 0.1, 0.2, 0.3, 0.4].map((v) => {
                    const y = 210 - (v / 0.4) * 165;
                    return (
                      <g key={v}>
                        <line
                          x1={56}
                          y1={y}
                          x2={600}
                          y2={y}
                          className={v === 0 ? "paper-svg-base" : "paper-svg-grid"}
                        />
                        <text x={48} y={y + 4} textAnchor="end" className="paper-svg-tick">
                          {v.toFixed(1)}
                        </text>
                      </g>
                    );
                  })}
                  {[
                    { name: "E13 Actor XGBoost (Disjoint)", before: 0.3358, after: 0.2693 },
                    { name: "E2 Logistic Regression (Native)", before: 0.2103, after: 0.2086 },
                  ].map((p, idx) => {
                    const cx = 175 + idx * 240;
                    const hB = (p.before / 0.4) * 165;
                    const hA = (p.after / 0.4) * 165;
                    return (
                      <g key={p.name}>
                        <rect x={cx - 56} y={210 - hB} width={50} height={hB} fill="var(--fg-muted)" />
                        <text x={cx - 31} y={210 - hB - 6} textAnchor="middle" className="paper-svg-tick">
                          {p.before.toFixed(4)}
                        </text>
                        <rect x={cx + 6} y={210 - hA} width={50} height={hA} fill="var(--warn)" />
                        <text x={cx + 31} y={210 - hA - 6} textAnchor="middle" className="paper-svg-warn">
                          {p.after.toFixed(4)}
                        </text>
                        <text x={cx} y={236} textAnchor="middle" className="paper-svg-label">
                          {p.name}
                        </text>
                      </g>
                    );
                  })}
                  <rect x={430} y={14} width={11} height={11} fill="var(--fg-muted)" />
                  <text x={447} y={24} className="paper-svg-tick">Before (Pre-849b901)</text>
                  <rect x={430} y={32} width={11} height={11} fill="var(--warn)" />
                  <text x={447} y={42} className="paper-svg-warn">After (Clean-HEAD)</text>
                </>
              )}
            </svg>
          </div>

          <div className="card">
            <span className="kicker">Audit Remediation Summary</span>
            {auditView === "comp" ? (
              <>
                <p style={{ margin: "10px 0 14px", fontSize: "0.9rem" }}>
                  In Elliptic, <strong>157,205 of 203,769</strong> transactions (77.15%) carry an
                  unknown label (<code className="mono">-1</code>). Excluding them yields{" "}
                  <strong>11,184</strong> labeled test transactions across steps 40–49 (636 illicit,
                  base rate <strong>0.0569</strong>).
                </p>
                <div className="panel" style={{ padding: 12 }}>
                  <div className="kicker">Elliptic++ Overlapping Rows Excluded</div>
                  <div className="paper-kpi-val" style={{ marginTop: 4 }}>
                    26,789
                  </div>
                  <div className="muted mono" style={{ fontSize: "0.78rem", marginTop: 4 }}>
                    8,222 val + 18,567 test across 61,487 multi-step addresses
                  </div>
                </div>
              </>
            ) : (
              <>
                <p style={{ margin: "10px 0 14px", fontSize: "0.9rem" }}>
                  Enforcing address-disjoint splits and <code className="mono">preserve_nan</code>{" "}
                  remediation exposed previously inflated actor performance: <strong>E13 Actor XGBoost</strong>{" "}
                  dropped from <strong>0.3358</strong> to <strong>0.2693</strong>, while{" "}
                  <strong>E2 LogReg</strong> shifted from 0.2103 to 0.2086.
                </p>
                <div className="panel" style={{ padding: 12 }}>
                  <div className="kicker">E13 Actor XGBoost Leakage Drop</div>
                  <div className="paper-kpi-val" style={{ marginTop: 4 }}>
                    −0.0665 AP
                  </div>
                  <div className="muted mono" style={{ fontSize: "0.78rem", marginTop: 4 }}>
                    0.3358 (pre-fix) → 0.2693 (Clean-HEAD address-disjoint)
                  </div>
                </div>
              </>
            )}
          </div>
        </div>

        <div className="paper-timeline" aria-label="Chronological split structure across 49 steps">
          <div className="paper-timeline-seg">
            <span className="mono" style={{ fontSize: "0.82rem", fontWeight: 500 }}>
              T_train: Steps 1–34
            </span>
            <span className="muted mono" style={{ fontSize: "0.74rem" }}>
              Fit models &amp; scalers only
            </span>
          </div>
          <div className="paper-timeline-seg val">
            <span className="mono" style={{ fontSize: "0.82rem", fontWeight: 500 }}>
              T_val: 35–39
            </span>
            <span className="muted mono" style={{ fontSize: "0.74rem" }}>
              Platt / Isotonic &amp; thresholds
            </span>
          </div>
          <div className="paper-timeline-seg pre">
            <span className="mono" style={{ fontSize: "0.82rem", fontWeight: 500 }}>
              40–42
            </span>
            <span className="muted mono" style={{ fontSize: "0.74rem" }}>
              Pre-shift (0.8870 AP)
            </span>
          </div>
          <div className="paper-timeline-seg post">
            <span className="mono" style={{ fontSize: "0.82rem", fontWeight: 500 }}>
              43–49: Post-shift
            </span>
            <span className="muted mono" style={{ fontSize: "0.74rem" }}>
              Collapse (0.0387 AP) · n = 11,184
            </span>
          </div>
        </div>
      </section>

      {/* SECTION 02: BENCHMARK LADDER (H1, H2) */}
      <section id="sec-ladder" className="section">
        <div
          style={{
            display: "flex",
            justifyContent: "space-between",
            alignItems: "flex-end",
            flexWrap: "wrap",
            gap: 12,
            marginBottom: 14,
          }}
        >
          <div>
            <span className="kicker">02 · Tabular vs. Graph &amp; Hybrid Models (H1, H2)</span>
            <h2 className="section-title" style={{ marginTop: 4, marginBottom: 4 }}>
              Tuned tabular trees outperform static and temporal-gated GNNs
            </h2>
            <p className="muted" style={{ margin: 0, maxWidth: "72ch", fontSize: "0.92rem" }}>
              Tuned XGBoost (<code className="mono">0.6744</code> engineered,{" "}
              <code className="mono">0.6719</code> native) beat bidirectional GraphSAGE (
              <code className="mono">0.4235 ± 0.0365</code>) by 25+ AP points (H1 refuted).
              Temporal hybrid gating (<code className="mono">0.5248 ± 0.0533</code>) beat static
              no-temporal (<code className="mono">0.5246 ± 0.0499</code>) on 0/4 rolling windows
              (H2 not supported). Click any row below to inspect.
            </p>
          </div>

          <div className="no-print" role="group" aria-label="Benchmark view selector" style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
            <button
              type="button"
              className={`btn btn-sm ${ladderMode === "main" ? "btn-primary" : ""}`}
              aria-pressed={ladderMode === "main"}
              onClick={() => handleLadderModeChange("main")}
            >
              Elliptic Ladder
            </button>
            <button
              type="button"
              className={`btn btn-sm ${ladderMode === "ablation" ? "btn-primary" : ""}`}
              aria-pressed={ladderMode === "ablation"}
              onClick={() => handleLadderModeChange("ablation")}
            >
              E6 Hybrid Ablations
            </button>
            <button
              type="button"
              className={`btn btn-sm ${ladderMode === "transfer" ? "btn-primary" : ""}`}
              aria-pressed={ladderMode === "transfer"}
              onClick={() => handleLadderModeChange("transfer")}
            >
              Elliptic++ &amp; Heist
            </button>
          </div>
        </div>

        <div className="paper-split">
          <div className="card" style={{ padding: 14 }}>
            <div className="muted mono" style={{ fontSize: "0.76rem", marginBottom: 8 }}>
              Dashed vertical line marks 0.0569 Elliptic test base rate · 5 seeds [42..46]
            </div>
            <div className="paper-ladder" role="listbox" aria-label="Model benchmark results">
              {ladderItems.map((item) => {
                const pct = Math.min(100, (item.ap / maxScale) * 100);
                const isSel = item.id === selectedModel.id;
                return (
                  <button
                    key={item.id}
                    type="button"
                    className={`paper-ladder-row ${isSel ? "is-selected" : ""}`}
                    role="option"
                    aria-selected={isSel}
                    onClick={() => setSelectedModelId(item.id)}
                  >
                    <span style={{ fontSize: "0.86rem", fontWeight: 500 }}>{item.name}</span>
                    <span className="paper-ladder-track">
                      <span
                        className={`paper-ladder-fill ${item.role}`}
                        style={{ width: `${pct.toFixed(2)}%` }}
                      />
                      <span
                        className="paper-ladder-baserate"
                        style={{ left: `${baseRatePct.toFixed(2)}%` }}
                        title="Elliptic test base rate 0.0569"
                      />
                    </span>
                    <span className="mono" style={{ textAlign: "right", fontSize: "0.82rem" }}>
                      {item.label}
                    </span>
                  </button>
                );
              })}
            </div>
          </div>

          <div className="card">
            <span className="badge badge-muted">Suite {selectedModel.suite}</span>
            <h3 style={{ margin: "10px 0 8px", fontSize: "1.15rem", fontWeight: 500 }}>
              {selectedModel.name}
            </h3>
            <div className="panel" style={{ padding: 12, marginBottom: 12 }}>
              <div className="kicker">
                {selectedModel.id === "tr-heist"
                  ? "Precision-Recall AUC"
                  : "Average Precision (AP)"}
              </div>
              <div className="paper-kpi-val" style={{ marginTop: 4 }}>
                {selectedModel.std !== null
                  ? `${selectedModel.ap.toFixed(4)} ± ${selectedModel.std.toFixed(4)}`
                  : selectedModel.ap.toFixed(4)}
              </div>
              <div className="muted mono" style={{ fontSize: "0.78rem", marginTop: 4 }}>
                F1: {selectedModel.f1} · Test Base Rate:{" "}
                {selectedModel.id === "tr-actor"
                  ? "0.0595"
                  : selectedModel.id === "tr-heist"
                    ? "0.0256"
                    : "0.0569"}
              </div>
            </div>
            <p className="muted" style={{ margin: 0, fontSize: "0.9rem" }}>
              {selectedModel.notes}
            </p>
          </div>
        </div>
      </section>

      {/* SECTION 03: STEP-43 COLLAPSE & DRIFT BLINDNESS */}
      <section id="sec-shift" className="section">
        <div
          style={{
            display: "flex",
            justifyContent: "space-between",
            alignItems: "flex-end",
            flexWrap: "wrap",
            gap: 12,
            marginBottom: 14,
          }}
        >
          <div>
            <span className="kicker">03 · Step-43 Collapse &amp; Drift Lead-Time Audit (E5, H3)</span>
            <h2 className="section-title" style={{ marginTop: 4, marginBottom: 4 }}>
              All models collapse after Step 43—and feature drift never fires first
            </h2>
            <p className="muted" style={{ margin: 0, maxWidth: "72ch", fontSize: "0.92rem" }}>
              Across steps 40–42, native XGBoost holds <code className="mono">0.8870</code> AP
              (Random Forest <code className="mono">0.8789</code>). At step 43, AP plunges to{" "}
              <code className="mono">0.0387</code>—below the <code className="mono">0.0569</code>{" "}
              base rate. Feature-mean drift stays silent (<code className="mono">None</code>), while
              Score PSI crosses <code className="mono">0.25</code> only at step 43 (0-step lead).
            </p>
          </div>

          <div className="no-print" role="group" aria-label="Step-43 regime inspection" style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
            <button
              type="button"
              className={`btn btn-sm ${shiftView === "perf" ? "btn-primary" : ""}`}
              aria-pressed={shiftView === "perf"}
              onClick={() => setShiftView("perf")}
            >
              AP Collapse (E5)
            </button>
            <button
              type="button"
              className={`btn btn-sm ${shiftView === "psi" ? "btn-primary" : ""}`}
              aria-pressed={shiftView === "psi"}
              onClick={() => setShiftView("psi")}
            >
              Drift Lead-Time (H3)
            </button>
          </div>
        </div>

        <div className="paper-split">
          <div className="paper-chart-wrap">
            <svg
              viewBox="0 0 640 280"
              role="img"
              aria-label="Step 43 performance collapse and drift alert chart"
            >
              {shiftWindow === "pre" ? (
                <rect
                  x={xForStep(40)}
                  y={22}
                  width={x43 - xForStep(40)}
                  height={212}
                  fill="var(--ok-bg)"
                />
              ) : (
                <rect
                  x={x43}
                  y={22}
                  width={xForStep(49) - x43}
                  height={212}
                  fill="var(--danger-bg)"
                />
              )}

              <line
                x1={x43}
                y1={22}
                x2={x43}
                y2={234}
                stroke="var(--fg)"
                strokeWidth={1.5}
                strokeDasharray="4 3"
              />
              <text x={x43 + 6} y={36} className="paper-svg-label">
                Step 43 Shift (Collapse)
              </text>

              {[40, 41, 42, 43, 44, 45, 46, 47, 48, 49].map((s) => (
                <text key={s} x={xForStep(s)} y={256} textAnchor="middle" className="paper-svg-tick">
                  {s}
                </text>
              ))}
              <text
                x={(xForStep(40) + xForStep(49)) / 2}
                y={274}
                textAnchor="middle"
                className="paper-svg-tick"
              >
                Elliptic Test Time Step
              </text>

              {shiftView === "perf" ? (
                <>
                  {[0, 0.25, 0.5, 0.75, 1.0].map((v) => {
                    const y = 234 - v * 195;
                    return (
                      <g key={v}>
                        <line
                          x1={56}
                          y1={y}
                          x2={580}
                          y2={y}
                          className={v === 0 ? "paper-svg-base" : "paper-svg-grid"}
                        />
                        <text x={48} y={y + 4} textAnchor="end" className="paper-svg-tick">
                          {v.toFixed(2)}
                        </text>
                      </g>
                    );
                  })}
                  <line
                    x1={56}
                    y1={234 - 0.0569 * 195}
                    x2={580}
                    y2={234 - 0.0569 * 195}
                    stroke="var(--fg-muted)"
                    strokeWidth={1.2}
                    strokeDasharray="3 3"
                  />
                  <text
                    x={576}
                    y={234 - 0.0569 * 195 - 5}
                    textAnchor="end"
                    className="paper-svg-tick"
                  >
                    Base rate 0.0569
                  </text>
                  <path
                    d={`M ${xForStep(40)} ${234 - 0.8789 * 195} L ${x43} ${234 - 0.8789 * 195} L ${x43} ${234 - 0.0488 * 195} L ${xForStep(49)} ${234 - 0.0488 * 195}`}
                    fill="none"
                    stroke="var(--fg-muted)"
                    strokeWidth={1.6}
                  />
                  <path
                    d={`M ${xForStep(40)} ${234 - 0.887 * 195} L ${x43} ${234 - 0.887 * 195} L ${x43} ${234 - 0.0387 * 195} L ${xForStep(49)} ${234 - 0.0387 * 195}`}
                    fill="none"
                    stroke="var(--warn)"
                    strokeWidth={2.8}
                  />
                  <circle cx={xForStep(49)} cy={234 - 0.0387 * 195} r={4.5} fill="var(--warn)" />
                  <text x={xForStep(40) + 8} y={234 - 0.887 * 195 - 8} className="paper-svg-warn">
                    XGBoost Pre-Shift 0.8870 (RF 0.8789)
                  </text>
                  <text
                    x={xForStep(49)}
                    y={234 - 0.0387 * 195 - 14}
                    textAnchor="end"
                    className="paper-svg-warn"
                  >
                    Post-Shift AP 0.0387
                  </text>
                </>
              ) : (
                <>
                  {[0, 0.15, 0.25, 0.4].map((v) => {
                    const y = 234 - (v / 0.45) * 195;
                    return (
                      <g key={v}>
                        <line
                          x1={56}
                          y1={y}
                          x2={580}
                          y2={y}
                          className={v === 0 ? "paper-svg-base" : "paper-svg-grid"}
                        />
                        <text x={48} y={y + 4} textAnchor="end" className="paper-svg-tick">
                          {v.toFixed(2)}
                        </text>
                      </g>
                    );
                  })}
                  <line
                    x1={56}
                    y1={234 - (0.25 / 0.45) * 195}
                    x2={580}
                    y2={234 - (0.25 / 0.45) * 195}
                    stroke="var(--danger)"
                    strokeWidth={1.3}
                    strokeDasharray="4 3"
                  />
                  <text
                    x={576}
                    y={234 - (0.25 / 0.45) * 195 - 6}
                    textAnchor="end"
                    className="paper-svg-danger"
                  >
                    Alert Threshold PSI = 0.25
                  </text>
                  <path
                    d={`M ${xForStep(40)} ${234 - (0.04 / 0.45) * 195} L ${xForStep(49)} ${234 - (0.04 / 0.45) * 195}`}
                    fill="none"
                    stroke="var(--fg-silver)"
                    strokeWidth={2}
                  />
                  <text
                    x={xForStep(49)}
                    y={234 - (0.04 / 0.45) * 195 + 16}
                    textAnchor="end"
                    className="paper-svg-label"
                  >
                    Feature-Mean Drift (first_alert = None)
                  </text>
                  <path
                    d={`M ${xForStep(40)} ${234 - (0.06 / 0.45) * 195} L ${xForStep(42)} ${234 - (0.06 / 0.45) * 195} L ${x43} ${234 - (0.28 / 0.45) * 195} L ${xForStep(49)} ${234 - (0.36 / 0.45) * 195}`}
                    fill="none"
                    stroke="var(--warn)"
                    strokeWidth={2.8}
                  />
                  <circle cx={x43} cy={234 - (0.28 / 0.45) * 195} r={5} fill="var(--warn)" />
                  <text x={x43 + 8} y={234 - (0.28 / 0.45) * 195 - 10} className="paper-svg-warn">
                    Score PSI Alert at Step 43 (0-step lead)
                  </text>
                </>
              )}
            </svg>
          </div>

          <div className="card">
            <span className="kicker">Inspect Regime Window</span>
            <div style={{ display: "flex", gap: 8, flexWrap: "wrap", margin: "10px 0 12px" }}>
              <button
                type="button"
                className={`btn btn-sm ${shiftWindow === "pre" ? "btn-primary" : ""}`}
                aria-pressed={shiftWindow === "pre"}
                onClick={() => setShiftWindow("pre")}
              >
                Pre-Shift (40–42)
              </button>
              <button
                type="button"
                className={`btn btn-sm ${shiftWindow === "post" ? "btn-primary" : ""}`}
                aria-pressed={shiftWindow === "post"}
                onClick={() => setShiftWindow("post")}
              >
                Post-Shift (43–49)
              </button>
            </div>
            <div className="panel" style={{ padding: 12, marginBottom: 12 }}>
              <div className="kicker">
                {shiftWindow === "pre"
                  ? "Native XGBoost Regime AP (40–42)"
                  : "Native XGBoost Regime AP (43–49)"}
              </div>
              <div className="paper-kpi-val" style={{ marginTop: 4 }}>
                {shiftWindow === "pre" ? "0.8870" : "0.0387"}
              </div>
              <div className="muted mono" style={{ fontSize: "0.78rem", marginTop: 4 }}>
                {shiftWindow === "pre"
                  ? "Random Forest: 0.8789 · Pre-shift ECE: 0.0349"
                  : "Random Forest: 0.0488 · Post-shift ECE: 0.0567"}
              </div>
            </div>
            <p className="muted" style={{ margin: 0, fontSize: "0.9rem" }}>
              {shiftWindow === "pre"
                ? "During steps 40–42, both tree ensembles separate illicit transactions cleanly while Feature-Mean Drift remains silent. At step 43, Score PSI breaches 0.25 simultaneously with the collapse."
                : "After step 43, model AP drops below the 0.0569 base rate. Feature-Mean Drift never triggers (first_alert_step = None), showing covariate mean checks fail to anticipate label-shift regimes."}
            </p>
          </div>
        </div>
      </section>

      {/* SECTION 04: INTERACTIVE RELIABILITY LAB (H4, H5) */}
      <section id="sec-reliability" className="section">
        <span className="kicker">04 · Calibration, Selective Abstention &amp; Stress Testing (H4, H5)</span>
        <h2 className="section-title" style={{ marginTop: 4 }}>
          Interactive Reliability Lab: Calibration, Abstention &amp; Missingness
        </h2>
        <p className="muted" style={{ margin: "0 0 16px", maxWidth: "74ch", fontSize: "0.92rem" }}>
          Validation-fitted Platt scaling (<code className="mono">0.0242</code> ECE) and Isotonic
          regression (<code className="mono">0.0183</code>) cut uncalibrated ECE (
          <code className="mono">0.0479</code>) by more than half, while{" "}
          <code className="mono">StateAwareFusion</code> reaches <code className="mono">0.0174</code>.
          Selective abstention inside <code className="mono">[0.25, 0.65]</code> or above 20%
          missingness lowers selective risk from <code className="mono">0.0281</code> to{" "}
          <code className="mono">0.0073</code> at <code className="mono">0.50</code> coverage.
        </p>

        <div className="paper-split">
          <div style={{ display: "flex", flexDirection: "column", gap: 14 }}>
            <div className="card" style={{ padding: 14 }}>
              <div className="kicker" style={{ marginBottom: 8 }}>
                1. Select Calibration Method (E7 / E9)
              </div>
              <div style={{ display: "flex", gap: 6, flexWrap: "wrap", marginBottom: 14 }}>
                {(
                  [
                    ["raw", "Uncalibrated"],
                    ["temp", "Temp. Scaling"],
                    ["platt", "Platt Scaling"],
                    ["iso", "Isotonic"],
                    ["fusion", "StateAwareFusion"],
                  ] as [CalibrationMethod, string][]
                ).map(([id, label]) => (
                  <button
                    key={id}
                    type="button"
                    className={`btn btn-sm ${calMethod === id ? "btn-primary" : ""}`}
                    aria-pressed={calMethod === id}
                    onClick={() => setCalMethod(id)}
                  >
                    {label}
                  </button>
                ))}
              </div>

              <div className="paper-chart-wrap">
                <svg
                  viewBox="0 0 640 240"
                  role="img"
                  aria-label="Calibration ECE and Selective Risk chart"
                >
                  {/* Panel A: Calibration ECE */}
                  <text x={45} y={16} className="paper-svg-label">
                    Calibration ECE (Lower Better)
                  </text>
                  {[0, 0.025, 0.05].map((v) => {
                    const y = 205 - (v / 0.055) * 155;
                    return (
                      <g key={v}>
                        <line
                          x1={45}
                          y1={y}
                          x2={290}
                          y2={y}
                          className={v === 0 ? "paper-svg-base" : "paper-svg-grid"}
                        />
                        <text x={40} y={y + 4} textAnchor="end" className="paper-svg-tick">
                          {v.toFixed(3)}
                        </text>
                      </g>
                    );
                  })}
                  {CAL_KEYS.map((k, idx) => {
                    const d = CALIBRATION_DATA[k];
                    const x = 58 + idx * 46;
                    const h = (d.ece / 0.055) * 155;
                    const isSel = k === calMethod;
                    return (
                      <g key={k}>
                        <rect
                          x={x}
                          y={205 - h}
                          width={32}
                          height={h}
                          fill={isSel ? "var(--warn)" : "var(--fg-muted)"}
                        />
                        <text
                          x={x + 16}
                          y={205 - h - 5}
                          textAnchor="middle"
                          className={isSel ? "paper-svg-warn" : "paper-svg-tick"}
                        >
                          {d.ece.toFixed(4)}
                        </text>
                        <text
                          x={x + 16}
                          y={224}
                          textAnchor="middle"
                          className={isSel ? "paper-svg-label" : "paper-svg-tick"}
                        >
                          {d.short}
                        </text>
                      </g>
                    );
                  })}

                  {/* Panel B: Selective Risk vs Coverage */}
                  <text x={360} y={16} className="paper-svg-label">
                    Selective Risk vs. Coverage (E8)
                  </text>
                  {[0, 0.015, 0.03].map((v) => {
                    const y = 205 - (v / 0.035) * 155;
                    return (
                      <g key={v}>
                        <line
                          x1={360}
                          y1={y}
                          x2={615}
                          y2={y}
                          className={v === 0 ? "paper-svg-base" : "paper-svg-grid"}
                        />
                        <text x={354} y={y + 4} textAnchor="end" className="paper-svg-tick">
                          {v.toFixed(3)}
                        </text>
                      </g>
                    );
                  })}
                  <line
                    x1={360}
                    y1={yRisk(0.0281)}
                    x2={615}
                    y2={yRisk(0.0281)}
                    stroke="var(--fg-muted)"
                    strokeWidth={1.4}
                    strokeDasharray="4 3"
                  />
                  <text x={615} y={yRisk(0.0281) - 6} textAnchor="end" className="paper-svg-tick">
                    Always Predict 0.0281
                  </text>
                  <path d={covPathD} fill="none" stroke="var(--fg-silver)" strokeWidth={2.2} />
                  {COV_POINTS.map((pt) => {
                    const cx = xCov(pt.c);
                    const cy = yRisk(pt.r);
                    const isSel = pt.k === covLevel;
                    return (
                      <g key={pt.k}>
                        <circle
                          cx={cx}
                          cy={cy}
                          r={isSel ? 6 : 3.5}
                          fill={isSel ? "var(--warn)" : "var(--fg-silver)"}
                          stroke="var(--bg)"
                          strokeWidth={1.5}
                        />
                        {isSel && (
                          <text
                            x={cx}
                            y={cy - 10}
                            textAnchor={pt.c > 0.85 ? "end" : "start"}
                            className="paper-svg-warn"
                          >
                            {pt.k} cov → {pt.r.toFixed(4)}
                          </text>
                        )}
                      </g>
                    );
                  })}
                  {[0.5, 0.75, 1.0].map((c) => (
                    <text key={c} x={xCov(c)} y={224} textAnchor="middle" className="paper-svg-tick">
                      {c.toFixed(2)}
                    </text>
                  ))}
                </svg>
              </div>

              <div className="kicker" style={{ marginTop: 14, marginBottom: 8 }}>
                2. Selective Abstention Operating Coverage (E8 · 500-block bootstrap)
              </div>
              <div style={{ display: "flex", gap: 6, flexWrap: "wrap" }}>
                {(
                  [
                    ["0.50", "0.50 Cov (H4 Supported)"],
                    ["0.70", "0.70 Cov"],
                    ["0.90", "0.90 Cov"],
                    ["0.9874", "0.9874 Operating"],
                    ["1.00", "1.00 Always Predict"],
                  ] as [CoverageLevel, string][]
                ).map(([lvl, label]) => (
                  <button
                    key={lvl}
                    type="button"
                    className={`btn btn-sm ${covLevel === lvl ? "btn-primary" : ""}`}
                    aria-pressed={covLevel === lvl}
                    onClick={() => setCovLevel(lvl)}
                  >
                    {label}
                  </button>
                ))}
              </div>
            </div>
          </div>

          <div className="card" style={{ display: "flex", flexDirection: "column", gap: 12 }}>
            <span className="kicker">Live Reliability Readout</span>

            <div className="panel" style={{ padding: 12 }}>
              <div className="kicker">{calDatum.label}</div>
              <div className="paper-kpi-val" style={{ marginTop: 4 }}>
                {calDatum.ece.toFixed(4)} ECE
              </div>
              <div className="muted mono" style={{ fontSize: "0.78rem", marginTop: 4 }}>
                {calDatum.brier !== null ? `Brier ${calDatum.brier.toFixed(4)} · ` : ""}
                {calDatum.note}
              </div>
            </div>

            <div className="panel" style={{ padding: 12 }}>
              <div className="kicker">Selective Risk at {covLevel} Coverage (E8)</div>
              <div className="paper-kpi-val" style={{ marginTop: 4 }}>
                {covDatum.risk.toFixed(4)}
              </div>
              <div className="muted mono" style={{ fontSize: "0.78rem", marginTop: 4 }}>
                {covDatum.verdict} · {covDatum.ci}
              </div>
            </div>

            <div style={{ borderTop: "1px solid var(--glass-border)", paddingTop: 12 }}>
              <div className="kicker" style={{ marginBottom: 8 }}>
                3. Missing-Attribute Stress Sweep (E15)
              </div>
              <div style={{ display: "flex", gap: 6, flexWrap: "wrap", marginBottom: 10 }}>
                {(
                  [
                    ["0", "0% Clean"],
                    ["10", "10%"],
                    ["30", "30%"],
                    ["50", "50%"],
                    ["nbr", "Zeroed Nbrs"],
                  ] as [MissingLevel, string][]
                ).map(([lvl, label]) => (
                  <button
                    key={lvl}
                    type="button"
                    className={`btn btn-sm ${missingLevel === lvl ? "btn-primary" : ""}`}
                    aria-pressed={missingLevel === lvl}
                    onClick={() => setMissingLevel(lvl)}
                  >
                    {label}
                  </button>
                ))}
              </div>
              <div
                style={{
                  display: "flex",
                  justifyContent: "space-between",
                  alignItems: "baseline",
                  marginBottom: 8,
                }}
              >
                <span className="muted mono" style={{ fontSize: "0.78rem" }}>
                  Stress AP (0.00047 ms/tx)
                </span>
                <span className="paper-kpi-val" style={{ fontSize: "1.25rem" }}>
                  {missDatum.ap}
                </span>
              </div>
              <div className={`paper-gate ${missDatum.abstain ? "is-abstain" : ""}`}>
                {missDatum.msg}
              </div>
            </div>
          </div>
        </div>

        {/* Interactive Policy Gate Simulator g(x) */}
        <div className="card" style={{ marginTop: 16 }}>
          <div
            style={{
              display: "flex",
              justifyContent: "space-between",
              alignItems: "flex-end",
              flexWrap: "wrap",
              gap: 12,
              marginBottom: 14,
            }}
          >
            <div>
              <span className="kicker">Interactive Policy Gate Simulator · g(x)</span>
              <h3 style={{ margin: "4px 0 2px", fontSize: "1.1rem", fontWeight: 500 }}>
                Test Selective Abstention Rules Live
              </h3>
              <div className="muted" style={{ fontSize: "0.86rem" }}>
                Adjust calibrated probability, missingness, and drift state to see when{" "}
                <code className="mono">g(x)</code> emits a lead or abstains.
              </div>
            </div>
            <div className="no-print" style={{ display: "flex", gap: 6, flexWrap: "wrap" }}>
              <button
                type="button"
                className="btn btn-sm"
                onClick={() => {
                  setSimProb(0.84);
                  setSimMissing(5);
                  setSimDrift(false);
                }}
              >
                High-Risk Pass
              </button>
              <button
                type="button"
                className="btn btn-sm"
                onClick={() => {
                  setSimProb(0.45);
                  setSimMissing(5);
                  setSimDrift(false);
                }}
              >
                Uncertain Band
              </button>
              <button
                type="button"
                className="btn btn-sm"
                onClick={() => {
                  setSimProb(0.88);
                  setSimMissing(35);
                  setSimDrift(false);
                }}
              >
                35% Missing
              </button>
              <button
                type="button"
                className="btn btn-sm"
                onClick={() => {
                  setSimProb(0.91);
                  setSimMissing(0);
                  setSimDrift(true);
                }}
              >
                Step-43 Drift
              </button>
            </div>
          </div>

          <div className="paper-split">
            <div style={{ display: "flex", flexDirection: "column", gap: 14 }}>
              <div>
                <div style={{ display: "flex", justifyContent: "space-between", marginBottom: 4 }}>
                  <label htmlFor="sim-prob-slider" className="kicker">
                    Calibrated Illicit Probability p(x)
                  </label>
                  <span className="mono" style={{ fontSize: "0.86rem", fontWeight: 500 }}>
                    {simProb.toFixed(2)}
                  </span>
                </div>
                <input
                  id="sim-prob-slider"
                  type="range"
                  min={0}
                  max={1}
                  step={0.01}
                  value={simProb}
                  onChange={(e) => setSimProb(Number(e.target.value))}
                  className="paper-slider"
                />
                <div className="paper-band-bar" aria-hidden="true">
                  <div className="paper-band-zone" title="Abstention band [0.25, 0.65]" />
                  <div className="paper-band-cursor" style={{ left: `${simProb * 100}%` }} />
                </div>
                <div
                  className="muted mono"
                  style={{ display: "flex", justifyContent: "space-between", fontSize: "0.72rem" }}
                >
                  <span>0.00 (Licit)</span>
                  <span>0.25–0.65 Abstain Band</span>
                  <span>1.00 (Illicit)</span>
                </div>
              </div>

              <div>
                <div style={{ display: "flex", justifyContent: "space-between", marginBottom: 4 }}>
                  <label htmlFor="sim-miss-slider" className="kicker">
                    Missing Feature Share
                  </label>
                  <span className="mono" style={{ fontSize: "0.86rem", fontWeight: 500 }}>
                    {simMissing}% (cap: 20%)
                  </span>
                </div>
                <input
                  id="sim-miss-slider"
                  type="range"
                  min={0}
                  max={50}
                  step={5}
                  value={simMissing}
                  onChange={(e) => setSimMissing(Number(e.target.value))}
                  className="paper-slider"
                />
              </div>

              <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", gap: 10 }}>
                <span className="kicker">Score PSI Drift Detector (Threshold 0.25)</span>
                <button
                  type="button"
                  className={`btn btn-sm ${simDrift ? "btn-primary" : ""}`}
                  aria-pressed={simDrift}
                  onClick={() => setSimDrift((v) => !v)}
                >
                  {simDrift ? "PSI ≥ 0.25 (Drift Flagged)" : "PSI < 0.25 (Nominal)"}
                </button>
              </div>
            </div>

            <div className="panel" style={{ padding: 14, display: "flex", flexDirection: "column", gap: 10 }}>
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 8 }}>
                <span className="kicker">Gate Output</span>
                <span className={`badge ${gateAbstain ? "badge-warn" : "badge-ok"}`}>
                  {gateAbstain ? "g(x) = 0" : "g(x) = 1"}
                </span>
              </div>
              <div className="paper-kpi-val" style={{ fontSize: "1.2rem" }}>
                {gateDecision}
              </div>
              <div style={{ display: "flex", flexDirection: "column", gap: 6, fontSize: "0.82rem" }}>
                <div style={{ display: "flex", justifyContent: "space-between" }}>
                  <span className="muted">1. Confidence outside [0.25, 0.65]</span>
                  <span className={`badge ${inUncertaintyBand ? "badge-danger" : "badge-ok"}`}>
                    {inUncertaintyBand ? "FAIL" : "PASS"}
                  </span>
                </div>
                <div style={{ display: "flex", justifyContent: "space-between" }}>
                  <span className="muted">2. Missingness ≤ 20%</span>
                  <span className={`badge ${overMissingCap ? "badge-danger" : "badge-ok"}`}>
                    {overMissingCap ? "FAIL" : "PASS"}
                  </span>
                </div>
                <div style={{ display: "flex", justifyContent: "space-between" }}>
                  <span className="muted">3. Score PSI &lt; 0.25</span>
                  <span className={`badge ${simDrift ? "badge-danger" : "badge-ok"}`}>
                    {simDrift ? "FAIL" : "PASS"}
                  </span>
                </div>
              </div>
            </div>
          </div>
        </div>

        {/* Collapsible Explainability Deletion Fidelity */}
        <div className="faq-item" style={{ marginTop: 14 }}>
          <button
            type="button"
            className="faq-trigger"
            aria-expanded={showFidelityDetails}
            onClick={() => setShowFidelityDetails((v) => !v)}
          >
            <span>Explainability Deletion Fidelity (E10, H5 Partial · n = 100 flagged cases)</span>
            <span className={`faq-chevron ${showFidelityDetails ? "open" : ""}`} aria-hidden="true">
              ▾
            </span>
          </button>
          {showFidelityDetails && (
            <div className="faq-body muted">
              Local perturbation explanations (<code className="mono">LocalPerturbationExplainer</code>)
              improved deletion fidelity over random-10 feature removal by{" "}
              <code className="mono">+0.8030</code> on XGBoost and{" "}
              <code className="mono">+0.5130</code> on Random Forest. Against global
              feature-importance ranking, local perturbations improved XGBoost by{" "}
              <code className="mono">+0.0988</code>, but trailed global ranking slightly on Random
              Forest (<code className="mono">−0.0184</code>), earning H5 a Partial verdict.
            </div>
          )}
        </div>
      </section>

      {/* SECTION 05: DETERMINISTIC CLAIM VERIFICATION & HYPOTHESIS LEDGER */}
      <section id="sec-reporting" className="section">
        <div
          style={{
            display: "flex",
            justifyContent: "space-between",
            alignItems: "flex-end",
            flexWrap: "wrap",
            gap: 12,
            marginBottom: 14,
          }}
        >
          <div>
            <span className="kicker">05 · Deterministic Claim Verification &amp; Safeguards (H6)</span>
            <h2 className="section-title" style={{ marginTop: 4, marginBottom: 4 }}>
              Deterministic verification cuts unsupported LLM claims from 100% to zero
            </h2>
            <p className="muted" style={{ margin: 0, maxWidth: "72ch", fontSize: "0.92rem" }}>
              Tested across <code className="mono">n = 30</code> test transactions at{" "}
              <code className="mono">temperature = 0.0</code>, unconstrained local LLMs (S1) produced{" "}
              <code className="mono">1.0000</code> unsupported claims, and retrieval-only prompting
              (S2) still produced <code className="mono">0.9056</code> pooled. Deterministic{" "}
              <code className="mono">verify_report</code> gating (S3) cuts unsupported claims to{" "}
              <code className="mono">0.0000</code> across both model families.
            </p>
          </div>

          <div className="no-print" role="group" aria-label="LLM family selector" style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
            {(
              [
                ["pooled", "Pooled (Both)"],
                ["gemma", "gemma3:4b"],
                ["qwen", "qwen3.5:4b"],
              ] as [LlmModelId, string][]
            ).map(([id, label]) => (
              <button
                key={id}
                type="button"
                className={`btn btn-sm ${llmModel === id ? "btn-primary" : ""}`}
                aria-pressed={llmModel === id}
                onClick={() => setLlmModel(id)}
              >
                {label}
              </button>
            ))}
          </div>
        </div>

        <div className="paper-split">
          <div className="paper-chart-wrap">
            <div className="muted mono" style={{ fontSize: "0.78rem", marginBottom: 8 }}>
              Unsupported Claim Rate Across Reporting Stages (E14, n = 30, temp = 0.0)
            </div>
            <svg viewBox="0 0 640 220" role="img" aria-label="LLM unsupported claim rates">
              {[0, 0.25, 0.5, 0.75, 1.0].map((v) => {
                const y = 180 - v * 140;
                return (
                  <g key={v}>
                    <line
                      x1={56}
                      y1={y}
                      x2={590}
                      y2={y}
                      className={v === 0 ? "paper-svg-base" : "paper-svg-grid"}
                    />
                    <text x={48} y={y + 4} textAnchor="end" className="paper-svg-tick">
                      {v.toFixed(2)}
                    </text>
                  </g>
                );
              })}
              {[
                { name: "S1 Unconstrained", val: llmDatum.s1, fill: "var(--fg-muted)", cls: "paper-svg-tick" },
                { name: "S2 Retrieved Only", val: llmDatum.s2, fill: "var(--warn)", cls: "paper-svg-warn" },
                { name: "S3 + verify_report", val: llmDatum.s3, fill: "var(--fg-silver)", cls: "paper-svg-label" },
              ].map((st, idx) => {
                const x = 112 + idx * 165;
                const w = 96;
                const h = st.val * 140;
                const y = 180 - h;
                return (
                  <g key={st.name}>
                    <rect x={x} y={y} width={w} height={Math.max(h, 2)} fill={st.fill} />
                    <text x={x + w / 2} y={y - 8} textAnchor="middle" className={st.cls}>
                      {st.val.toFixed(4)}
                    </text>
                    <text x={x + w / 2} y={204} textAnchor="middle" className="paper-svg-label">
                      {st.name}
                    </text>
                  </g>
                );
              })}
            </svg>
          </div>

          <div className="card">
            <span className="kicker">{llmDatum.title}</span>
            <div className="panel" style={{ padding: 12, margin: "10px 0 12px" }}>
              <div className="kicker">S3 Sentence Survival After verify_report</div>
              <div className="paper-kpi-val" style={{ marginTop: 4 }}>
                {llmDatum.surv}
              </div>
              <div className="muted mono" style={{ fontSize: "0.78rem", marginTop: 4 }}>
                {llmDatum.survNote}
              </div>
            </div>
            <p className="muted" style={{ margin: 0, fontSize: "0.9rem" }}>
              Citation accuracy alone does not prevent hallucination: when models translate numeric
              feature indices into prose, unverified assertions slip in. Deterministic verification
              enforces zero tolerance via strict sentence pruning.
            </p>
          </div>
        </div>

        {/* Interactive verify_report Claim Pruning Demo */}
        <div className="card" style={{ marginTop: 18 }}>
          <div
            style={{
              display: "flex",
              justifyContent: "space-between",
              alignItems: "flex-end",
              flexWrap: "wrap",
              gap: 12,
              marginBottom: 12,
            }}
          >
            <div>
              <span className="kicker">Interactive Demo · verify_report Gate (S2 → S3)</span>
              <h3 style={{ margin: "4px 0 2px", fontSize: "1.1rem", fontWeight: 500 }}>
                Watch Deterministic Verification Prune Unverified Prose
              </h3>
              <div className="muted mono" style={{ fontSize: "0.78rem" }}>
                {verifierCase.label} · Unsupported Rate:{" "}
                <strong style={{ color: "var(--fg)" }}>{verifierUnsuppRate}</strong>
              </div>
            </div>

            <div className="no-print" style={{ display: "flex", gap: 6, flexWrap: "wrap" }}>
              <button
                type="button"
                className={`btn btn-sm ${verifierCaseId === "gemma" ? "btn-primary" : ""}`}
                aria-pressed={verifierCaseId === "gemma"}
                onClick={() => setVerifierCaseId("gemma")}
              >
                gemma3:4b
              </button>
              <button
                type="button"
                className={`btn btn-sm ${verifierCaseId === "qwen" ? "btn-primary" : ""}`}
                aria-pressed={verifierCaseId === "qwen"}
                onClick={() => setVerifierCaseId("qwen")}
              >
                qwen3.5:4b
              </button>
              <button
                type="button"
                className={`btn btn-sm ${verifierStage === "s2" ? "btn-primary" : ""}`}
                aria-pressed={verifierStage === "s2"}
                onClick={() => setVerifierStage("s2")}
              >
                S2: Retrieved Only
              </button>
              <button
                type="button"
                className={`btn btn-sm ${verifierStage === "s3" ? "btn-primary" : ""}`}
                aria-pressed={verifierStage === "s3"}
                onClick={() => setVerifierStage("s3")}
              >
                S3: + verify_report
              </button>
            </div>
          </div>

          <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
            {verifierCase.sentences.map((s) => {
              const pruned = verifierStage === "s3" && !s.verified;
              return (
                <div key={s.id} className={`paper-sentence ${pruned ? "is-pruned" : ""}`}>
                  <div
                    style={{
                      display: "flex",
                      justifyContent: "space-between",
                      alignItems: "flex-start",
                      gap: 10,
                    }}
                  >
                    <span style={{ fontSize: "0.9rem" }}>{s.text}</span>
                    <span
                      className={`badge ${
                        s.verified
                          ? "badge-ok"
                          : verifierStage === "s3"
                            ? "badge-danger"
                            : "badge-warn"
                      }`}
                      style={{ flexShrink: 0 }}
                    >
                      {s.verified ? "VERIFIED" : verifierStage === "s3" ? "PRUNED" : "UNVERIFIED"}
                    </span>
                  </div>
                  <div className="muted mono" style={{ fontSize: "0.74rem", marginTop: 4 }}>
                    {s.reason}
                  </div>
                </div>
              );
            })}
          </div>
        </div>

        {/* Hypothesis Ledger H1-H6 */}
        <div className="card" style={{ marginTop: 18 }}>
          <div
            style={{
              display: "flex",
              justifyContent: "space-between",
              alignItems: "flex-end",
              flexWrap: "wrap",
              gap: 12,
              marginBottom: 12,
            }}
          >
            <div>
              <h3 style={{ margin: 0, fontSize: "1.1rem", fontWeight: 500 }}>
                Pre-Registered Hypothesis Ledger (H1–H6)
              </h3>
              <div className="muted mono" style={{ fontSize: "0.78rem", marginTop: 2 }}>
                Every quantitative claim traces to clean-HEAD manifests (dirty=false)
              </div>
            </div>
            <div className="no-print" role="group" aria-label="Filter hypotheses" style={{ display: "flex", gap: 6, flexWrap: "wrap" }}>
              {(
                [
                  ["all", "All (6)"],
                  ["negative", "Refuted / Negative (3)"],
                  ["partial", "Partial (2)"],
                  ["supported", "Supported (1)"],
                ] as [HypothesisCategory, string][]
              ).map(([cat, label]) => (
                <button
                  key={cat}
                  type="button"
                  className={`btn btn-sm ${hypFilter === cat ? "btn-primary" : ""}`}
                  aria-pressed={hypFilter === cat}
                  onClick={() => setHypFilter(cat)}
                >
                  {label}
                </button>
              ))}
            </div>
          </div>

          <div style={{ overflowX: "auto" }}>
            <table>
              <thead>
                <tr>
                  <th>ID</th>
                  <th>Pre-Registered Hypothesis</th>
                  <th>Measured Outcome (Manifest-Backed)</th>
                  <th style={{ textAlign: "right" }}>Verdict</th>
                </tr>
              </thead>
              <tbody>
                {filteredHypotheses.map((h) => {
                  const badgeCls =
                    h.cat === "supported"
                      ? "badge-ok"
                      : h.cat === "partial"
                        ? "badge-warn"
                        : "badge-danger";
                  return (
                    <tr key={h.id}>
                      <td className="mono">{h.id}</td>
                      <td>{h.claim}</td>
                      <td className="muted mono" style={{ fontSize: "0.8rem" }}>
                        {h.outcome}
                      </td>
                      <td style={{ textAlign: "right", whiteSpace: "nowrap" }}>
                        <span className={`badge ${badgeCls}`}>{h.verdict}</span>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </div>

        {/* Operational & Ethical Safeguards */}
        <div className="grid-3" style={{ marginTop: 18 }}>
          <div className="panel" style={{ padding: 16 }}>
            <div className="kicker">API Schema &amp; HTTP 422</div>
            <p className="muted" style={{ margin: "8px 0 0", fontSize: "0.88rem" }}>
              Serving endpoints (<code className="mono">api/server.py</code>,{" "}
              <code className="mono">api/validation.py</code>) enforce strict per-route allowlist
              schemas and reject caller-supplied score keys or non-Bitcoin chains with HTTP 422.
            </p>
          </div>
          <div className="panel" style={{ padding: 16 }}>
            <div className="kicker">SHA-256 Allowlist &amp; D-25</div>
            <p className="muted" style={{ margin: "8px 0 0", fontSize: "0.88rem" }}>
              <code className="mono">api/artifact_loader.py</code> verifies model weights via
              SHA-256 allowlist, while live 2026 ML scoring remains disabled under Decision D-25
              until point-in-time UTXO extraction passes pre-registered gates.
            </p>
          </div>
          <div className="panel" style={{ padding: 16 }}>
            <div className="kicker">Ethics &amp; Scope Boundaries</div>
            <p className="muted" style={{ margin: "8px 0 0", fontSize: "0.88rem" }}>
              Findings are bounded by the 2016–2017 pre-SegWit span, block-575,059 leakage, and
              1-hop truncation. Model outputs are strictly investigative leads—never findings of
              fact, identity, ownership, or legal guilt.
            </p>
          </div>
        </div>
      </section>

      {/* SECTION 06: PUBLICATION FIGURES */}
      <section id="sec-figures" className="section">
        <div
          style={{
            display: "flex",
            justifyContent: "space-between",
            alignItems: "flex-end",
            flexWrap: "wrap",
            gap: 12,
            marginBottom: 14,
          }}
        >
          <div>
            <span className="kicker">06 · Publication Figures (200 DPI, Clean-HEAD Manifests)</span>
            <h2 className="section-title" style={{ marginTop: 4, marginBottom: 4 }}>
              Publication Figures &amp; Interactive Analysis
            </h2>
            <p className="muted" style={{ margin: 0, maxWidth: "74ch", fontSize: "0.92rem" }}>
              High-resolution 200 DPI figures from{" "}
              <code className="mono">experiments/phase*/manifest.json</code> (
              <code className="mono">dirty=false</code>). Step through, zoom, or compare all 6.
            </p>
          </div>

          <div
            className="no-print"
            role="tablist"
            aria-label="Publication figure selector"
            style={{ display: "flex", gap: 6, flexWrap: "wrap" }}
          >
            {selectedFigId !== "all" && (
              <>
                <button
                  type="button"
                  className="btn btn-sm"
                  onClick={() => {
                    const idx = PUBLICATION_FIGURES.findIndex((f) => f.id === selectedFigId);
                    const prev =
                      (idx - 1 + PUBLICATION_FIGURES.length) % PUBLICATION_FIGURES.length;
                    setSelectedFigId(PUBLICATION_FIGURES[prev].id);
                  }}
                >
                  ← Prev
                </button>
                <button
                  type="button"
                  className="btn btn-sm"
                  onClick={() => {
                    const idx = PUBLICATION_FIGURES.findIndex((f) => f.id === selectedFigId);
                    const next = (idx + 1) % PUBLICATION_FIGURES.length;
                    setSelectedFigId(PUBLICATION_FIGURES[next].id);
                  }}
                >
                  Next →
                </button>
              </>
            )}
            {PUBLICATION_FIGURES.map((fig) => (
              <button
                key={fig.id}
                type="button"
                role="tab"
                aria-selected={selectedFigId === fig.id}
                className={`btn btn-sm ${selectedFigId === fig.id ? "btn-primary" : ""}`}
                onClick={() => setSelectedFigId(fig.id)}
              >
                {fig.label}
              </button>
            ))}
            <button
              type="button"
              role="tab"
              aria-selected={selectedFigId === "all"}
              className={`btn btn-sm ${selectedFigId === "all" ? "btn-primary" : ""}`}
              onClick={() => {
                setFigZoomed(false);
                setSelectedFigId("all");
              }}
            >
              Show All 6
            </button>
          </div>
        </div>

        <div
          key={selectedFigId}
          className="paper-stage-enter"
          style={{
            display: "grid",
            gridTemplateColumns: selectedFigId === "all" ? "repeat(auto-fit, minmax(min(440px, 100%), 1fr))" : "1fr",
            gap: 16,
          }}
        >
          {PUBLICATION_FIGURES.filter(
            (fig) => selectedFigId === "all" || fig.id === selectedFigId,
          ).map((fig) => (
            <article key={fig.id} className="card" style={{ display: "flex", flexDirection: "column", gap: 12 }}>
              <div
                style={{
                  display: "flex",
                  justifyContent: "space-between",
                  alignItems: "flex-start",
                  flexWrap: "wrap",
                  gap: 8,
                }}
              >
                <div>
                  <span className="badge badge-muted">{fig.suite}</span>
                  <h3 style={{ margin: "8px 0 2px", fontSize: "1.08rem", fontWeight: 500 }}>
                    {fig.label}: {fig.title}
                  </h3>
                  <div className="muted mono" style={{ fontSize: "0.78rem" }}>
                    {fig.keyMetric}
                  </div>
                </div>
                <div className="no-print" style={{ display: "flex", gap: 6, flexWrap: "wrap" }}>
                  {selectedFigId !== "all" && (
                    <button
                      type="button"
                      className={`btn btn-sm ${figZoomed ? "btn-primary" : ""}`}
                      aria-pressed={figZoomed}
                      onClick={() => setFigZoomed((z) => !z)}
                    >
                      {figZoomed ? "Reset Zoom (1×)" : "Zoom (1.5×)"}
                    </button>
                  )}
                  <a
                    href={fig.src}
                    target="_blank"
                    rel="noreferrer"
                    className="btn btn-sm"
                  >
                    Full Size ↗
                  </a>
                  <a
                    href={fig.src}
                    download={`${fig.id}.png`}
                    className="btn btn-sm"
                  >
                    PNG ↓
                  </a>
                </div>
              </div>

              <div
                className="paper-fig-img-wrap"
                style={{
                  overflow: figZoomed && selectedFigId !== "all" ? "auto" : "hidden",
                  cursor: selectedFigId !== "all" ? (figZoomed ? "zoom-out" : "zoom-in") : "default",
                }}
                onClick={() => {
                  if (selectedFigId !== "all") setFigZoomed((z) => !z);
                }}
              >
                <img
                  src={fig.src}
                  alt={`${fig.label}: ${fig.title}`}
                  loading="lazy"
                  className="paper-fig-img"
                  style={{
                    transform: figZoomed && selectedFigId !== "all" ? "scale(1.5)" : undefined,
                    transformOrigin: "top left",
                  }}
                />
              </div>

              <div className="panel" style={{ padding: 14 }}>
                <div className="kicker" style={{ marginBottom: 4 }}>
                  Figure Analysis &amp; Interpretation
                </div>
                <p className="muted" style={{ margin: 0, fontSize: "0.9rem", lineHeight: 1.6 }}>
                  {fig.analysis}
                </p>
              </div>
            </article>
          ))}
        </div>
      </section>
    </article>
  );
}
