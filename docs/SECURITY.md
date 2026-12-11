# ChainGuard-TRACE Security Controls (OWASP ASVS-Aligned)

## 1. Implemented Controls
- **Artifact Integrity (`api/artifact_loader.py`):** SHA-256 allowlist verification before loading `champion_metadata.json` or `champion_xgb.json`; zero `pickle`/`joblib` deserialization in the web tier. Service abstains if allowlist is missing/tampered.
- **Input & Schema Hardening (`api/server.py`):** `ALLOWED_SCORE_KEYS` rejects caller-supplied `score`/`risk`/`label` keys (`422`); BTC-only validation (`422` otherwise); `64 KB` request size cap (`413`); 50-row cap on `/v1/score/rows`; 200-node/500-edge cap on `/v1/heuristics`.
- **SSRF Guard (`src/chainguard_trace/live/provider.py`):** Only `CHAINGUARD_ESPLORA_URL` host is allowed; private/loopback hosts blocked unless `allow_private_hosts=True` in tests; 5s timeout, 512 KB response cap, TTL cache, and circuit breaker.
- **Path Traversal Guard:** Static file serving resolves paths under `web/dist/` and verifies `is_relative_to(dist_root)`.
- **CSV Injection Guard (`web/src/pages/tabs/RowUploadTab.tsx`):** Prefixes cells starting with `=`, `+`, `-`, `@`, `\t`, `\r` with `'`.
- **Security Headers:** `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: no-referrer`, `Content-Security-Policy` (no inline scripts), HSTS in Caddy.
- **Auth & RBAC:** PBKDF2-HMAC-SHA256 (`200,000` iterations + random 16-byte salt), SHA-256 hashed session tokens and revocable `cg_*` API keys, per-IP rate limiting (`429`).
- **Zero Query Logging:** Structured logs exclude queried addresses, uploaded rows, and feature values.

## 2. Breach Response Runbook (DPDP Act 2023 / Rules 2025)
1. **Contain:** Revoke compromised tokens/API keys, rotate `CHAINGUARD_TRACE_API_TOKEN`, isolate affected container.
2. **Assess:** Inspect `audit_log` and container logs; determine whether any user account credentials or opt-in saved sessions were exposed.
3. **Notify:** Follow applicable statutory notification timelines (Data Protection Board of India and affected Data Principals under DPDP Act 2023 / Rules 2025 once in force).
4. **Remediate & Document:** Patch root cause, re-verify `pytest` + security suite, record incident in post-mortem.
