import { createContext, useCallback, useContext, useEffect, useState, type ReactNode } from "react";
import { fetchWithRetry } from "./api";

export type ApiStatus = "checking" | "waking" | "ready" | "offline";

interface BackendStatusContextValue {
  status: ApiStatus;
  retry: () => void;
}

const BackendStatusContext = createContext<BackendStatusContextValue>({
  status: "checking",
  retry: () => {},
});

export function BackendStatusProvider({ children }: { children: ReactNode }) {
  const [status, setStatus] = useState<ApiStatus>("checking");

  const checkHealth = useCallback(async (signal?: AbortSignal) => {
    setStatus("checking");
    try {
      const res = await fetchWithRetry(
        "/health",
        { signal },
        {
          retryDelaysMs: [3000, 6000, 10000],
          onRetry: () => setStatus("waking"),
        },
      );
      if (!signal?.aborted) {
        setStatus(res.ok ? "ready" : "offline");
      }
    } catch (err) {
      if (err instanceof DOMException && err.name === "AbortError") return;
      if (!signal?.aborted) setStatus("offline");
    }
  }, []);

  useEffect(() => {
    const controller = new AbortController();
    void checkHealth(controller.signal);
    return () => controller.abort();
  }, [checkHealth]);

  useEffect(() => {
    if (status !== "offline") return;
    const id = window.setInterval(() => {
      if (document.visibilityState === "visible") {
        void checkHealth();
      }
    }, 15000);
    return () => window.clearInterval(id);
  }, [status, checkHealth]);

  const retry = useCallback(() => {
    void checkHealth();
  }, [checkHealth]);

  return (
    <BackendStatusContext.Provider value={{ status, retry }}>
      {children}
    </BackendStatusContext.Provider>
  );
}

export function useBackendStatus(): BackendStatusContextValue {
  return useContext(BackendStatusContext);
}
