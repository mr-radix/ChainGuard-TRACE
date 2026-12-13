# Deployment and Operations Guide

> **Status:** Research demo only. Production mode is guarded by `scripts/launch_preflight.py`, which blocks startup if placeholder contacts or missing security headers are detected.

## 1. Environment Variables

| Variable | Required | Default | Purpose |
|---|---|---|---|
| `CHAINGUARD_TRACE_API_TOKEN` | Recommended | `""` | Admin Bearer token for `/v1/admin/*` and `/v1/score` |
| `CHAINGUARD_DB_PATH` | No | `:memory:` (`artifacts/chainguard_local.db` in Compose) | SQLite database path |
| `CHAINGUARD_ESPLORA_URL` | No | `""` | Optional Esplora-compatible endpoint for Live On-Chain Check |
| `CHAINGUARD_TAKEDOWN_CONTACT` | Prod | `""` | Public takedown and grievance contact address |
| `CHAINGUARD_OPERATOR_NAME` | Prod | `""` | Operator name shown in legal/privacy pages |
| `DOMAIN` | For TLS | `localhost` | Public hostname for Caddy automatic TLS |

## 2. Build and Run

### Local Development
```bash
.venv/bin/python -m api.server
cd web && npm run dev
```

### Production Preflight and Container Deployment
```bash
.venv/bin/python scripts/launch_preflight.py
docker compose build
docker compose up -d
```

- Multi-stage non-root image (`deployment/Dockerfile.web`) builds `web/dist` and runs `python -m api.server` as UID `10001`.
- Caddy (`deployment/Caddyfile`) handles reverse proxy and TLS termination.
- Health check: `GET /health` returns HTTP 200 with loaded artifact hashes and `STANDING_NON_CLAIMS`.

## 3. Feature Flags and Kill Switches

- **Live Model:** Disabled by default (`D-25`); guarded by `launch_guards.py` unless gate-pass artifacts exist.
- **Graph Upload & Reports:** Hidden unless audited inductive GNN / real-LLM verifier artifacts are present.
- **Live On-Chain Check:** Disabled automatically when `CHAINGUARD_ESPLORA_URL` is unset.

## 4. Backup, Restore, and Rollback

- **Backup:** Use `sqlite3 artifacts/chainguard_local.db ".backup backup.db"` and archive `artifacts/release/`.
- **Restore:** Stop the service (`docker compose stop web`), replace the DB file, and start (`docker compose start web`).
- **Rollback:** Check out the previous verified release tag and run `docker compose up -d --build`.

## 5. Secrets Handling

Never commit tokens, `.env` files, or private keys. Rotate `CHAINGUARD_TRACE_API_TOKEN` out-of-band before enabling public access.
