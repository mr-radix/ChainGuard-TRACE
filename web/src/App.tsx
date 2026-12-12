import { useEffect, useState } from "react";
import { NetworkBackdrop } from "./components/NetworkBackdrop";
import { SITE_COPY } from "./content/copy";
import { CheckCenter, type TabId } from "./pages/CheckCenter";
import { DocsPortalPage } from "./pages/DocsPortalPage";
import { EvidenceAndClaimsPage } from "./pages/EvidenceAndClaimsPage";
import { LandingPage } from "./pages/LandingPage";
import { LegalAndPrivacyPage, type LegalSection } from "./pages/LegalAndPrivacyPage";
import { PaperPage } from "./pages/PaperPage";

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
  const [lightMode, setLightMode] = useState<boolean>(() => {
    try {
      return localStorage.getItem("cg_theme") !== "dark";
    } catch {
      return true;
    }
  });

  useEffect(() => {
    const onPopState = () => {
      setView(viewFromPath(window.location.pathname));
    };
    window.addEventListener("popstate", onPopState);
    return () => window.removeEventListener("popstate", onPopState);
  }, []);

  useEffect(() => {
    const onScroll = () => {
      const doc = document.documentElement;
      const max = doc.scrollHeight - window.innerHeight;
      setScrollPct(max > 0 ? Math.min(1, Math.max(0, window.scrollY / max)) : 0);
    };
    onScroll();
    window.addEventListener("scroll", onScroll, { passive: true });
    return () => window.removeEventListener("scroll", onScroll);
  }, [view]);

  useEffect(() => {
    const root = document.documentElement;
    if (lightMode) {
      root.classList.add("light");
      try { localStorage.setItem("cg_theme", "light"); } catch { /* ignore */ }
    } else {
      root.classList.remove("light");
      try { localStorage.setItem("cg_theme", "dark"); } catch { /* ignore */ }
    }
  }, [lightMode]);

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
    <div>
      <div className="ambient-backdrop" aria-hidden="true">
        <div className="ambient-orb ambient-orb-1" />
        <div className="ambient-orb ambient-orb-2" />
      </div>
      <NetworkBackdrop lightMode={lightMode} />

      <a className="skip-link" href="#main-content">
        Skip to main content
      </a>

      <div className="demo-banner" role="banner">
        {SITE_COPY.demoBanner}
      </div>

      <header className="site-header">
        <div className="container header-inner">
          <a
            href="#top"
            className="brand"
            onClick={(e) => {
              e.preventDefault();
              navigate("landing");
            }}
          >
            <span className="status-dot" aria-hidden="true" />
            <span>ChainGuard-TRACE</span>
            <span className="badge badge-muted">Research Demo</span>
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
              className={`btn btn-sm ${view === "docs" ? "btn-primary" : ""}`}
              onClick={() => navigate("docs")}
            >
              Docs
            </button>
            <button
              type="button"
              className={`btn btn-sm ${view === "playground" ? "btn-primary" : ""}`}
              onClick={() => navigate("playground")}
            >
              Playground
            </button>
            <button
              type="button"
              className={`btn btn-sm ${view === "evidence" ? "btn-primary" : ""}`}
              onClick={() => navigate("evidence")}
            >
              Evidence &amp; Claims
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
            <a
              href="https://github.com/mr-radix"
              target="_blank"
              rel="noreferrer"
              className="badge badge-muted"
              style={{ textDecoration: "none", padding: "5px 12px" }}
              title="Author: Mr Radix"
            >
              Author: Mr Radix
            </a>
          </nav>
        </div>
        <div className="scroll-progress-track" aria-hidden="true">
          <div className="scroll-progress-fill" style={{ transform: `scaleX(${scrollPct})` }} />
        </div>
      </header>

      <main id="main-content" className="container">
        {view === "landing" && (
          <LandingPage
            onOpenPlayground={(tab) => navigate("playground", tab)}
            onOpenEvidence={() => navigate("evidence")}
          />
        )}
        {view === "docs" && (
          <DocsPortalPage
            onOpenPlayground={() => navigate("playground", "home")}
            onOpenEvidence={() => navigate("evidence")}
          />
        )}
        {view === "playground" && (
          <CheckCenter
            initialTab={activeToolTab}
            onNavigate={(target) => navigate(target)}
          />
        )}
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
      </main>

      <footer className="container" style={{ padding: "24px 16px 40px", borderTop: "1px solid var(--glass-border)" }}>
        <div className="muted" style={{ fontSize: "0.82rem", display: "flex", justifyContent: "space-between", flexWrap: "wrap", gap: 12, alignItems: "center" }}>
          <span>ChainGuard-TRACE · Non-Commercial Personal &amp; Educational Use · Bitcoin only</span>
          <nav aria-label="Footer legal navigation" style={{ display: "flex", gap: 8, flexWrap: "wrap", alignItems: "center" }}>
            <button type="button" className="btn btn-sm" onClick={() => navigate("docs")}>
              Docs
            </button>
            <button type="button" className="btn btn-sm" onClick={() => navigate("playground")}>
              Playground
            </button>
            <button type="button" className="btn btn-sm" onClick={() => navigate("paper")}>
              Paper
            </button>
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
            <a href={SITE_COPY.githubUrl} target="_blank" rel="noreferrer" className="btn btn-sm">
              GitHub ↗
            </a>
          </nav>
        </div>
      </footer>
    </div>
  );
}
