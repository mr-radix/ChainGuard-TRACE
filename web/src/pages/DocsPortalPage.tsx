import { useMemo, useState } from "react";
import docsIndex from "../generated/docsIndex.json";
import { SITE_COPY } from "../content/copy";
import { SafeMarkdown } from "../components/SafeMarkdown";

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

export function DocsPortalPage({
  onOpenPlayground,
  onOpenEvidence,
}: {
  onOpenPlayground: () => void;
  onOpenEvidence: () => void;
}) {
  const pages = docsIndex.pages as DocPage[];
  const [activeSlug, setActiveSlug] = useState<string>(pages[0]?.slug ?? "00_front_matter");
  const [query, setQuery] = useState<string>("");
  const [selectedRole, setSelectedRole] = useState<string>("");

  const filteredPages = useMemo(() => {
    const q = query.trim().toLowerCase();
    let list = pages;
    if (selectedRole) {
      const rp = docsIndex.reader_paths.find((r) => r.role === selectedRole);
      if (rp) list = list.filter((p) => rp.slugs.includes(p.slug));
    }
    if (!q) return list;
    return list.filter(
      (p) => p.title.toLowerCase().includes(q) || p.markdown.toLowerCase().includes(q)
    );
  }, [pages, query, selectedRole]);

  const currentIdx = Math.max(0, pages.findIndex((p) => p.slug === activeSlug));
  const activePage = pages[currentIdx] ?? pages[0];
  const prevPage = currentIdx > 0 ? pages[currentIdx - 1] : null;
  const nextPage = currentIdx < pages.length - 1 ? pages[currentIdx + 1] : null;

  return (
    <div className="tab-panel-enter" style={{ padding: "22px 0" }}>
      <div className="card" style={{ marginBottom: 16 }}>
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 10 }}>
          <div>
            <div className="muted mono" style={{ fontSize: "0.78rem" }}>
              DOCS PORTAL · {docsIndex.version} · Commit {docsIndex.commit} · Last Verified {docsIndex.last_verified}
            </div>
            <h1 style={{ margin: "4px 0 0", fontSize: "1.45rem" }}>ChainGuard-TRACE Documentation</h1>
          </div>
          <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }} className="no-print">
            <a href="/downloads/BOOK.md" download className="btn btn-sm">Download BOOK.md</a>
            <a href="/downloads/CITATION.cff" download className="btn btn-sm">CITATION.cff</a>
            <button type="button" className="btn btn-sm btn-primary" onClick={onOpenPlayground}>
              Open Playground
            </button>
          </div>
        </div>

        <div style={{ display: "flex", gap: 8, flexWrap: "wrap", marginTop: 12, alignItems: "center" }} className="no-print">
          <input
            type="search"
            aria-label="Search documentation"
            placeholder="Search docs (offline full-text)..."
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            style={{ padding: "6px 10px", borderRadius: 6, border: "1px solid var(--glass-border)", background: "var(--glass-alt)", color: "var(--fg)", minWidth: 220 }}
          />
          <span className="muted" style={{ fontSize: "0.8rem" }}>Reader path:</span>
          <button type="button" className={`btn btn-sm ${selectedRole === "" ? "btn-primary" : ""}`} onClick={() => setSelectedRole("")}>
            All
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

      <div style={{ display: "grid", gridTemplateColumns: "minmax(220px, 280px) 1fr", gap: 16, alignItems: "start" }}>
        {/* Sidebar Tree */}
        <aside className="card no-print" aria-label="Documentation chapters" style={{ maxHeight: "74vh", overflowY: "auto" }}>
          <div className="muted" style={{ fontSize: "0.78rem", fontWeight: 700, marginBottom: 8 }}>
            CHAPTERS ({filteredPages.length})
          </div>
          <nav style={{ display: "grid", gap: 4 }}>
            {filteredPages.map((p) => (
              <button
                key={p.slug}
                type="button"
                className={`btn btn-sm ${p.slug === activePage.slug ? "btn-primary" : ""}`}
                style={{ justifyContent: "flex-start", textAlign: "left" }}
                onClick={() => setActiveSlug(p.slug)}
              >
                {p.title}
              </button>
            ))}
          </nav>
        </aside>

        {/* Main Document Pane */}
        <article className="card tab-panel-enter" key={activePage.slug}>
          <div className="muted mono" style={{ fontSize: "0.76rem", marginBottom: 8 }}>
            Docs / {activePage.source_path} · {activePage.version} · {activePage.commit} · Verified {activePage.last_verified}
          </div>

          {activePage.headings.length > 1 && (
            <div className="banner banner-info" style={{ marginBottom: 14, fontSize: "0.8rem" }}>
              <strong>On this page:</strong>{" "}
              {activePage.headings.slice(0, 6).map((h, i) => (
                <span key={h.slug}>
                  {i > 0 && " · "}
                  <a href={`#${h.slug}`} style={{ color: "var(--accent-strong)" }}>{h.title}</a>
                </span>
              ))}
            </div>
          )}

          <SafeMarkdown markdown={activePage.markdown} />

          <div className="banner banner-info" style={{ marginTop: 18, fontSize: "0.8rem", display: "flex", justifyContent: "space-between", flexWrap: "wrap", gap: 8 }}>
            <span>
              <strong>Evidence Footer:</strong> <span className="mono">{activePage.evidence_footer}</span>
            </span>
            <span style={{ display: "flex", gap: 10 }}>
              <button type="button" className="btn btn-sm" onClick={onOpenEvidence}>Evidence &amp; Claims</button>
              <a href={`${SITE_COPY.githubUrl}/issues`} target="_blank" rel="noreferrer" className="btn btn-sm">
                Report an Issue ↗
              </a>
            </span>
          </div>

          <div style={{ display: "flex", justifyContent: "space-between", marginTop: 14, gap: 10, flexWrap: "wrap" }} className="no-print">
            {prevPage ? (
              <button type="button" className="btn btn-sm" onClick={() => setActiveSlug(prevPage.slug)}>
                ← {prevPage.title}
              </button>
            ) : <span />}
            {nextPage && (
              <button type="button" className="btn btn-sm" onClick={() => setActiveSlug(nextPage.slug)}>
                {nextPage.title} →
              </button>
            )}
          </div>
        </article>
      </div>
    </div>
  );
}
