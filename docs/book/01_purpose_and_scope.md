# Chapter 1: Purpose and Scope

## 1.1 Research & Engineering Mission
ChainGuard-TRACE is a **free, non-commercial, research-only** Bitcoin transaction-graph risk-lead workbench. It demonstrates how calibrated tabular models, abstention policies, structural heuristics, and evidence-linked reporting behave under temporal evaluation—and documents honestly where they fail.

## 1.2 Explicit Scope vs. Non-Goals

| Dimension | In Scope (ChainGuard-TRACE) | Explicitly Out of Scope (Non-Goals) |
|---|---|---|
| **Output Semantics** | Calibrated risk scores, abstention (`insufficient_evidence`), pattern statuses | Identity attribution, ownership/control claims, guilt determination |
| **Blockchain Coverage** | **Bitcoin only** (mainnet P2PKH/P2SH/Bech32 validation) | Ethereum, Tron, Solana, cross-chain bridges (`422 not supported`) |
| **Live Chain Data** | On-chain facts (Esplora), pattern heuristics, exact-match public lists | Live ML risk scoring (`Decision D-25`: disabled until gates pass) |
| **Commercialization** | Free educational/research testing (`LICENSE`) | Commercial SaaS, compliance enforcement, automated asset freezes |

## 1.3 Target Personas & Guardrails
Every output in the API and UI is wrapped in an `EvidenceObject` containing provenance, limitations, and standing non-claims so neither researchers nor analysts can confuse a statistical anomaly with legal proof.

*Evidence: `PROTOCOL.md`, `LICENSE`, `B3_claims_banned.txt`, commit `b77c4e2`*
