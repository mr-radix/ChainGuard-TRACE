const rawBase = (import.meta.env.VITE_API_BASE_URL as string | undefined) ?? "";

export const API_BASE_URL = rawBase.replace(/\/+$/, "");

export function apiUrl(path: string): string {
  if (/^https?:\/\//i.test(path)) return path;
  const normalized = path.startsWith("/") ? path : `/${path}`;
  return `${API_BASE_URL}${normalized}`;
}

export function isNetworkError(err: unknown): boolean {
  if (err instanceof TypeError) return true;
  const msg = String(err).toLowerCase();
  return msg.includes("failed to fetch") || msg.includes("networkerror") || msg.includes("load failed");
}

export function formatApiError(err: unknown, actionLabel = "API request"): string {
  if (isNetworkError(err)) {
    const target = API_BASE_URL || (typeof window !== "undefined" ? window.location.origin : "the backend API");
    return `${actionLabel} failed: cannot reach backend (${target}). The server may be offline or waking from idle — wait ~20 seconds and retry.`;
  }
  return `${actionLabel} failed: ${err instanceof Error ? err.message : String(err)}`;
}

export interface FetchRetryOptions {
  retryDelaysMs?: number[];
  onRetry?: (attempt: number, total: number, status?: number) => void;
}

export async function fetchWithRetry(
  path: string,
  init?: RequestInit,
  options: FetchRetryOptions = {},
): Promise<Response> {
  const retryDelaysMs = options.retryDelaysMs ?? [3000, 6000, 10000];
  const targetUrl = apiUrl(path);
  let lastErr: unknown = null;

  for (let attempt = 0; attempt <= retryDelaysMs.length; attempt += 1) {
    if (init?.signal?.aborted) {
      throw new DOMException("Aborted", "AbortError");
    }
    try {
      const res = await fetch(targetUrl, init);
      if (res.status >= 502 && res.status <= 504 && attempt < retryDelaysMs.length) {
        options.onRetry?.(attempt + 1, retryDelaysMs.length, res.status);
        await new Promise((r) => setTimeout(r, retryDelaysMs[attempt]));
        continue;
      }
      return res;
    } catch (err) {
      if (err instanceof DOMException && err.name === "AbortError") throw err;
      lastErr = err;
      if (attempt < retryDelaysMs.length) {
        options.onRetry?.(attempt + 1, retryDelaysMs.length);
        await new Promise((r) => setTimeout(r, retryDelaysMs[attempt]));
      }
    }
  }

  throw lastErr ?? new Error("Failed to fetch");
}
