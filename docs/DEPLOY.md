# ChainGuard-TRACE Deployment Guide

> **Status:** Research demo only. Do **not** deploy publicly until every item in `docs/LAUNCH_CHECKLIST.md` is cleared.

## 1. Environment Variables

| Variable | Required | Default | Description |
|---|---|---|---|
| `CHAINGUARD_TRACE_API_TOKEN` | Recommended | `""` | Admin Bearer token for `/v1/admin/*` and `/v1/score` |
| `CHAINGUARD_DB_PATH` | No | `:memory:` (`artifacts/chainguard_local.db` in Compose) | SQLite database path |
| `CHAINGUARD_ESPLORA_URL` | No | `""` | Configured Esplora-compatible provider URL (Live Check disabled if unset) |
| `DOMAIN` | For TLS | `localhost` | Public hostname for Caddy automatic TLS |

## 2. Local Development
```bash
# Terminal 1: API
.venv/bin/python -m api.server

# Terminal 2: Web (Vite dev proxy to :8090)
cd web && npm run dev
```

## 3. Single-VPS Deployment (Docker Compose + Caddy TLS)
```bash
docker compose build
docker compose up -d
```
- Health check: `GET /health` returns HTTP 200 with `scoring_status` and `STANDING_NON_CLAIMS`.
- Multi-stage non-root image (`deployment/Dockerfile.web`) builds `web/dist` and runs `python -m api.server` as UID `10001`.

## 4. Backup, Restore & Rollback
- **Backup:** Copy `artifacts/chainguard_local.db` (using `sqlite3 ... ".backup ..."` while running) and `artifacts/release/`.
- **Restore:** Stop container (`docker compose stop web`), replace DB file, restart (`docker compose start web`).
- **Rollback:** Check out previous git tag/commit and run `docker compose up -d --build`.
