# Chapter 11: System Architecture

See `docs/WEBSITE_ARCHITECTURE.md` for full route details. The web tier (`api/server.py`, `api/routes_public.py`) serves the local-bundled React 19 + TypeScript SPA (`web/dist/`) and versioned `/v1/*` JSON endpoints, loading models strictly via SHA-256 allowlist (`api/artifact_loader.py`).

*Evidence: `B7_B8_api_web_integration.txt`, `docs/WEBSITE_ARCHITECTURE.md`, commit `7bcb945`*
