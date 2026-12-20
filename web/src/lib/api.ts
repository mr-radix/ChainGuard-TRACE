const rawBase = (import.meta.env.VITE_API_BASE_URL as string | undefined) ?? "";

export const API_BASE_URL = rawBase.replace(/\/+$/, "");

let preferSameOrigin = false;

export function apiUrl(path: string): string {
  if (/^https?:\/\//i.test(path)) return path;
  const normalized = path.startsWith("/") ? path : `/${path}`;
  if (preferSameOrigin) return normalized;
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

  if (
    lastErr &&
    API_BASE_URL &&
    typeof window !== "undefined" &&
    window.location.origin !== API_BASE_URL &&
    !/^https?:\/\//i.test(path)
  ) {
    const normalized = path.startsWith("/") ? path : `/${path}`;
    try {
      const sameOriginRes = await fetch(normalized, init);
      const ctype = sameOriginRes.headers.get("content-type") ?? "";
      if (ctype.includes("application/json")) {
        preferSameOrigin = true;
        return sameOriginRes;
      }
    } catch {
      // Ignore same-origin fallback failure and throw original error
    }
  }

  throw lastErr ?? new Error("Failed to fetch");
}
