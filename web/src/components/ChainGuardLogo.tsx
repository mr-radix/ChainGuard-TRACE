interface Props {
  size?: number;
  showWordmark?: boolean;
  compact?: boolean;
  variant?: "badge" | "stamp";
}

export function ChainGuardLogo({
  size = 30,
  showWordmark = true,
  compact = false,
  variant = "badge",
}: Props) {
  const isStamp = variant === "stamp";

  return (
    <span
      style={{
        display: "inline-flex",
        alignItems: "center",
        gap: compact ? 8 : 10,
      }}
    >
      <svg
        width={size}
        height={size}
        viewBox="0 0 64 64"
        fill="none"
        aria-hidden="true"
        style={{
          flexShrink: 0,
          borderRadius: isStamp ? "50%" : Math.round(size * 0.22),
        }}
      >
        {isStamp ? (
          <>
            <circle
              cx="32"
              cy="32"
              r="30"
              fill="var(--surface)"
              stroke="var(--fg)"
              strokeWidth="1.6"
              strokeDasharray="3 2"
            />
            <circle
              cx="32"
              cy="32"
              r="26"
              fill="none"
              stroke="var(--glass-border-hover)"
              strokeWidth="1"
            />
          </>
        ) : (
          <rect
            width="64"
            height="64"
            rx="14"
            fill="var(--surface)"
            stroke="var(--glass-border)"
            strokeWidth="1.5"
          />
        )}

        {/* Galaxy spiral arms */}
        <path
          d="M 16 42 C 12 26, 24 12, 42 14 C 50 15, 54 22, 50 30"
          stroke="var(--fg-silver)"
          strokeWidth="2.1"
          strokeLinecap="round"
        />
        <path
          d="M 48 22 C 52 38, 40 52, 22 50 C 14 49, 10 42, 14 34"
          stroke="var(--fg-muted)"
          strokeWidth="2.1"
          strokeLinecap="round"
        />
        {/* Tilted Black Hole accretion ring */}
        <ellipse
          cx="32"
          cy="32"
          rx="22"
          ry="8"
          transform="rotate(-22 32 32)"
          stroke="var(--warn)"
          strokeWidth="2.1"
        />
        {/* Network graph links */}
        <path
          d="M 16 42 L 22 18 L 42 14 M 48 22 L 42 46 L 22 50"
          stroke="var(--fg)"
          strokeWidth="1.5"
          strokeDasharray="2 2.5"
          opacity="0.72"
        />
        {/* Network nodes */}
        <circle cx="16" cy="42" r="2.8" fill="var(--fg)" />
        <circle cx="22" cy="18" r="2.4" fill="var(--warn)" />
        <circle cx="42" cy="14" r="2.8" fill="var(--fg)" />
        <circle cx="48" cy="22" r="2.6" fill="var(--fg)" />
        <circle cx="42" cy="46" r="2.4" fill="var(--warn)" />
        <circle cx="22" cy="50" r="2.6" fill="var(--fg)" />
        {/* Black Hole core & photon ring */}
        <circle cx="32" cy="32" r="8.2" fill="var(--bg)" stroke="var(--fg)" strokeWidth="1.8" />
      </svg>

      {showWordmark && (
        <span
          style={{
            display: "inline-flex",
            alignItems: "center",
            gap: 6,
            letterSpacing: "0.10em",
            textTransform: "uppercase",
            fontWeight: 500,
            fontSize: compact ? "0.84rem" : "0.94rem",
            lineHeight: 1,
            color: "var(--fg)",
          }}
        >
          <span>CHAINGUARD</span>
          <span
            style={{
              fontSize: "0.68rem",
              letterSpacing: "0.14em",
              padding: "3px 7px",
              borderRadius: 999,
              border: "1px solid rgba(212, 180, 131, 0.5)",
              color: "var(--warn)",
              background: "var(--warn-bg)",
              fontWeight: 600,
            }}
          >
            TRACE
          </span>
        </span>
      )}
    </span>
  );
}
