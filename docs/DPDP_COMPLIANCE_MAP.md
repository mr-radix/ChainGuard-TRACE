# DPDP Act 2023 / DPDP Rules 2025 Compliance Map (DRAFT)

> **Status:** **DRAFT** (`Decision D-30`). Built to full standard now; core obligations apply from **13 May 2027** (verify exact commencement dates in the official Gazette before public launch). Legal sufficiency requires formal legal counsel sign-off.

| Obligation / Principle | Implementation in Code & Schema | Verification Evidence | Open Human Item |
|---|---|---|---|
| **Age Restriction (18+)** | `TraceStore.create_user(..., age_18_confirmed=True)` rejects under-18 registration (`src/chainguard_trace/storage/db.py`); UI enforces checkbox (`AccountTab.tsx`) | `tests/integration/test_accounts_and_public_routes.py` | Legal review of age-gating sufficiency |
| **Itemized Consent Notice** | `consent_accepted=True` + `consent_at` timestamp stored in `users` table; `"do not store my queries"` default (`store_history_opt_in=0`) | `src/chainguard_trace/storage/db.py` | Counsel sign-off on `docs/PRIVACY_DRAFT.md` |
| **Data Minimization & Zero Query Logging** | Anonymous `/v1/public/*` endpoints process ephemerally in memory; `audit_log` records `(actor, action, status, created_at)` only (zero addresses, uploads, or feature values) | `api/routes_public.py`, `src/chainguard_trace/storage/db.py` | Runtime log review on target host |
| **Retention Schedule** | Ephemeral queries: `0s`; Session tokens: `24h` TTL; Opt-in saved sessions: until user deletes or deletes account | `src/chainguard_trace/storage/db.py` | Automated expired-session cleanup cron in prod |
| **Data Principal Rights (Access, Export, Erasure)** | `GET /v1/account/export`, `POST /v1/account/sessions/delete` (single & bulk), `POST /v1/account/api-keys/revoke`, `POST /v1/account/delete` (cascade delete) | `tests/integration/test_accounts_and_public_routes.py` | None |
| **Public Source Lists (Address-Only)** | `PublicSourceRegistry.import_list` accepts plain BTC address strings only; rejects entity/person names | `src/chainguard_trace/live/public_lists.py` | Counsel review of imported list terms |
| **Security & Breach Runbook** | PBKDF2-HMAC-SHA256 (`200k` iters), SHA-256 allowlisted artifacts, SSRF guard, CSP/HSTS; breach runbook in `docs/SECURITY.md` | `docs/SECURITY.md` Section 2 | CERT-In / DPB notification workflow review |
| **Vendor & Provider Disclosure** | Configured Esplora provider (`CHAINGUARD_ESPLORA_URL`), local SQLite / VPS host | `docs/PRIVACY_DRAFT.md` Section 5 | Finalize provider country & hosting vendor |
| **Grievance / Takedown Contact** | Dedicated Takedown & Misuse view in `LegalAndPrivacyPage.tsx` | `web/src/pages/LegalAndPrivacyPage.tsx` | Replace placeholder email in `LAUNCH_CHECKLIST.md` |
