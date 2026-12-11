# ChainGuard-TRACE Launch Checklist

> **Status:** **NOT LAUNCHED** — Until all items below are cleared and signed off by the repository owner, the web application must display the persistent `"demo, not launched"` banner (`Decision D-22`).

## 1. Licensing, Dataset Terms & Legal
- [ ] **Dataset terms:** Confirm Elliptic, Elliptic++, and BitcoinHeist terms permit a free public research demo of model outputs and uploaded-schema scoring.
- [ ] **Repository licence:** Confirm `LICENSE` (Non-Commercial Personal & Educational Use) permits public hosting of this free, non-commercial research demo.
- [ ] **Public source lists:** Confirm licences, redistribution/display terms, and attribution requirements for any admin-imported public lists (e.g. US Treasury OFAC SDN digital currency entries).
- [ ] **Privacy & Terms legal review:** Legal review of `docs/PRIVACY_DRAFT.md` and `docs/TERMS_DRAFT.md` under applicable data-protection law (including disclosure that Live On-Chain Check queries are sent to the configured Esplora-compatible provider).
- [ ] **Takedown & misuse contact:** Confirm monitored contact address/process for identifier takedown requests and misuse reports (replace placeholder contact in config/copy).
- [ ] **Research feedback ethics note** *(only if `FEATURE_RESEARCH_FEEDBACK` is enabled)*: Complete ethics review confirming opt-in consent screen, zero personal data collection, and withdrawal mechanism.

## 2. Provider & Operational Readiness
- [ ] **Provider terms & rate limits:** Confirm configured Esplora-compatible provider (`CHAINGUARD_ESPLORA_URL`) terms of service, acceptable use, and rate limits match application caps and circuit-breaker thresholds.
- [ ] **Backup & restore test:** Verify PostgreSQL backup and restore procedure documented in `DEPLOY.md` on a staging instance.
- [ ] **TLS & reverse proxy:** Verify automatic TLS, HSTS, and CSP headers on the target host.

## 3. Security & Verification Gates
- [ ] **Secret scan:** Confirm zero secrets, tokens, or credentials in git history or container images.
- [ ] **Dependency scan:** Run Python (`pip-audit` / `safety`) and Node (`npm audit`) vulnerability scans and resolve high/critical findings.
- [ ] **Penetration checklist:** Complete `docs/SECURITY.md` OWASP ASVS checklist (CSRF, auth bypass, IDOR, rate limiting, score-key injection, CSV injection, XSS, SSRF, decompression bombs, path traversal).
- [ ] **CI green on clean HEAD:** All lint, type, unit, contract, e2e, copy-lint (banned terms), claims-sync, parity, and Lighthouse (`mobile performance >= 90`, `accessibility >= 95`) gates passing.

## 4. Track L (Experimental Live Model) Gate
- [ ] **L0 decision recorded:** Owner review of `docs/LIVE_MODEL_FEASIBILITY.md` and go/no-go decision recorded in `PROTOCOL.md` and `docs/DECISIONS.md`.
- [ ] **Pre-registered gates evaluated:** If Track L is approved, all pre-registered gates (chronological split, time-block bootstrap AP CI, ECE, precision@recall, rolling-window stability, >=5 seeds, validated-horizon rule) evaluated on clean `HEAD` and published (pass or fail) in Model Lab and Landing Page.
