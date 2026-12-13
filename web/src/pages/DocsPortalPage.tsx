import { useEffect, useMemo, useRef, useState } from "react";
import { ChainGuardLogo } from "../components/ChainGuardLogo";
import {
  CalibrationChart,
  DataAuditCharts,
  DriftAndPsiChart,
  MissingnessChart,
  ModelComparisonChart,
} from "../components/ManifestCharts";
import { PerStepShiftChart } from "../components/PerStepShiftChart";
import { SafeMarkdown } from "../components/SafeMarkdown";
import { SITE_COPY } from "../content/copy";
import claimsData from "../generated/claimsData.json";
import docsIndex from "../generated/docsIndex.json";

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

function estimateReadMinutes(md: string): number {
  const words = md.trim().split(/\s+/).filter(Boolean).length;
  return Math.max(1, Math.round(words / 210));
}

export function DocsPortalPage() {
  const pages = docsIndex.pages as DocPage[];
  const [activeSlug, setActiveSlug] = useState<string>(pages[0]?.slug ?? "00_front_matter");
  const [query, setQuery] = useState<string>("");
  const [selectedRole, setSelectedRole] = useState<string>("");
  const [viewMode, setViewMode] = useState<"reader" | "atlas">("reader");
  const [focusMode, setFocusMode] = useState<boolean>(false);
  const [proseScale, setProseScale] = useState<"sm" | "md" | "lg">("md");
  const [copied, setCopied] = useState<boolean>(false);
  const searchRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      const tag = document.activeElement?.tagName;
      if (
        (e.key === "/" && tag !== "INPUT" && tag !== "TEXTAREA") ||
        ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k")
      ) {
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
  const readMins = estimateReadMinutes(activePage.markdown);

  const proseFontSize =
    proseScale === "sm" ? "0.9rem" : proseScale === "lg" ? "1.08rem" : "0.98rem";

  const openChapter = (slug: string) => {
    setActiveSlug(slug);
    setViewMode("reader");
    window.scrollTo({ top: 0, behavior: "smooth" });
  };

  const copyChapterMarkdown = async () => {
    try {
      await navigator.clipboard?.writeText(activePage.markdown);
      setCopied(true);
      window.setTimeout(() => setCopied(false), 1800);
    } catch {
      setCopied(false);
    }
  };

  return (
    <div className="tab-panel-enter" style={{ padding: "22px 0" }}>
      {/* Top Studio Command Bar */}
      <div className="card" style={{ marginBottom: 18, padding: "18px 20px" }}>
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", flexWrap: "wrap", gap: 12 }}>
          <div>
            <div style={{ display: "flex", alignItems: "center", gap: 10, marginBottom: 4 }}>
              <ChainGuardLogo size={26} showWordmark={false} variant="stamp" />
              <div className="kicker" style={{ fontSize: "0.72rem" }}>
                DOCUMENTATION STUDIO · {docsIndex.version} · COMMIT {docsIndex.commit} · VERIFIED {docsIndex.last_verified}
              </div>
            </div>
            <h1 style={{ margin: "4px 0 4px", fontSize: "1.6rem", fontWeight: 300, letterSpacing: "-0.02em" }}>
              ChainGuard-TRACE Reference Book
            </h1>
            <p className="muted" style={{ margin: 0, fontSize: "0.86rem" }}>
              Offline-indexed technical, protocol, governance, and operations documentation ({pages.length} chapters).
            </p>
          </div>
          <div style={{ display: "flex", gap: 8, flexWrap: "wrap", alignItems: "center" }} className="no-print">
            <div
              role="group"
              aria-label="Documentation view mode"
              style={{
                display: "inline-flex",
                gap: 4,
                padding: 3,
                borderRadius: 999,
                border: "1px solid var(--glass-border)",
                background: "var(--glass-alt)",
              }}
            >
              <button
                type="button"
                className={`btn btn-sm ${viewMode === "reader" ? "btn-primary" : ""}`}
                onClick={() => setViewMode("reader")}
              >
                Studio Reader
              </button>
              <button
                type="button"
                className={`btn btn-sm ${viewMode === "atlas" ? "btn-primary" : ""}`}
                onClick={() => setViewMode("atlas")}
              >
                Chapter Atlas ({filteredPages.length})
              </button>
            </div>
            <a href="/downloads/chainguard-trace-book-documentation.pdf" download="chainguard_trace_book_documentation.pdf" className="btn btn-sm btn-primary">
              Full Documentation (PDF)
            </a>
            <a href="/downloads/BOOK.md" download="chainguard_trace_reference_book.md" className="btn btn-sm">
              Download Book (MD)
            </a>
            <a href="/downloads/CITATION.cff" download className="btn btn-sm">
              CITATION.cff
            </a>
          </div>
        </div>

        <div style={{ display: "flex", gap: 10, flexWrap: "wrap", marginTop: 14, alignItems: "center" }} className="no-print">
          <div style={{ position: "relative", flex: "1 1 240px", maxWidth: 360 }}>
            <input
              ref={searchRef}
              type="search"
              aria-label="Search documentation"
              placeholder="Search docs (/ or Ctrl+K)..."
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              style={{
                width: "100%",
                padding: "9px 14px",
                borderRadius: 999,
                border: "1px solid var(--glass-border)",
                background: "var(--glass-alt)",
                color: "var(--fg)",
                fontSize: "0.86rem",
              }}
            />
          </div>
          <div style={{ display: "flex", gap: 6, flexWrap: "wrap", alignItems: "center" }}>
            <span className="muted" style={{ fontSize: "0.78rem", fontWeight: 500 }}>Reader path:</span>
            <button
              type="button"
              className={`btn btn-sm ${selectedRole === "" ? "btn-primary" : ""}`}
              onClick={() => setSelectedRole("")}
            >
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

      {viewMode === "atlas" ? (
        /* Chapter Atlas Card Grid View */
        <section aria-label="Chapter Atlas" className="docs-atlas-grid">
          {filteredPages.length === 0 ? (
            <div className="card">
              <p className="muted" style={{ margin: 0 }}>No chapters match "{query}".</p>
            </div>
          ) : (
            filteredPages.map((p, idx) => {
              const isCurrent = p.slug === activePage.slug;
              const mins = estimateReadMinutes(p.markdown);
              return (
                <button
                  key={p.slug}
                  type="button"
                  className="card card-interactive docs-atlas-card"
                  style={{
                    borderColor: isCurrent ? "var(--fg)" : undefined,
                  }}
                  onClick={() => openChapter(p.slug)}
                >
                  <div>
                    <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 8, marginBottom: 8 }}>
                      <span className="badge badge-muted mono">
                        CH {String(idx).padStart(2, "0")}
                      </span>
                      <span className="muted mono" style={{ fontSize: "0.74rem" }}>
                        {mins} min · {p.headings.length} sections
                      </span>
                    </div>
                    <div style={{ fontSize: "1rem", fontWeight: 500, color: "var(--fg)", lineHeight: 1.3 }}>
                      {p.title}
                    </div>
                  </div>
                  <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", width: "100%" }}>
                    <span className="muted mono" style={{ fontSize: "0.72rem" }}>{p.source_path}</span>
                    <span style={{ fontSize: "0.8rem", fontWeight: 500, color: "var(--fg)" }}>
                      {isCurrent ? "Reading →" : "Open →"}
                    </span>
                  </div>
                </button>
              );
            })
          )}
        </section>
      ) : (
        /* 3-Column Studio Reader View */
        <div className={`docs-layout ${focusMode ? "docs-focus" : ""}`}>
          {!focusMode && (
            <aside className="card no-print docs-sidebar" aria-label="Documentation chapters">
              <div className="kicker" style={{ fontSize: "0.7rem", marginBottom: 8, padding: "0 6px" }}>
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
                      onClick={() => openChapter(p.slug)}
                    >
                      <span>{p.title}</span>
                    </button>
                  ))}
                </nav>
              )}
            </aside>
          )}

          {/* Center Article Reader */}
          <article className="card tab-panel-enter" key={activePage.slug} style={{ padding: "22px 26px" }}>
            <div
              className="no-print"
              style={{
                display: "flex",
                justifyContent: "space-between",
                alignItems: "center",
                flexWrap: "wrap",
                gap: 8,
                paddingBottom: 12,
                marginBottom: 16,
                borderBottom: "1px solid var(--glass-border)",
              }}
            >
              <div className="muted mono" style={{ fontSize: "0.75rem" }}>
                Docs / {activePage.title} · {readMins} min read
              </div>
              <div style={{ display: "flex", gap: 6, flexWrap: "wrap", alignItems: "center" }}>
                <button
                  type="button"
                  className="btn btn-sm"
                  aria-label="Smaller text"
                  aria-pressed={proseScale === "sm"}
                  onClick={() => setProseScale("sm")}
                >
                  A-
                </button>
                <button
                  type="button"
                  className="btn btn-sm"
                  aria-label="Default text"
                  aria-pressed={proseScale === "md"}
                  onClick={() => setProseScale("md")}
                >
                  A
                </button>
                <button
                  type="button"
                  className="btn btn-sm"
                  aria-label="Larger text"
                  aria-pressed={proseScale === "lg"}
                  onClick={() => setProseScale("lg")}
                >
                  A+
                </button>
                <button
                  type="button"
                  className={`btn btn-sm ${focusMode ? "btn-primary" : ""}`}
                  aria-pressed={focusMode}
                  onClick={() => setFocusMode((v) => !v)}
                >
                  {focusMode ? "Exit Focus" : "Focus Mode"}
                </button>
                <button type="button" className="btn btn-sm" onClick={copyChapterMarkdown}>
                  {copied ? "Copied" : "Copy MD"}
                </button>
              </div>
            </div>

            <div className="docs-prose" style={{ fontSize: proseFontSize }}>
              <SafeMarkdown markdown={activePage.markdown} />
            </div>

            {activePage.slug === "03_data" && (
              <div style={{ display: "grid", gap: 14, marginTop: 18 }}>
                <DataAuditCharts />
                <div className="card">
                  <h3 style={{ margin: "0 0 8px", fontSize: "1rem" }}>
                    Publication Figure: Dataset Class Composition &amp; Before/After Leakage Fix
                  </h3>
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

            {activePage.slug === "18_reproducibility" && (
              <div style={{ display: "grid", gap: 14, marginTop: 18 }}>
                <MissingnessChart activeIdx={0} />
              </div>
            )}

            <div
              className="banner banner-info"
              style={{
                marginTop: 22,
                fontSize: "0.8rem",
                display: "flex",
                justifyContent: "space-between",
                flexWrap: "wrap",
                gap: 8,
                alignItems: "center",
              }}
            >
              <div style={{ minWidth: 0 }}>
                <SafeMarkdown markdown={`**Evidence Footer:** ${activePage.evidence_footer}`} />
              </div>
              <a
                href={`${SITE_COPY.githubUrl}/issues`}
                target="_blank"
                rel="noreferrer"
                className="btn btn-sm no-print"
              >
                Report an Issue ↗
              </a>
            </div>

            <div className="docs-pager-grid no-print">
              {prevPage ? (
                <button
                  type="button"
                  className="panel"
                  style={{ textAlign: "left", cursor: "pointer" }}
                  onClick={() => openChapter(prevPage.slug)}
                >
                  <div className="muted" style={{ fontSize: "0.74rem", marginBottom: 2 }}>
                    ← Previous
                  </div>
                  <strong style={{ fontSize: "0.88rem" }}>{prevPage.title}</strong>
                </button>
              ) : (
                <span />
              )}
              {nextPage ? (
                <button
                  type="button"
                  className="panel"
                  style={{ textAlign: "right", cursor: "pointer" }}
                  onClick={() => openChapter(nextPage.slug)}
                >
                  <div className="muted" style={{ fontSize: "0.74rem", marginBottom: 2 }}>
                    Next →
                  </div>
                  <strong style={{ fontSize: "0.88rem" }}>{nextPage.title}</strong>
                </button>
              ) : (
                <span />
              )}
            </div>
          </article>

          {/* Right Sticky "On This Page" Outline Rail */}
          {!focusMode && (
            <aside className="card no-print docs-toc-rail" aria-label="On this page">
              <div className="kicker" style={{ fontSize: "0.7rem", marginBottom: 8 }}>
                ON THIS PAGE
              </div>
              {activePage.headings.length === 0 ? (
                <p className="muted" style={{ fontSize: "0.78rem", margin: 0 }}>
                  Overview chapter
                </p>
              ) : (
                <nav style={{ display: "grid", gap: 2 }}>
                  {activePage.headings.map((h) => (
                    <a
                      key={h.slug}
                      href={`#${h.slug}`}
                      className="docs-toc-link"
                      style={{ paddingLeft: h.level === "3" ? 16 : 8 }}
                    >
                      {h.title}
                    </a>
                  ))}
                </nav>
              )}
              <hr className="hairline" style={{ margin: "12px 0" }} />
              <div className="muted mono" style={{ fontSize: "0.72rem", lineHeight: 1.5 }}>
                Source: {activePage.source_path}
                <br />
                Verified: {activePage.last_verified}
              </div>
            </aside>
          )}
        </div>
      )}
    </div>
  );
}
