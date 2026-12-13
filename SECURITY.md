# Security Policy

> **Status:** ChainGuard-TRACE is a free, non-commercial research prototype. Do not use it for production compliance or automated enforcement.

## Reporting a Vulnerability

- **Private Contact:** `[AUTHOR TO FILL — private security email required before public launch]`
- **Expected Response Time:** Within 5 business days (best-effort, non-commercial research project)

Please do **not** open a public GitHub issue for security vulnerabilities. Include steps to reproduce and affected versions.

## Supported Versions & Scope

- **Supported:** Current `main` branch and latest `v0.1.x-trace` release tag.
- **In Scope:** HTTP API (`api/`), strict validation (`api/validation.py`), artifact loading (`api/artifact_loader.py`), file/row/graph uploads, and web frontend (`web/`).

## Implemented Controls

- **Artifact Integrity:** SHA-256 allowlist verification before loading `artifacts/release/` models (`api/artifact_loader.py`); no unverified `pickle`/`joblib` deserialization in the web tier.
- **Input & Schema Hardening:** Per-route allowlist schemas reject unknown keys, score-like keys (`score`, `risk_score`, `probability`), and non-BTC chains (`HTTP 422`); `64 KB` request size cap (`HTTP 413`); 50-row cap on `/v1/public/score/rows`; 200-node/500-edge cap on `/v1/public/heuristics`.
- **SSRF Guard:** `EsploraProvider` restricts requests to the configured `CHAINGUARD_ESPLORA_URL` host and blocks private/loopback addresses in production.
- **Security Headers & CSP:** Strict `Content-Security-Policy` (no inline scripts, no `eval`), `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: no-referrer`.
- **Auth & Zero Query Logging:** PBKDF2-HMAC-SHA256 (`200,000` iterations) password hashes, hashed revocable API keys, per-IP rate limiting (`HTTP 429`), and no logging of queried addresses or uploaded rows.

## Breach Response Process

1. **Contain:** Revoke compromised tokens/API keys, rotate `CHAINGUARD_TRACE_API_TOKEN`, and disable affected endpoints via kill switches.
2. **Assess:** Inspect non-PII audit logs to determine scope.
3. **Notify & Remediate:** Follow applicable statutory notification requirements, patch the root cause, and verify with `pytest`.
