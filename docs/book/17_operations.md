# Chapter 17: Operations and Deployment

## 17.1 Deployment Topologies & Configuration

| Variable | Default / Example | Purpose |
|---|---|---|
| `CHAINGUARD_ESPLORA_URL` | `https://blockstream.info/api` (optional) | Enables Live On-Chain Check (facts + heuristics) |
| `CHAINGUARD_TRACE_DB_PATH` | `data/chainguard.db` | SQLite path (or PostgreSQL DSN in prod) |
| `CHAINGUARD_TRACE_API_TOKEN` | *(rotate in prod)* | Operator/admin token for protected endpoints |
| `CHAINGUARD_RATE_LIMIT_PER_MIN` | `120` | Per-IP anonymous rate limit |

## 17.2 Health, Backup & Release Gates
- **Health & Readiness:** `GET /health` returns service status, loaded artifact hashes, and Esplora provider configuration state.
- **Containerization:** Multi-stage non-root Dockerfiles (`Dockerfile.api`, `Dockerfile.web`), `docker-compose.yml`, and Caddy reverse proxy with automatic TLS (`docs/DEPLOY.md`).
- **Demo Banner Gate:** The `"DEMO, NOT LAUNCHED"` banner remains active until all human sign-offs in `docs/readiness/RELEASE_CHECKLIST.md` are completed.

*Evidence: `docs/DEPLOY.md`, `B12`, commit `c0c80de`*
