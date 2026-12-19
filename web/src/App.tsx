import { lazy, Suspense, useCallback, useEffect, useRef, useState } from "react";
import { BackendStatusBadge } from "./components/BackendStatusBadge";
import { ChainGuardLogo } from "./components/ChainGuardLogo";
import { BackendStatusProvider } from "./lib/backendStatus";
import { SITE_COPY } from "./content/copy";
import {
  detectCapabilities,
  selectQualityTier,
  type QualityTier,
} from "./northline/quality";
import type { TabId } from "./pages/CheckCenter";
import { LandingPage } from "./pages/LandingPage";
import type { LegalSection } from "./pages/LegalAndPrivacyPage";

const NorthlineCanvas = lazy(() => import("./northline/NorthlineCanvas"));
const CheckCenter = lazy(() =>
  import("./pages/CheckCenter").then((m) => ({ default: m.CheckCenter })),
);
const DocsPortalPage = lazy(() =>
  import("./pages/DocsPortalPage").then((m) => ({ default: m.DocsPortalPage })),
);
const EvidenceAndClaimsPage = lazy(() =>
  import("./pages/EvidenceAndClaimsPage").then((m) => ({
    default: m.EvidenceAndClaimsPage,
  })),
);
const LegalAndPrivacyPage = lazy(() =>
  import("./pages/LegalAndPrivacyPage").then((m) => ({
    default: m.LegalAndPrivacyPage,
  })),
);
const PaperPage = lazy(() =>
  import("./pages/PaperPage").then((m) => ({ default: m.PaperPage })),
);

type View = "landing" | "docs" | "playground" | "evidence" | "paper" | "legal";

function viewFromPath(pathname: string): View {
  const p = pathname.replace(/\/+$/, "") || "/";
  if (p === "/docs") return "docs";
  if (p === "/playground") return "playground";
  if (p === "/evidence") return "evidence";
  if (p === "/paper") return "paper";
  if (p === "/legal") return "legal";
  return "landing";
}

function pathForView(v: View): string {
  if (v === "landing") return "/";
  return `/${v}`;
}

