# Chapter 11: System Architecture

## 11.1 Component & Data-Flow Overview

| Layer | Implementation | Key Security & Integrity Guarantees |
|---|---|---|
| **Web Frontend** | `web/` (React + TypeScript + Vite) | Local-bundled assets only (zero runtime CDN), pure-React `SafeMarkdown` (no `dangerouslySetInnerHTML`), SPA routes (`/`, `/docs`, `/playground`, `/paper`, `/evidence`, `/legal`) |
| **Typed API Server** | `api/server.py`, `api/routes_public.py` | Rejects caller-supplied score-like keys (`score`, `risk_score`, `probability`), rate-limiting, request-size caps, zero query logging |
| **Verified Artifact Runtime** | `ArtifactRuntime` + `configs/serving/` | Loads models only via SHA-256 allowlist; refuses startup on tampered artifact; zero `pickle`/`joblib` in web tier |
| **Live Provider Adapter** | `src/chainguard_trace/live/provider.py` | Single configured `CHAINGUARD_ESPLORA_URL`, SSRF host lock, timeouts, response-size caps, circuit breaker, TTL cache |
| **Storage** | SQLite (local) / PostgreSQL (prod) | Ephemeral by default (`store_history_opt_in=0`); PBKDF2-HMAC-SHA256 (`200k` iters); hashed/scoped API keys |

*Evidence: `docs/WEBSITE_ARCHITECTURE.md`, `B7_B8_api_web_integration.txt`, commit `b77c4e2`*
