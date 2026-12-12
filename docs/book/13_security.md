# Chapter 13: Security Controls and Residual Risks

Controls documented in `docs/SECURITY.md`: SHA-256 artifact allowlist (no `pickle`/`joblib` in web tier), `ALLOWED_SCORE_KEYS`, SSRF host allowlist + circuit breaker, path-traversal guard on static files, CSV-injection escaping, PBKDF2-HMAC-SHA256 (`200k` iters), CSP/HSTS headers, zero query logging, and `0` secrets found in git history (`B9_B11_history_scan.txt`).

*Evidence: `B9_B11_history_scan.txt`, `docs/SECURITY.md`, commit `fe53629`*
