import { SITE_COPY } from "../content/copy";

export function AttributionBanner() {
  return (
    <aside className="banner banner-info" aria-label="Dataset attribution" style={{ marginBottom: 16 }}>
      <strong>Dataset Attribution:</strong> {SITE_COPY.attribution.source} ·{" "}
      <span className="badge badge-muted">{SITE_COPY.attribution.licence}</span> ·{" "}
      <a href={SITE_COPY.attribution.url} target="_blank" rel="noreferrer" style={{ color: "var(--accent)" }}>
        Source Link
      </a>{" "}
      — {SITE_COPY.attribution.statement}
    </aside>
  );
}
