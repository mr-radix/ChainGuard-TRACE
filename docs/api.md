# REST API Reference

All API endpoints are served by `api/server.py` and `api/routes_public.py`. Input schemas are strictly allowlisted in `api/validation.py`; unknown keys, score-like keys (`score`, `risk_score`, `probability`, etc.), and non-Bitcoin chains are rejected with HTTP `422`.

## Public Anonymous Endpoints (`/v1/public/*`, Rate-Limited)

| Method | Route | Purpose |
|---|---|---|
| `GET` | `/health` | Service health, loaded artifact hashes, and standing non-claims |
| `GET` | `/v1/public/claims` | Manifest-backed claims and model summary |
| `GET` | `/v1/public/lab/comparison` | Audited model comparison, step-43 shift, and negative results |
| `GET` | `/v1/public/benchmark/browse` | Capped Elliptic `txId` list (no raw feature vectors) |
| `GET` | `/v1/public/benchmark/subgraph/<tx_id>` | 1-hop neighborhood for an Elliptic `txId` |
| `POST` | `/v1/public/score` | Ephemeral `EvidenceObject` v1.1 for an Elliptic `txId` |
| `GET` | `/v1/public/score/rows/template` | 165-feature CSV template |
| `POST` | `/v1/public/score/rows` | Ephemeral scoring of uploaded/pasted rows with OOD abstention |
| `GET` | `/v1/public/heuristics` | Structural detector descriptions and Evaluation Cards |
| `POST` | `/v1/public/heuristics` | Run peel-chain, fan-in/out, and taint policies on synthetic/small graphs (pattern status only) |
| `GET` | `/v1/public/live/status` | Live check configuration state (Live Model disabled) |
| `POST` | `/v1/public/live/check` | Esplora facts, pattern status, and exact-match public-list check |

## Authenticated & Account Endpoints

- `POST /v1/auth/register`, `POST /v1/auth/login`
- `GET/POST /v1/account/sessions`, `POST /v1/account/sessions/delete`
- `GET/POST /v1/account/api-keys`, `POST /v1/account/api-keys/revoke`
- `GET /v1/account/export`, `POST /v1/account/delete`
- `GET /v1/models`, `POST /v1/score`, `GET /v1/evidence/<case_id>`
- `POST /v1/admin/public-lists` (admin Bearer token)

## `EvidenceObject` v1.1 Fields

Every scored response includes `case_id`, `asset` (`BTC`), `decision_status` (`flag_for_review`, `low_risk_no_flag`, `insufficient_evidence`, `unreliable_period`, `ood_abstain`), `calibrated_risk`, `model_version`, `data_source`, `provenance`, `limitations`, and `standing_non_claims`.

## Error Codes

- `400`: Malformed JSON or invalid payload structure
- `401` / `403`: Missing/invalid credentials or insufficient role
- `404`: Unknown route, missing case, or disabled feature
- `413`: Request body exceeds size limit
- `422`: Validation failure (unknown keys, score-like keys, non-BTC chain, invalid checksum)
- `429`: Per-IP or per-key rate limit exceeded
