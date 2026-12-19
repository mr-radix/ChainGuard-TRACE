import { useBackendStatus } from "../lib/backendStatus";

export function BackendStatusBadge() {
  const { status, retry } = useBackendStatus();

  if (status === "ready") {
    return (
      <span className="badge badge-ok" title="Backend API is online and ready">
        <span className="cg-dot" aria-hidden="true" />
        API Ready
      </span>
    );
  }

  if (status === "offline") {
    return (
      <button
        type="button"
        className="badge badge-danger"
        onClick={retry}
        title="Backend API did not respond — click to retry"
        style={{ cursor: "pointer" }}
      >
        API Offline · Retry
      </button>
    );
  }

  return (
    <span
      className="badge badge-warn"
      role="status"
      aria-live="polite"
      title="Checking backend API health (Render free tier may take ~20s to wake from idle)"
    >
      <span className="cg-spinner" aria-hidden="true" />
      {status === "waking" ? "Waking API…" : "Connecting API…"}
    </span>
  );
}
