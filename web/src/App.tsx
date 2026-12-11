import { useEffect, useState } from "react";
import { SITE_COPY } from "./content/copy";
import { LandingPage } from "./pages/LandingPage";

type View = "landing" | "check-center";

export function App() {
  const [view, setView] = useState<View>("landing");
  const [lightMode, setLightMode] = useState<boolean>(() => {
    try {
      return localStorage.getItem("cg_theme") === "light";
    } catch {
      return false;
    }
  });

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

  return (
    <div>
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
              setView("landing");
            }}
          >
            <span>ChainGuard-TRACE</span>
            <span className="badge badge-muted">Research Demo</span>
          </a>

          <nav className="nav-links" aria-label="Primary navigation">
            <button
              type="button"
              className={`btn btn-sm ${view === "landing" ? "btn-primary" : ""}`}
              onClick={() => setView("landing")}
            >
              Overview
            </button>
            <button
              type="button"
              className={`btn btn-sm ${view === "check-center" ? "btn-primary" : ""}`}
              onClick={() => setView("check-center")}
            >
              Check Center
            </button>
            <button
              type="button"
              className="btn btn-sm"
              onClick={() => setLightMode((v) => !v)}
              aria-pressed={lightMode}
            >
              {lightMode ? "Dark Mode" : "Light Mode"}
            </button>
          </nav>
        </div>
      </header>

      <main id="main-content" className="container">
        {view === "landing" ? (
          <LandingPage onOpenCheckCenter={() => setView("check-center")} />
        ) : (
          <section className="section">
            <h1 className="section-title">Check Center</h1>
            <p className="muted">
              Interactive tools (Benchmark Explorer, Model Lab, Row Upload, Heuristics Lab, Live On-Chain Check) are being wired in Phases 2–5.
            </p>
            <button type="button" className="btn" onClick={() => setView("landing")}>
              Back to Overview
            </button>
          </section>
        )}
      </main>

      <footer className="container" style={{ padding: "24px 16px 40px", borderTop: "1px solid var(--border)" }}>
        <div className="muted" style={{ fontSize: "0.82rem", display: "flex", justifyContent: "space-between", flexWrap: "wrap", gap: 8 }}>
          <span>ChainGuard-TRACE · Non-Commercial Personal &amp; Educational Use</span>
          <span>Bitcoin only · Leads for human review, not findings of fact</span>
        </div>
      </footer>
    </div>
  );
}
