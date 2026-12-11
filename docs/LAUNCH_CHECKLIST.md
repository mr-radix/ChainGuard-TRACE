# ChainGuard-TRACE Launch Checklist

> **Status:** **NOT LAUNCHED** — Until all items below are cleared and signed off by the repository owner, the web application must display the persistent `"demo, not launched"` banner (`Decision D-22`).

## 1. Licensing, Dataset Terms & Legal
- [ ] **Dataset terms:** Confirm Elliptic (`CC BY-NC-ND 4.0`) terms permit a free public research demo of model outputs and uploaded-schema scoring. (`Elliptic++` is excluded per `Decision D-27`.)
- [ ] **Dataset annotation display (`Decision D-28`):** Confirm counsel/written permission before displaying Elliptic dataset annotations in Benchmark Explorer (default **hidden**).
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
- [ ] **Track L gate decision:** Deferred (`Path B`, `Decision D-25`). Live Model remains disabled (`"Experimental live model: not enabled: no validated model for current chain data"`).

## 5. Legal & Privacy by Design (DPDP Act 2023 / Rules 2025, Decision D-30)
> Build to full standard now; core obligations apply from 13 May 2027 (verify exact effective dates in the Gazette). All legal documents remain `DRAFT`.

- [ ] **DPDP compliance map:** Maintain mapping of data flows, lawful/consent bases, and Data Principal rights.
- [ ] **Consent notices:** Explicit, itemized, plain-language consent notices for optional account creation and opt-in history/feedback.
- [ ] **Retention schedule:** Enforce `"do not store my queries"` default; defined TTLs for saved sessions, audit logs, and API keys.
- [ ] **Rights tooling:** Self-service data export, per-item/bulk history deletion, and full account deletion.
- [ ] **Breach runbook:** Documented incident response & notification runbook in `docs/SECURITY.md`.
- [ ] **Age gate:** 18+ only attestation on account registration / optional feedback.
- [ ] **No query logging by default:** Verified in structured logging middleware (no addresses, uploads, or feature values in logs).
- [ ] **Public Source Matches:** Store address strings only (no entity/person names).
- [ ] **Vendor & provider list:** Document configured Esplora provider, hosting VPS/container provider, and DB/TLS stack in `docs/PRIVACY_DRAFT.md`.
- [ ] **Gazette verification:** Verify DPDP Rules 2025 commencement dates in the official Gazette before public launch.
