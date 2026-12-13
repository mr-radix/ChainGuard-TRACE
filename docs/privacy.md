# Privacy Notice (DRAFT — Pending Legal Review)

> **Status:** **DRAFT.** This document has not yet been reviewed by qualified legal counsel. It is aligned as an engineering baseline with the Digital Personal Data Protection Act, 2023 (DPDP Act) and DPDP Rules, 2025.

## 1. Age Restriction (18+)

This research demo is restricted to individuals aged **18 years or older**. Optional account creation requires explicit 18+ confirmation (`age_18_confirmed=True`). No features are directed at minors.

## 2. Data Map

| Data Category | Purpose | Storage / Location | Retention | Access |
|---|---|---|---|---|
| **Anonymous queries & uploads** (txids, CSV rows, graphs) | Compute ephemeral response | In-memory only; never written to DB or logs | `0` seconds post-response | Request handler only |
| **Live On-Chain Check queries** | Fetch public Bitcoin chain facts | Sent to configured `CHAINGUARD_ESPLORA_URL` | Determined by provider | Operator-configured provider |
| **Optional accounts** | Authentication & opt-in sessions | SQLite (`CHAINGUARD_DB_PATH`) | Until account deletion | Account holder & admin |
| **Session tokens** | Maintain signed-in state | Essential cookie / bearer token | `24` hours TTL | Account holder |
| **Non-PII audit logs** | Security & rate-limit auditing | SQLite / stderr (no query payloads) | `30` days (rotating) | Operator |

## 3. Consent, Withdrawal, and Rights Tooling

- Optional features (saved sessions) are off by default (`store_history_opt_in=0`) until explicit consent with version and timestamp is recorded.
- Signed-in users can export account data (`GET /v1/account/export`), delete individual or all saved sessions (`POST /v1/account/sessions/delete`), revoke API keys (`POST /v1/account/api-keys/revoke`), or delete their account (`POST /v1/account/delete`).
- No third-party analytics, advertising trackers, or runtime CDNs are used.

## 4. Vendors and External Providers

- **Hosting / VPS Provider:** Configured by operator at deployment (single-VPS Docker Compose + Caddy; region/provider filled per deployment)
- **Esplora Provider (`CHAINGUARD_ESPLORA_URL`):** Optional; when configured, queried Bitcoin txids/addresses are disclosed to that endpoint.

## 5. Breach Process and Grievance Contact

- **Incident / Breach Response:** Rotate tokens, disable affected endpoints via kill switches, inspect non-PII audit logs, and notify affected account holders per applicable law.
- **Grievance / Takedown Contact:** Configured via `CHAINGUARD_TAKEDOWN_CONTACT` (`[AUTHOR TO FILL — real email required before public launch]`).

## 6. Open Legal Questions (Requires Counsel Sign-Off)

- Applicability of DPDP research exemptions and exact Gazette commencement dates.
- Jurisdictional requirements for CERT-In / breach notification timelines.
- Upstream Elliptic terms for benchmark explorer display.
