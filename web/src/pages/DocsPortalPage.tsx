import { useEffect, useMemo, useRef, useState } from "react";
import docsIndex from "../generated/docsIndex.json";
import claimsData from "../generated/claimsData.json";
import { SITE_COPY } from "../content/copy";
import { SafeMarkdown } from "../components/SafeMarkdown";
import {
  CalibrationChart,
  DataAuditCharts,
  DriftAndPsiChart,
  MissingnessChart,
  ModelComparisonChart,
} from "../components/ManifestCharts";
import { PerStepShiftChart } from "../components/PerStepShiftChart";

interface DocPage {
  slug: string;
  title: string;
  source_path: string;
  version: string;
  commit: string;
  last_verified: string;
  evidence_footer: string;
  headings: { level: string; title: string; slug: string }[];
  markdown: string;
}

export function DocsPortalPage() {
  const pages = docsIndex.pages as DocPage[];
  const [activeSlug, setActiveSlug] = useState<string>(pages[0]?.slug ?? "00_front_matter");
  const [query, setQuery] = useState<string>("");
  const [selectedRole, setSelectedRole] = useState<string>("");
  const searchRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "/" && document.activeElement?.tagName !== "INPUT" && document.activeElement?.tagName !== "TEXTAREA") {
        e.preventDefault();
        searchRef.current?.focus();
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, []);

  const filteredPages = useMemo(() => {
    const q = query.trim().toLowerCase();
    let list = pages;
    if (selectedRole) {
      const rp = docsIndex.reader_paths.find((r) => r.role === selectedRole);
      if (rp) list = list.filter((p) => rp.slugs.includes(p.slug));
    }
    if (!q) return list;
    const tokens = q.split(/\s+/).filter(Boolean);
    return list.filter((p) => {
      const hay = `${p.title}\n${p.markdown}`.toLowerCase();
      return tokens.every((t) => hay.includes(t));
    });
  }, [pages, query, selectedRole]);

  const currentIdx = Math.max(0, pages.findIndex((p) => p.slug === activeSlug));
  const activePage = pages[currentIdx] ?? pages[0];
  const prevPage = currentIdx > 0 ? pages[currentIdx - 1] : null;
  const nextPage = currentIdx < pages.length - 1 ? pages[currentIdx + 1] : null;

  return (
    <div className="tab-panel-enter" style={{ padding: "22px 0" }}>
      {/* Focused Search & Reader-Path Header */}
      <div className="card" style={{ marginBottom: 18, padding: "18px 20px" }}>
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", flexWrap: "wrap", gap: 12 }}>
          <div>
            <div className="muted mono" style={{ fontSize: "0.76rem", letterSpacing: "0.03em" }}>
              DOCUMENTATION · {docsIndex.version} · COMMIT {docsIndex.commit} · VERIFIED {docsIndex.last_verified}
            </div>
            <h1 style={{ margin: "4px 0 4px", fontSize: "1.55rem", letterSpacing: "-0.02em" }}>
              ChainGuard-TRACE Reference Book
            </h1>
            <p className="muted" style={{ margin: 0, fontSize: "0.86rem" }}>
              Offline-indexed technical, protocol, governance, and operations documentation.
            </p>
          </div>
          <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }} className="no-print">
            <a href="/downloads/BOOK.md" download="chainguard_trace_reference_book.md" className="btn btn-sm">
              Download Full Book
            </a>
            <a href="/downloads/CITATION.cff" download className="btn btn-sm">
              CITATION.cff
            </a>
          </div>
        </div>

        <div style={{ display: "flex", gap: 10, flexWrap: "wrap", marginTop: 14, alignItems: "center" }} className="no-print">
          <div style={{ position: "relative", flex: "1 1 240px", maxWidth: 340 }}>
            <input
              ref={searchRef}
              type="search"
              aria-label="Search documentation"
              placeholder="Search docs (press / to focus)..."
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              style={{
                width: "100%",
                padding: "8px 12px",
                borderRadius: 8,
                border: "1px solid var(--glass-border)",
                background: "var(--glass-alt)",
                color: "var(--fg)",
                fontSize: "0.86rem",
              }}
            />
          </div>
          <div style={{ display: "flex", gap: 6, flexWrap: "wrap", alignItems: "center" }}>
            <span className="muted" style={{ fontSize: "0.78rem", fontWeight: 600 }}>Reader path:</span>
            <button type="button" className={`btn btn-sm ${selectedRole === "" ? "btn-primary" : ""}`} onClick={() => setSelectedRole("")}>
              All ({pages.length})
            </button>
            {docsIndex.reader_paths.map((rp) => (
              <button
                key={rp.role}
                type="button"
                className={`btn btn-sm ${selectedRole === rp.role ? "btn-primary" : ""}`}
                onClick={() => {
                  setSelectedRole(rp.role);
                  if (rp.slugs[0]) setActiveSlug(rp.slugs[0]);
                }}
              >
                {rp.role}
              </button>
            ))}
          </div>
        </div>
      </div>

      <div className="docs-layout">
        {/* Left Chapter Sidebar */}
        <aside className="card no-print docs-sidebar" aria-label="Documentation chapters">
          <div className="muted" style={{ fontSize: "0.74rem", fontWeight: 700, letterSpacing: "0.05em", marginBottom: 8, padding: "0 6px" }}>
            CHAPTERS ({filteredPages.length})
          </div>
          {filteredPages.length === 0 ? (
            <p className="muted" style={{ fontSize: "0.82rem", padding: "6px" }}>
              No chapters match "{query}".
            </p>
          ) : (
            <nav style={{ display: "grid", gap: 2 }}>
              {filteredPages.map((p) => (
                <button
                  key={p.slug}
                  type="button"
                  className={`docs-nav-item ${p.slug === activePage.slug ? "active" : ""}`}
                  onClick={() => {
                    setActiveSlug(p.slug);
                    window.scrollTo({ top: 0, behavior: "smooth" });
                  }}
                >
                  <span>{p.title}</span>
                </button>
              ))}
            </nav>
          )}
        </aside>

        {/* Right Article Reader */}
        <article className="card tab-panel-enter" key={activePage.slug} style={{ padding: "24px 26px" }}>
          <div className="muted mono" style={{ fontSize: "0.75rem", marginBottom: 10, display: "flex", justifyContent: "space-between", flexWrap: "wrap", gap: 8 }}>
            <span>Docs / {activePage.title}</span>
            <span>{activePage.version} · {activePage.commit} · Verified {activePage.last_verified}</span>
          </div>

          {activePage.headings.length > 1 && (
            <div className="banner banner-info" style={{ marginBottom: 16, fontSize: "0.8rem", display: "flex", flexWrap: "wrap", gap: "4px 10px", alignItems: "center" }}>
              <strong>On this page:</strong>
              {activePage.headings.slice(0, 7).map((h) => (
                <a key={h.slug} href={`#${h.slug}`} style={{ color: "var(--accent-strong)", textDecoration: "none" }}>
                  {h.title}
                </a>
              ))}
            </div>
          )}

          <div className="docs-prose">
            <SafeMarkdown markdown={activePage.markdown} />
          </div>

          {activePage.slug === "03_data" && (
            <div style={{ display: "grid", gap: 14, marginTop: 18 }}>
              <DataAuditCharts />
              <div className="card">
                <h3 style={{ margin: "0 0 8px", fontSize: "1rem" }}>Publication Figure: Dataset Class Composition &amp; Before/After Leakage Fix</h3>
                <img
                  src="/paper-figures/fig0_data_audit.png"
                  alt="Dataset Class Composition and Before vs After Leakage Fix"
                  style={{ width: "100%", borderRadius: 8, border: "1px solid var(--glass-border)" }}
                />
              </div>
            </div>
          )}

          {(activePage.slug === "00_front_matter" || activePage.slug === "05_models") && (
            <div style={{ display: "grid", gap: 14, marginTop: 18 }}>
              <ModelComparisonChart />
              <PerStepShiftChart series={claimsData.per_step_series} />
            </div>
          )}

          {activePage.slug === "06_reliability_layer" && (
            <div style={{ display: "grid", gap: 14, marginTop: 18 }}>
              <DriftAndPsiChart />
              <CalibrationChart activeIdx={1} />
            </div>
          )}

          {(activePage.slug === "18_reproducibility" || activePage.slug === "21_appendices") && (
            <div style={{ display: "grid", gap: 14, marginTop: 18 }}>
              <MissingnessChart activeIdx={0} />
            </div>
          )}

          <div className="banner banner-info" style={{ marginTop: 22, fontSize: "0.8rem", display: "flex", justifyContent: "space-between", flexWrap: "wrap", gap: 8, alignItems: "center" }}>
            <div style={{ minWidth: 0 }}>
              <SafeMarkdown markdown={`**Evidence Footer:** ${activePage.evidence_footer}`} />
            </div>
            <a href={`${SITE_COPY.githubUrl}/issues`} target="_blank" rel="noreferrer" className="btn btn-sm no-print">
              Report an Issue ↗
            </a>
          </div>

          {/* VitePress-style Previous / Next Cards */}
          <div className="docs-pager-grid no-print">
            {prevPage ? (
              <button
                type="button"
                className="panel"
                style={{ textAlign: "left", cursor: "pointer" }}
                onClick={() => {
                  setActiveSlug(prevPage.slug);
                  window.scrollTo({ top: 0, behavior: "smooth" });
                }}
              >
                <div className="muted" style={{ fontSize: "0.74rem", marginBottom: 2 }}>← Previous</div>
                <strong style={{ fontSize: "0.88rem" }}>{prevPage.title}</strong>
              </button>
            ) : <span />}
            {nextPage ? (
              <button
                type="button"
                className="panel"
                style={{ textAlign: "right", cursor: "pointer" }}
                onClick={() => {
                  setActiveSlug(nextPage.slug);
                  window.scrollTo({ top: 0, behavior: "smooth" });
                }}
              >
                <div className="muted" style={{ fontSize: "0.74rem", marginBottom: 2 }}>Next →</div>
                <strong style={{ fontSize: "0.88rem" }}>{nextPage.title}</strong>
              </button>
            ) : <span />}
          </div>
        </article>
      </div>
    </div>
  );
}
