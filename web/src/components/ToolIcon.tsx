export type ToolIconId =
  | "home"
  | "tour"
  | "benchmark"
  | "model-lab"
  | "break-it"
  | "rows"
  | "graph"
  | "heuristics"
  | "live"
  | "api-sandbox"
  | "methodology"
  | "account";

interface Props {
  id: ToolIconId;
  size?: number;
}

export function ToolIcon({ id, size = 34 }: Props) {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 48 48"
      fill="none"
      aria-hidden="true"
      style={{ flexShrink: 0, borderRadius: Math.round(size * 0.24) }}
    >
      <rect
        width="48"
        height="48"
        rx="11"
        fill="var(--surface)"
        stroke="var(--glass-border)"
        strokeWidth="1.4"
      />
      {/* Subtle shared spiral orbit inspired by main Black Hole + Galaxy emblem */}
      <path
        d="M 10 32 C 8 20, 17 9, 30 10"
        stroke="var(--fg-muted)"
        strokeWidth="1.2"
        strokeLinecap="round"
        opacity="0.45"
      />

      {id === "benchmark" && (
        <>
          <ellipse cx="24" cy="24" rx="14" ry="5.5" transform="rotate(-22 24 24)" stroke="var(--warn)" strokeWidth="1.6" />
          <circle cx="24" cy="24" r="5.5" fill="var(--bg)" stroke="var(--fg)" strokeWidth="1.6" />
          <circle cx="13" cy="30" r="2.2" fill="var(--fg)" />
          <circle cx="35" cy="18" r="2.2" fill="var(--warn)" />
        </>
      )}

      {id === "model-lab" && (
        <>
          <path d="M 11 32 L 19 20 L 27 23 L 36 13" stroke="var(--fg)" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" />
          <path d="M 11 28 L 21 26 L 28 33 L 37 31" stroke="var(--warn)" strokeWidth="1.6" strokeDasharray="2.2 2" strokeLinecap="round" />
          <circle cx="19" cy="20" r="2.3" fill="var(--fg)" />
          <circle cx="28" cy="33" r="2.3" fill="var(--warn)" />
        </>
      )}

      {id === "break-it" && (
        <>
          <path d="M 13 24 A 11 11 0 0 1 29 14" stroke="var(--fg)" strokeWidth="1.8" strokeLinecap="round" />
          <path d="M 35 24 A 11 11 0 0 1 19 34" stroke="var(--danger)" strokeWidth="1.8" strokeLinecap="round" />
          <path d="M 24 14 L 22 23 L 27 25 L 23 35" stroke="var(--warn)" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" />
        </>
      )}

      {id === "rows" && (
        <>
          <rect x="12" y="14" width="24" height="5" rx="2" stroke="var(--fg)" strokeWidth="1.5" />
          <rect x="12" y="22" width="24" height="5" rx="2" stroke="var(--warn)" strokeWidth="1.5" strokeDasharray="3 2" />
          <rect x="12" y="30" width="16" height="5" rx="2" stroke="var(--fg-muted)" strokeWidth="1.5" />
          <circle cx="34" cy="32.5" r="2.5" fill="var(--warn)" />
        </>
      )}

      {id === "graph" && (
        <>
          <path d="M 15 17 L 24 24 L 33 16 M 24 24 L 18 34 M 24 24 L 34 33" stroke="var(--fg-muted)" strokeWidth="1.5" />
          <circle cx="15" cy="17" r="2.5" fill="var(--fg)" />
          <circle cx="33" cy="16" r="2.5" fill="var(--fg)" />
          <circle cx="18" cy="34" r="2.5" fill="var(--fg-muted)" />
          <circle cx="34" cy="33" r="2.5" fill="var(--fg-muted)" />
          <circle cx="24" cy="24" r="3.6" fill="var(--bg)" stroke="var(--warn)" strokeWidth="1.7" />
        </>
      )}

      {id === "heuristics" && (
        <>
          <path d="M 12 24 H 21 L 31 15 M 21 24 L 34 24 M 21 24 L 31 33" stroke="var(--fg)" strokeWidth="1.7" strokeLinecap="round" />
          <circle cx="12" cy="24" r="2.4" fill="var(--fg)" />
          <circle cx="21" cy="24" r="3.1" fill="var(--warn)" />
          <circle cx="31" cy="15" r="2.2" fill="var(--fg-silver)" />
          <circle cx="34" cy="24" r="2.2" fill="var(--fg-silver)" />
          <circle cx="31" cy="33" r="2.2" fill="var(--fg-silver)" />
        </>
      )}

      {id === "live" && (
        <>
          <circle cx="24" cy="24" r="12" stroke="var(--fg-muted)" strokeWidth="1.4" strokeDasharray="3 2.5" />
          <circle cx="24" cy="24" r="7" stroke="var(--warn)" strokeWidth="1.6" />
          <circle cx="24" cy="24" r="2.8" fill="var(--fg)" />
          <path d="M 24 9 V 13 M 24 35 V 39 M 9 24 H 13 M 35 24 H 39" stroke="var(--fg)" strokeWidth="1.5" strokeLinecap="round" />
        </>
      )}

      {id === "api-sandbox" && (
        <>
          <path d="M 18 16 L 12 24 L 18 32 M 30 16 L 36 24 L 30 32" stroke="var(--fg)" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" />
          <circle cx="24" cy="24" r="3.2" fill="var(--warn)" />
          <path d="M 21 24 H 27" stroke="var(--bg)" strokeWidth="1.4" />
        </>
      )}

      {id === "methodology" && (
        <>
          <circle cx="24" cy="24" r="13" stroke="var(--fg)" strokeWidth="1.5" strokeDasharray="2.5 2" />
          <path d="M 18 24 L 22 28 L 31 19" stroke="var(--warn)" strokeWidth="2.1" strokeLinecap="round" strokeLinejoin="round" />
        </>
      )}

      {(id === "tour" || id === "home" || id === "account") && (
        <>
          <circle cx="24" cy="24" r="11" stroke="var(--fg)" strokeWidth="1.5" />
          <circle cx="24" cy="24" r="4" fill="var(--warn)" />
          <circle cx="33" cy="16" r="2.2" fill="var(--fg)" />
        </>
      )}
    </svg>
  );
}
