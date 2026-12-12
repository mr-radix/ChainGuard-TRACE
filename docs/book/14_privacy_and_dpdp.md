# Chapter 14: Privacy and DPDP-by-Design (DRAFT)

> **Status:** **DRAFT** (`Decision D-30`). Built to full DPDP Act 2023 / Rules 2025 standards now; core obligations apply from **13 May 2027** (verify exact commencement dates in the official Gazette). Legal sufficiency requires counsel sign-off.

## 14.1 DPDP Compliance Map

| Obligation / Principle | Implementation in Code & Schema | Retention / Policy |
|---|---|---|
| **Age Restriction (18+)** | `TraceStore.create_user(..., age_18_confirmed=True)` rejects under-18 registration | Enforced in DB & `AccountTab.tsx` |
| **Ephemeral Processing Default** | Anonymous `/v1/public/*` queries processed in memory; `store_history_opt_in=0` default | `0s` retention; zero query logging |
| **Data Principal Rights** | `GET /v1/account/export`, `POST /v1/account/sessions/delete` (single/bulk), `POST /v1/account/delete` | Immediate cascade erasure |
| **Public Source Lists** | Exact-match **address strings only** (`PublicSourceRegistry`); entity/person names rejected | Provenance metadata only |
| **Third-Party Provider Disclosure** | Queried live BTC address/txid sent to configured `CHAINGUARD_ESPLORA_URL` | Disclosed in `PRIVACY_DRAFT.md` |
| **Cookies & Trackers** | Essential auth/session cookies only; **zero** third-party analytics or trackers | Session TTL `24h` |

*Evidence: `docs/DPDP_COMPLIANCE_MAP.md`, `docs/PRIVACY_DRAFT.md`, `B10_B11_B12_docs_check.txt`, commit `c0c80de`*