export function App() {
  const [view, setView] = useState<View>(() =>
    typeof window !== "undefined" ? viewFromPath(window.location.pathname) : "landing",
  );
  const [activeToolTab, setActiveToolTab] = useState<TabId>("home");
  const [legalSection, setLegalSection] = useState<LegalSection>("privacy");
  const [scrollPct, setScrollPct] = useState<number>(0);

  // In-memory only by default (DPDP: zero browser storage writes by default).
  const [lightMode, setLightMode] = useState<boolean>(() => {
    if (typeof window === "undefined" || !window.matchMedia) return false;
    return window.matchMedia("(prefers-color-scheme: light)").matches;
  });

  const [detectedTier, setDetectedTier] = useState<QualityTier>(() =>
    selectQualityTier(detectCapabilities()),
  );
  const [adaptiveTier, setAdaptiveTier] = useState<QualityTier | null>(null);
  const [fallbackNotice, setFallbackNotice] = useState<string | null>(null);
  const [mountedAfterPaint, setMountedAfterPaint] = useState(false);

  const progressRef = useRef<number>(0);

  const effectiveTier: QualityTier = adaptiveTier ?? detectedTier;
  const isSimpleView = effectiveTier === "simple";

  useEffect(() => {
    const win = window as Window & {
      requestIdleCallback?: (cb: () => void, opts?: { timeout: number }) => number;
      cancelIdleCallback?: (id: number) => void;
    };
    if (win.requestIdleCallback) {
      const id = win.requestIdleCallback(() => setMountedAfterPaint(true), { timeout: 120 });
      return () => win.cancelIdleCallback?.(id);
    }
    const tid = window.setTimeout(() => setMountedAfterPaint(true), 16);
    return () => clearTimeout(tid);
  }, []);

  useEffect(() => {
    if (typeof window === "undefined" || !window.matchMedia) return;
    const mq = window.matchMedia("(prefers-reduced-motion: reduce)");
    const onChange = () => setDetectedTier(selectQualityTier(detectCapabilities()));
    mq.addEventListener?.("change", onChange);
    return () => mq.removeEventListener?.("change", onChange);
  }, []);

  useEffect(() => {
    const onPopState = () => {
      setView(viewFromPath(window.location.pathname));
    };
    window.addEventListener("popstate", onPopState);
    return () => window.removeEventListener("popstate", onPopState);
  }, []);

  useEffect(() => {
    let rafPending = 0;
    const updateScroll = () => {
      rafPending = 0;
      const doc = document.documentElement;
      const max = doc.scrollHeight - window.innerHeight;
      const pct = max > 0 ? Math.min(1, Math.max(0, window.scrollY / max)) : 0;
      setScrollPct(pct);
      if (view !== "landing") {
        // Subtle ambient progression across Scene 1 -> Scene 2 on inner pages
        progressRef.current = pct * 0.42;
      }
    };
    const onScroll = () => {
      if (!rafPending) {
        rafPending = requestAnimationFrame(updateScroll);
      }
    };
    updateScroll();
    window.addEventListener("scroll", onScroll, { passive: true });
    return () => {
      if (rafPending) cancelAnimationFrame(rafPending);
      window.removeEventListener("scroll", onScroll);
    };
  }, [view]);

  useEffect(() => {
    const root = document.documentElement;
    if (lightMode) {
      root.classList.add("light");
    } else {
      root.classList.remove("light");
    }
  }, [lightMode]);

  const handleAdaptiveDowngrade = useCallback((nextTier: QualityTier) => {
    setAdaptiveTier(nextTier);
  }, []);

  const handleContextLostFallback = useCallback((reason: string) => {
    setFallbackNotice(reason);
    setAdaptiveTier("simple");
  }, []);

  const navigate = (next: View, tab?: TabId, legal?: LegalSection) => {
    if (tab) setActiveToolTab(tab);
    if (legal) setLegalSection(legal);
    setView(next);
    if (typeof window !== "undefined") {
      const targetPath = pathForView(next);
      const search = next === "playground" && tab ? `?tab=${encodeURIComponent(tab)}` : "";
      const nextUrl = `${targetPath}${search}`;
      if (window.location.pathname + window.location.search !== nextUrl) {
        window.history.pushState({}, "", nextUrl);
      }
    }
    window.scrollTo({ top: 0, behavior: "smooth" });
  };

  return (
    <BackendStatusProvider>
    <div>
      {!isSimpleView && mountedAfterPaint ? (
        <div className="nl-global-backdrop" aria-hidden="true">
          <Suspense fallback={null}>
            <NorthlineCanvas
              tier={effectiveTier}
              lightMode={lightMode}
              progressRef={progressRef}
              onAdaptiveDowngrade={handleAdaptiveDowngrade}
              onContextLostFallback={handleContextLostFallback}
            />
          </Suspense>
        </div>
      ) : (
        <div className="nl-vignette-layer" aria-hidden="true" />
      )}

      <a className="skip-link" href="#main-content">
        Skip to main content
      </a>

      <div className="demo-banner" role="banner">
        {SITE_COPY.demoBanner}
      </div>

      <header className="site-header">
        <div className="container header-inner">
          <a
            href="/"
            className="brand"
            onClick={(e) => {
              e.preventDefault();
              navigate("landing");
            }}
          >
            <ChainGuardLogo size={28} />
          </a>

          <nav className="nav-links" aria-label="Primary navigation">
            <button
              type="button"
              className={`btn btn-sm ${view === "landing" ? "btn-primary" : ""}`}
              onClick={() => navigate("landing")}
            >
              Overview
            </button>
            <button
              type="button"
              className={`btn btn-sm ${view === "evidence" ? "btn-primary" : ""}`}
              onClick={() => navigate("evidence")}
            >
              Evidence
            </button>
            <button
              type="button"
              className={`btn btn-sm ${view === "playground" && activeToolTab === "model-lab" ? "btn-primary" : ""}`}
              onClick={() => navigate("playground", "model-lab")}
            >
              Reliability
            </button>
            <button
              type="button"
              className={`btn btn-sm ${view === "docs" ? "btn-primary" : ""}`}
              onClick={() => navigate("docs")}
            >
              Docs
            </button>
            <button
              type="button"
              className={`btn btn-sm ${view === "playground" && activeToolTab !== "model-lab" ? "btn-primary" : ""}`}
              onClick={() => navigate("playground", "benchmark")}
            >
              Playground
            </button>
            <button
              type="button"
              className={`btn btn-sm ${view === "paper" ? "btn-primary" : ""}`}
              onClick={() => navigate("paper")}
            >
              Paper
            </button>
            <button
              type="button"
              className="btn btn-sm"
              onClick={() => setLightMode((v) => !v)}
              aria-pressed={lightMode}
            >
              {lightMode ? "Dark Mode" : "Light Mode"}
            </button>
            <a
              href={SITE_COPY.githubUrl}
              target="_blank"
              rel="noreferrer"
              className="btn btn-sm"
            >
              GitHub ↗
            </a>
            <BackendStatusBadge />
            <a
              href="https://github.com/mr-radix"
              target="_blank"
              rel="noreferrer"
              className="badge badge-muted"
              style={{ textDecoration: "none", padding: "6px 12px" }}
              title="Author: Mr Radix"
            >
              Author: Mr Radix
            </a>
          </nav>
        </div>
        <div className="scroll-progress-track" aria-hidden="true">
          <div className="scroll-progress-fill" style={{ width: `${Math.round(scrollPct * 100)}%` }} />
        </div>
      </header>

      <main id="main-content" className={`nl-content-layer ${view === "landing" ? "" : "container"}`}>
        {fallbackNotice && (
          <div className="container" style={{ paddingTop: 12 }}>
            <div className="banner banner-warn" role="status">
              {fallbackNotice}
            </div>
          </div>
        )}

        {view === "landing" && (
          <LandingPage
            isSimpleView={isSimpleView}
            progressRef={progressRef}
            onOpenPlayground={(tab) => navigate("playground", tab)}
            onOpenEvidence={() => navigate("evidence")}
            onOpenDocs={() => navigate("docs")}
            onOpenPaper={() => navigate("paper")}
            onOpenLegal={() => navigate("legal", undefined, "privacy")}
          />
        )}
        <Suspense
          fallback={
            <div className="container" style={{ padding: "32px 0" }}>
              <div className="cg-loading-row muted" role="status" aria-live="polite">
                <span className="cg-spinner cg-spinner-md" aria-hidden="true" />
                <span>Loading view…</span>
              </div>
            </div>
          }
        >
          {view === "docs" && <DocsPortalPage />}
          {view === "playground" && <CheckCenter initialTab={activeToolTab} />}
          {view === "evidence" && (
            <EvidenceAndClaimsPage onOpenPlayground={() => navigate("playground", "benchmark")} />
          )}
          {view === "paper" && <PaperPage />}
          {view === "legal" && (
            <LegalAndPrivacyPage
              initialSection={legalSection}
              onOpenAccount={() => navigate("playground", "account")}
            />
          )}
        </Suspense>
      </main>

      <footer className="container nl-content-layer" style={{ padding: "24px 16px 40px", borderTop: "1px solid var(--glass-border)" }}>
        <div className="muted" style={{ fontSize: "0.82rem", display: "flex", justifyContent: "space-between", flexWrap: "wrap", gap: 12, alignItems: "center" }}>
          <span style={{ display: "inline-flex", alignItems: "center", gap: 8 }}>
            <img src="/logo-icon.svg" alt="" width="18" height="18" style={{ borderRadius: 4 }} />
            <span>ChainGuard-TRACE · Author: Mr Radix · Non-Commercial Personal &amp; Educational Use · Bitcoin only</span>
          </span>
          <nav aria-label="Footer legal navigation" style={{ display: "flex", gap: 8, flexWrap: "wrap", alignItems: "center" }}>
            <a href="/downloads/chainguard-trace-media-kit.pdf" download="chainguard-trace-media-kit.pdf" className="btn btn-sm">
              Media Kit (PDF)
            </a>
            <button type="button" className="btn btn-sm" onClick={() => navigate("legal", undefined, "privacy")}>
              Privacy Policy (DRAFT)
            </button>
            <button type="button" className="btn btn-sm" onClick={() => navigate("legal", undefined, "dpdp")}>
              DPDP Compliance
            </button>
            <button type="button" className="btn btn-sm" onClick={() => navigate("legal", undefined, "terms")}>
              Terms &amp; Acceptable Use (DRAFT)
            </button>
            <button type="button" className="btn btn-sm" onClick={() => navigate("legal", undefined, "takedown")}>
              Takedown &amp; Misuse
            </button>
          </nav>
        </div>
      </footer>
    </div>
    </BackendStatusProvider>
  );
}
