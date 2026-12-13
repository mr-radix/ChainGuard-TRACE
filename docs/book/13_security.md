# Chapter 13: Security Architecture & Controls

## 13.1 Threat Model & OWASP ASVS-Aligned Controls

| Threat Vector | Implemented Control | Verification Evidence |
|---|---|---|
| **Tampered / Malicious Model Artifacts** | SHA-256 allowlist verification on startup; zero `pickle`/`joblib` in web tier; `weights_only=True` | `tests/contract/test_api_security.py` |
| **Score-Key Injection** | Strict schema rejects `score`, `gnn_score`, `tabular_score`, `risk_score`, `probability`, unknown extras (`422`) | `B7` API security probes |
| **SSRF via Live Provider** | Host-locked to `CHAINGUARD_ESPLORA_URL`; rejects user-supplied URLs; timeouts & size caps | `src/chainguard_trace/live/provider.py` |
| **XSS & Markdown Injection** | Pure-React `SafeMarkdown` (zero `dangerouslySetInnerHTML`); URLs restricted to `https?://`, `/`, `#`; CSP without inline scripts | `test_safe_markdown_no_dangerous_html` |
| **CSV Injection & Upload Abuse** | Formula-prefix escaping on CSV exports; row/byte/node/edge caps; isolated parsing | `docs/SECURITY.md` |
| **Auth / IDOR / Rate-Limit Abuse** | PBKDF2-HMAC-SHA256 (`200k` iters), scoped/hashed API keys, role checks, per-IP/token throttling | `tests/integration/test_accounts_and_public_routes.py` |

## 13.2 Residual Risks & Open Security Gates
- Staging `pip-audit` / `npm audit` online scans, production TLS termination (Caddy), and live-host penetration checklist remain in `docs/readiness/RELEASE_CHECKLIST.md`.

*Evidence: `docs/SECURITY.md`, `B9_B11_history_scan.txt`, commit `c0c80de`*
