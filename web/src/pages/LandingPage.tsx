import { useCallback, useEffect, useRef, useState } from "react";
import { AttributionBanner } from "../components/AttributionBanner";
import { ChainGuardLogo } from "../components/ChainGuardLogo";
import { EvaluationCard } from "../components/EvaluationCard";
import { ToolIcon } from "../components/ToolIcon";
import { SITE_COPY } from "../content/copy";
import claimsData from "../generated/claimsData.json";
import {
  mapScrollToScene,
  SCENE_ANCHOR_PROGRESS,
  type SceneIndex,
} from "../northline/scrollMap";
import type { EvaluationCardData } from "../types/evidence";
import type { TabId } from "./CheckCenter";

interface Props {
  isSimpleView: boolean;
  progressRef: React.MutableRefObject<number>;
  onOpenPlayground: (tab?: TabId) => void;
  onOpenEvidence: () => void;
  onOpenDocs: () => void;
  onOpenPaper: () => void;
  onOpenLegal: () => void;
}

const SCENE_LABELS = [
  "Scene 1: Overview — Follow the flow",
  "Scene 2: Principles — Introducing ChainGuard-TRACE",
  "Scene 3: Temporal Shift — When the data changes",
  "Scene 4: Tools — Four tools, honest limits",
];

export function LandingPage({
  isSimpleView,
  progressRef,
  onOpenPlayground,
  onOpenEvidence,
  onOpenDocs,
  onOpenPaper,
  onOpenLegal,
}: Props) {
  const [activeScene, setActiveScene] = useState<SceneIndex>(0);
  const scrollRootRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    if (isSimpleView) {
      progressRef.current = 0;
      setActiveScene(0);
      return;
    }

    let cachedTop = 0;
    let cachedTotal = 1;
    let rafPending = 0;

    const measure = () => {
      const el = scrollRootRef.current;
      if (!el) return;
      cachedTop = el.offsetTop;
      cachedTotal = Math.max(1, el.offsetHeight - window.innerHeight);
    };

    const update = () => {
      rafPending = 0;
      const scrolled = Math.min(cachedTotal, Math.max(0, window.scrollY - cachedTop));
      const p = scrolled / cachedTotal;
      progressRef.current = p;
      const mapped = mapScrollToScene(p);
      setActiveScene((prev) => (prev === mapped.activeScene ? prev : mapped.activeScene));
    };

    const onScroll = () => {
      if (!rafPending) {
        rafPending = requestAnimationFrame(update);
      }
    };

    const onResize = () => {
      measure();
      update();
    };

    measure();
    update();
    window.addEventListener("scroll", onScroll, { passive: true });
    window.addEventListener("resize", onResize);
    return () => {
      if (rafPending) cancelAnimationFrame(rafPending);
      window.removeEventListener("scroll", onScroll);
      window.removeEventListener("resize", onResize);
    };
  }, [isSimpleView, progressRef]);

  const jumpToSceneAnchor = useCallback(
    (anchorId: string) => {
      if (isSimpleView) {
        document.getElementById(anchorId)?.scrollIntoView({ behavior: "auto" });
        return;
      }
      const el = scrollRootRef.current;
      if (!el) return;
      const p = SCENE_ANCHOR_PROGRESS[anchorId] ?? 0;
      const total = Math.max(0, el.offsetHeight - window.innerHeight);
      const top = el.offsetTop + total * p;
      window.scrollTo({ top, behavior: "smooth" });
    },
    [isSimpleView],
  );

  const c = SITE_COPY.northline;
  const shiftCard = claimsData.evaluation_cards.find((card) => card.id === "xgb_engineered_e2");

  const renderScene1 = () => (
    <section
      id={c.scene1.id}
      aria-labelledby="hero-title"
      className={isSimpleView ? "nl-simple-section" : "nl-scrim"}
    >
      <div className="kicker">{c.scene1.kicker}</div>
      <h1 id="hero-title" className="nl-hero-title">
        {c.scene1.titleLines[0]}
        <br />
        {c.scene1.titleLines[1]}
      </h1>
      <p className="muted" style={{ fontSize: "1.06rem", maxWidth: 560, margin: "0 0 20px" }}>
        {c.scene1.intro}
      </p>
      <div style={{ display: "flex", flexWrap: "wrap", gap: 10 }}>
        <button type="button" className="btn btn-primary" onClick={() => onOpenPlayground("benchmark")}>
          {SITE_COPY.hero.primaryCta} →
        </button>
        <button type="button" className="btn" onClick={onOpenEvidence}>
          {SITE_COPY.hero.secondaryCta}
        </button>
        {!isSimpleView && (
          <button
            type="button"
            className="btn"
            onClick={() => jumpToSceneAnchor(c.scene2.id)}
          >
            Next scene ↓
          </button>
        )}
      </div>
    </section>
  );

  const renderScene2 = () => (
    <section
      id={c.scene2.id}
      aria-labelledby="scene2-title"
      className={isSimpleView ? "nl-simple-section" : "nl-scrim"}
    >
      <div style={{ display: "flex", alignItems: "center", gap: 14, marginBottom: 6 }}>
        <ChainGuardLogo size={40} showWordmark={false} />
        <div>
          <div className="kicker">{c.scene2.kicker}</div>
          <h2 id="scene2-title" className="nl-scene-title" style={{ margin: 0 }}>
            {c.scene2.title}
          </h2>
        </div>
      </div>
      <p style={{ color: "var(--fg-silver)", fontWeight: 500, margin: "0 0 8px" }}>
        {c.scene2.subtitle}
      </p>
      <p className="muted" style={{ margin: "0 0 18px" }}>
        {c.scene2.text}
      </p>
      <button type="button" className="btn btn-primary" onClick={() => onOpenPlayground("benchmark")}>
        {c.scene2.ctaLabel} →
      </button>
      <hr className="hairline" />
      <h3 style={{ margin: "0 0 12px", fontSize: "1rem", fontWeight: 500 }}>
        {c.scene2.blockTitle}
      </h3>
      <div className="grid-3">
        {c.scene2.ideas.map((idea) => (
          <div key={idea.name} className="card" style={{ padding: 14 }}>
            <div style={{ fontWeight: 500, marginBottom: 4 }}>{idea.name}</div>
            <p className="muted" style={{ margin: 0, fontSize: "0.84rem" }}>
              {idea.desc}
            </p>
          </div>
        ))}
      </div>
    </section>
  );

  const renderScene3 = () => (
    <section
      id={c.scene3.id}
      aria-labelledby="scene3-title"
      className={isSimpleView ? "nl-simple-section" : "nl-scrim"}
    >
      <div className="nl-magnifier-pill">
        <span aria-hidden="true" style={{ fontSize: "1rem" }}>◎</span>
        <div>
          <div style={{ fontSize: "0.85rem", fontWeight: 500 }}>{c.scene3.magnifierTitle}</div>
          <div className="kicker" style={{ fontSize: "0.68rem" }}>{c.scene3.magnifierSub}</div>
        </div>
      </div>
      <div className="kicker">{c.scene3.kicker}</div>
      <h2 id="scene3-title" className="nl-scene-title">
        {c.scene3.title}
      </h2>
      <p className="muted" style={{ margin: "0 0 16px" }}>
        {c.scene3.text}
      </p>
      <div style={{ display: "flex", flexWrap: "wrap", gap: 10, marginBottom: 16 }}>
        <button type="button" className="btn btn-primary" onClick={onOpenEvidence}>
          {c.scene3.ctaLabel} →
        </button>
        <button type="button" className="btn" onClick={() => onOpenPlayground("model-lab")}>
          Open Model Lab
        </button>
      </div>
      <hr className="hairline" />
      <h3 style={{ margin: "0 0 6px", fontSize: "1rem", fontWeight: 500 }}>
        {c.scene3.blockTitle}
      </h3>
      <p className="muted" style={{ margin: 0, fontSize: "0.88rem" }}>
        {c.scene3.blockText}
      </p>
    </section>
  );

  const renderScene4 = () => (
    <section
      id={c.scene4.id}
      aria-labelledby="scene4-title"
      className={isSimpleView ? "nl-simple-section" : "nl-scrim"}
      style={{ maxWidth: isSimpleView ? undefined : 840 }}
    >
      <div className="kicker">{c.scene4.kicker}</div>
      <h2 id="scene4-title" className="nl-scene-title">
        {c.scene4.title}
      </h2>
      <div className="grid-2" style={{ marginBottom: 18 }}>
        {c.scene4.tools.map((tool) => (
          <div
            key={tool.name}
            className="card card-interactive"
            style={{ padding: 14 }}
            role="button"
            tabIndex={0}
            onClick={() => onOpenPlayground(tool.tab)}
            onKeyDown={(e) => {
              if (e.key === "Enter" || e.key === " ") {
                e.preventDefault();
                onOpenPlayground(tool.tab);
              }
            }}
          >
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 8, marginBottom: 6 }}>
              <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
                <ToolIcon id={tool.tab} size={30} />
                <h3 style={{ margin: 0, fontSize: "0.96rem", fontWeight: 500 }}>{tool.name}</h3>
              </div>
              <span className="badge badge-ok">◇ Open</span>
            </div>
            <p className="muted" style={{ margin: 0, fontSize: "0.83rem" }}>
              {tool.desc}
            </p>
          </div>
        ))}
      </div>
      <hr className="hairline" />
      <div style={{ display: "flex", flexWrap: "wrap", justifyContent: "space-between", alignItems: "center", gap: 12 }}>
        <div style={{ fontSize: "1.25rem", fontWeight: 300 }}>{c.scene4.closingTitle}</div>
        <div style={{ display: "flex", flexWrap: "wrap", gap: 8 }}>
          <button type="button" className="btn btn-primary" onClick={() => onOpenPlayground("benchmark")}>
            Playground
          </button>
          <button type="button" className="btn" onClick={onOpenDocs}>
            Docs
          </button>
          <button type="button" className="btn" onClick={onOpenPaper}>
            Paper
          </button>
        </div>
      </div>
    </section>
  );

  return (
    <div className="tab-panel-enter">
      <div
        className="sr-only"
        aria-live="polite"
        style={{ position: "absolute", width: 1, height: 1, overflow: "hidden", clip: "rect(0 0 0 0)" }}
      >
        {isSimpleView ? "Simple view active." : SCENE_LABELS[activeScene]}
      </div>

      {isSimpleView ? (
        <div className="container nl-simple-stack">
          {renderScene1()}
          {renderScene2()}
          {renderScene3()}
          {renderScene4()}
        </div>
      ) : (
        <div ref={scrollRootRef} className="nl-scroll-root">
          <div className="nl-sticky-stage">
            <img
              src="/poster-northline.svg"
              alt={c.scene1.canvasDescription}
              className="nl-poster-bg"
              style={{ opacity: 0.12 }}
              fetchPriority="high"
            />
            <div className="container nl-scene-layer">
              {activeScene === 0 && renderScene1()}
              {activeScene === 1 && renderScene2()}
              {activeScene === 2 && renderScene3()}
              {activeScene === 3 && renderScene4()}
            </div>
            <nav className="nl-scene-steps no-print" aria-label="Scene steps">
              {[
                { id: c.scene1.id, label: "01 Overview" },
                { id: c.scene2.id, label: "02 Principles" },
                { id: c.scene3.id, label: "03 Shift" },
                { id: c.scene4.id, label: "04 Tools" },
              ].map((step, idx) => (
                <a
                  key={step.id}
                  href={`#${step.id}`}
                  className={`btn btn-sm ${activeScene === idx ? "btn-primary" : ""}`}
                  onClick={(e) => {
                    e.preventDefault();
                    jumpToSceneAnchor(step.id);
                  }}
                >
                  {step.label}
                </a>
              ))}
            </nav>
          </div>
        </div>
      )}

      <div className="container" style={{ paddingBottom: 40 }}>
        <section className="section">
          <div className="banner banner-warn" style={{ marginBottom: 16 }}>
            <strong>Live Model Status ({claimsData.live_model_status.decision}):</strong>{" "}
            {claimsData.live_model_status.label}
          </div>
          {shiftCard && <EvaluationCard card={shiftCard as unknown as EvaluationCardData} />}
        </section>

        <section className="section" style={{ borderBottom: 0 }}>
          <AttributionBanner />
          <div style={{ marginTop: 14, display: "flex", flexWrap: "wrap", gap: 10 }}>
            <button type="button" className="btn btn-sm" onClick={onOpenLegal}>
              Privacy, Terms (DRAFT) &amp; Licences
            </button>
            <span className="muted" style={{ fontSize: "0.82rem", alignSelf: "center" }}>
              {SITE_COPY.legal.takedownContact}
            </span>
          </div>
        </section>
      </div>
    </div>
  );
}
