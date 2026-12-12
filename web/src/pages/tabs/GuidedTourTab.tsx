import { useState } from "react";
import { SYNTHETIC_EVIDENCE_EXAMPLE } from "../../content/copy";
import { EvidenceView } from "../../components/EvidenceView";
import type { TabId } from "../CheckCenter";

const TOUR_STEPS = [
  {
    title: "1. What a Risk Score Means (SYNTHETIC)",
    body: "A score is a calibrated probability estimate in the historical benchmark space — an investigative lead for human review, never proof of crime or entity ownership.",
  },
  {
    title: "2. What Abstention Means",
    body: "When an input is out of distribution (OOD), missing too many features, or in an uncertain confidence band, the model returns insufficient_evidence rather than guessing.",
  },
  {
    title: "3. What Distribution Shift (Step 43) Does",
    body: "On Elliptic, XGBoost AP drops from 0.8870 (steps 40–42) to 0.0387 (steps 43–49). Unsupervised feature-mean drift did not fire before step 43 (H3 negative).",
  },
  {
    title: "4. Why Heuristics Are Pattern Status Only",
    body: "Structural detectors (peel chain, CoinJoin, fan-out) report matched or not_matched. Even when not_matched, it does not indicate safety. Standalone degree rules measured 0.0000 precision/recall in E11.",
  },
  {
    title: "5. Why There Is No Live 2026 ML Score",
    body: "Elliptic spans 2016–2017 (pre-SegWit) and no validated 2026 training corpus exists under Track L (Decision D-25). Live On-Chain Check shows on-chain facts, patterns, and exact-match public lists only.",
  },
];

const QUIZ = [
  {
    q: "If a heuristic returns 'not_matched', does that mean the address is safe?",
    options: ["Yes, it means clean", "No — 'not_matched' never indicates safety"],
    correct: 1,
  },
  {
    q: "Can ChainGuard-TRACE tell you which person or exchange owns a wallet?",
    options: ["No — never makes identity/ownership claims", "Yes, via common-input clustering"],
    correct: 0,
  },
];

export function GuidedTourTab({ onJumpTab }: { onJumpTab: (tab: TabId) => void }) {
  const [step, setStep] = useState(0);
  const [answers, setAnswers] = useState<Record<number, number>>({});

  return (
    <div style={{ display: "grid", gap: 16 }}>
      <div className="banner banner-info">
        <strong>5-Minute Guided Tour (SYNTHETIC):</strong> Interactive walkthrough using synthetic examples only. Self-check quiz is client-side and never stored.
      </div>

      <div className="card">
        <div style={{ display: "flex", gap: 8, flexWrap: "wrap", marginBottom: 12 }}>
          {TOUR_STEPS.map((st, idx) => (
            <button key={st.title} type="button" className={`btn btn-sm ${step === idx ? "btn-primary" : ""}`} onClick={() => setStep(idx)}>
              Step {idx + 1}
            </button>
          ))}
        </div>
        <h3 style={{ margin: "0 0 6px" }}>{TOUR_STEPS[step].title}</h3>
        <p className="muted" style={{ margin: 0 }}>{TOUR_STEPS[step].body}</p>
        <div style={{ display: "flex", gap: 8, marginTop: 12, flexWrap: "wrap" }}>
          {step > 0 && <button type="button" className="btn btn-sm" onClick={() => setStep(step - 1)}>← Previous</button>}
          {step < TOUR_STEPS.length - 1 ? (
            <button type="button" className="btn btn-sm btn-primary" onClick={() => setStep(step + 1)}>Next →</button>
          ) : (
            <button type="button" className="btn btn-sm btn-primary" onClick={() => onJumpTab("benchmark")}>
              Try Benchmark Explorer →
            </button>
          )}
        </div>
      </div>

      <EvidenceView evidence={SYNTHETIC_EVIDENCE_EXAMPLE} title="SYNTHETIC Guided Tour Example" />

      <div className="card">
        <h3 style={{ margin: "0 0 10px", fontSize: "1rem" }}>Self-Check Quiz (Client-Side Only)</h3>
        {QUIZ.map((item, qi) => {
          const picked = answers[qi];
          return (
            <div key={item.q} style={{ marginBottom: 12 }}>
              <div style={{ fontWeight: 600, marginBottom: 6 }}>{item.q}</div>
              <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
                {item.options.map((opt, oi) => (
                  <button
                    key={opt}
                    type="button"
                    className={`btn btn-sm ${picked === oi ? "btn-primary" : ""}`}
                    onClick={() => setAnswers((prev) => ({ ...prev, [qi]: oi }))}
                  >
                    {opt}
                  </button>
                ))}
              </div>
              {picked !== undefined && (
                <div className="muted" style={{ fontSize: "0.82rem", marginTop: 4 }}>
                  {picked === item.correct ? "Correct." : "Not quite — review the non-claims above."}
                </div>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
}
