import { useCallback, useEffect, useState } from "react";
import { apiUrl } from "../lib/api";

type ApiStatus = "checking" | "waking" | "ready" | "offline";

const RETRY_DELAYS_MS = [3000, 6000, 10000];

export function BackendStatusBadge() {
  const [status, setStatus] = useState<ApiStatus>("checking");

  const checkHealth = useCallback(async (signal?: AbortSignal) => {
    setStatus("checking");
    for (let attempt = 0; attempt <= RETRY_DELAYS_MS.length; attempt += 1) {
      if (signal?.aborted) return;
      try {
        const res = await fetch(apiUrl("/health"), { signal });
        if (res.ok) {
          setStatus("ready");
          return;
        }
        if (res.status >= 502 && res.status <= 504 && attempt < RETRY_DELAYS_MS.length) {
          setStatus("waking");
          await new Promise((r) => setTimeout(r, RETRY_DELAYS_MS[attempt]));
          continue;
        }
        setStatus("offline");
        return;
      } catch {
        if (signal?.aborted) return;
        if (attempt < RETRY_DELAYS_MS.length) {
          setStatus("waking");
          await new Promise((r) => setTimeout(r, RETRY_DELAYS_MS[attempt]));
        }
      }
    }
    if (!signal?.aborted) {
      setStatus("offline");
    }
  }, []);

  useEffect(() => {
    const controller = new AbortController();
    void checkHealth(controller.signal);
    return () => controller.abort();
  }, [checkHealth]);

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
        onClick={() => void checkHealth()}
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
