# Privacy Notice (DRAFT — Requires Legal Review)

> **Status:** **DRAFT** (`Decision D-30`). Aligned with the **Digital Personal Data Protection Act, 2023 (DPDP Act)** and **DPDP Rules, 2025** (core obligations effective **13 May 2027** — verify exact commencement dates in the official Gazette before public launch).

## 1. Age Gate (18+ Only)
This research demo is restricted to individuals aged **18 years or older**. Account creation requires explicit 18+ confirmation.

## 2. Data Collected & Ephemeral Default
- **Anonymous Use:** Queried transaction IDs, uploaded CSV/JSON rows, and heuristic graphs are processed **ephemerally in memory** and are **never stored**, **never logged**, and **never used to train, tune, or calibrate any model**.
- **Live On-Chain Check:** When enabled, queried Bitcoin addresses/txids are transmitted to the configured Esplora-compatible provider (`CHAINGUARD_ESPLORA_URL`).
- **Optional Accounts:** Username, PBKDF2-HMAC-SHA256 password hash, consent timestamp, revocable API key hashes, and **opt-in** saved sessions only.
- **Public Source Matches:** Stores plain Bitcoin address strings only (no person or entity names).
- **Essential Storage Only:** Local theme preference (`localStorage`); no third-party analytics, ad trackers, or runtime CDNs.

## 3. Retention Schedule
- Ephemeral queries & uploads: `0` seconds post-response.
- Session tokens: `24` hours TTL.
- Opt-in saved sessions: retained until deleted by the user (single-item or bulk delete) or upon account deletion.
- Non-PII audit logs (`actor`, `action`, `status`, `timestamp`): retained for security/abuse auditing without query payloads.

## 4. Data Principal Rights Tooling
Signed-in users can export all account data (`GET /v1/account/export`), delete individual or all saved sessions (`POST /v1/account/sessions/delete`), revoke API keys (`POST /v1/account/api-keys/revoke`), or permanently delete their account (`POST /v1/account/delete`).

## 5. Vendor & Provider List (To Be Finalized Before Launch)
- Hosting / VPS Provider: `[PLACEHOLDER — fill in LAUNCH_CHECKLIST.md]`
- Configured Esplora Provider: `CHAINGUARD_ESPLORA_URL` (`[PLACEHOLDER — confirm terms]`)
- Grievance / Takedown Contact: `research-takedown@chainguard-trace.example` (`[PLACEHOLDER]`)
