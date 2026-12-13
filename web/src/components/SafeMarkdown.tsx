import type { ReactNode } from "react";

function sanitizeHref(href: string): string | null {
  const h = href.trim();
  if (/^(https?:\/\/|\/|#)/i.test(h)) return h;
  return null;
}

function renderInline(text: string): ReactNode[] {
  const tokens: ReactNode[] = [];
  const pattern = /(`[^`]+`|\*\*[^*]+\*\*|\*[^*]+\*|\[[^\]]+\]\([^)]+\))/g;
  let last = 0;
  let idx = 0;
  for (const m of text.matchAll(pattern)) {
    const start = m.index ?? 0;
    if (start > last) tokens.push(text.slice(last, start));
    const tok = m[0];
    if (tok.startsWith("`") && tok.endsWith("`")) {
      tokens.push(<code key={idx++} className="mono">{tok.slice(1, -1)}</code>);
    } else if (tok.startsWith("**") && tok.endsWith("**")) {
      tokens.push(<strong key={idx++}>{renderInline(tok.slice(2, -2))}</strong>);
    } else if (tok.startsWith("*") && tok.endsWith("*")) {
      tokens.push(<em key={idx++}>{renderInline(tok.slice(1, -1))}</em>);
    } else {
      const lm = tok.match(/^\[([^\]]+)\]\(([^)]+)\)$/);
      if (lm) {
        const safe = sanitizeHref(lm[2]);
        tokens.push(
          safe ? (
            <a key={idx++} href={safe} target={safe.startsWith("http") ? "_blank" : undefined} rel="noreferrer" style={{ color: "var(--accent-strong)" }}>
              {lm[1]}
            </a>
          ) : (
            <span key={idx++}>{lm[1]}</span>
          )
        );
      }
    }
    last = start + tok.length;
  }
  if (last < text.length) tokens.push(text.slice(last));
  return tokens;
}

export function SafeMarkdown({ markdown }: { markdown: string }) {
  const lines = markdown.split("\n");
  const blocks: ReactNode[] = [];
  let i = 0;
  let key = 0;

  while (i < lines.length) {
    const line = lines[i];

    // Fenced code block
    if (line.startsWith("```")) {
      const codeLines: string[] = [];
      i++;
      while (i < lines.length && !lines[i].startsWith("```")) {
        codeLines.push(lines[i]);
        i++;
      }
      i++;
      blocks.push(
        <pre key={key++} className="mono" style={{ padding: 12, borderRadius: 8, background: "var(--glass-alt)", overflowX: "auto", fontSize: "0.82rem" }}>
          {codeLines.join("\n")}
        </pre>
      );
      continue;
    }

    // Markdown table
    if (line.trim().startsWith("|") && i + 1 < lines.length && lines[i + 1].includes("---")) {
      const headerCells = line.split("|").slice(1, -1).map((c) => c.trim());
      i += 2;
      const rows: string[][] = [];
      while (i < lines.length && lines[i].trim().startsWith("|")) {
        rows.push(lines[i].split("|").slice(1, -1).map((c) => c.trim()));
        i++;
      }
      blocks.push(
        <div key={key++} style={{ overflowX: "auto", margin: "12px 0" }}>
          <table>
            <thead>
              <tr>{headerCells.map((c, ci) => <th key={ci}>{renderInline(c)}</th>)}</tr>
            </thead>
            <tbody>
              {rows.map((r, ri) => (
                <tr key={ri}>{r.map((c, ci) => <td key={ci}>{renderInline(c)}</td>)}</tr>
              ))}
            </tbody>
          </table>
        </div>
      );
      continue;
    }

    // Headings
    const hm = line.match(/^(#{1,3})\s+(.+)$/);
    if (hm) {
      const lvl = hm[1].length;
      const title = hm[2].trim();
      const slug = title.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "");
      if (lvl === 1) blocks.push(<h1 key={key++} id={slug} style={{ marginTop: 8 }}>{renderInline(title)}</h1>);
      else if (lvl === 2) blocks.push(<h2 key={key++} id={slug} className="section-title" style={{ marginTop: 18 }}>{renderInline(title)}</h2>);
      else blocks.push(<h3 key={key++} id={slug} style={{ marginTop: 14 }}>{renderInline(title)}</h3>);
      i++;
      continue;
    }

    // Unordered list
    if (/^[-*]\s+/.test(line)) {
      const items: string[] = [];
      while (i < lines.length && /^[-*]\s+/.test(lines[i])) {
        items.push(lines[i].replace(/^[-*]\s+/, ""));
        i++;
      }
      blocks.push(
        <ul key={key++} style={{ paddingLeft: 20 }}>
          {items.map((it, idx) => <li key={idx} style={{ marginBottom: 4 }}>{renderInline(it)}</li>)}
        </ul>
      );
      continue;
    }

    // Blank line
    if (!line.trim()) {
      i++;
      continue;
    }

    blocks.push(<p key={key++} style={{ margin: "8px 0" }}>{renderInline(line)}</p>);
    i++;
  }

  return <div>{blocks}</div>;
}
