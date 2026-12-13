# Chapter 20: Roadmap and Human Release Gates

## 20.1 Immediate Human-Only Release Gates (`RELEASE_CHECKLIST.md`)
1. **History Cleanup (`F-02`):** Run `docs/readiness/HISTORY_CLEANUP.md` on a fresh clone to strip historical `.joblib`/`.pt` blobs before public GitHub push.
2. **Legal & Dataset Permissions (`D-28`, `D-30`):** Counsel review of `PRIVACY_DRAFT.md`, `TERMS_DRAFT.md`, DPDP Gazette commencement dates, and written Elliptic permission for demo outputs/weights.
3. **Paper Finalization:** Complete author details, AI-assistance disclosure, `docs/paper/LITERATURE_TO_VERIFY.md`, and compile `paper/main.tex` with `pdflatex`.

## 20.2 Future Research Milestones (Gated)
- **Track L1/L2 (Live Model):** Only after a dated `PROTOCOL.md` amendment, point-in-time raw chain data access, and passing all pre-registered validation gates.
- **Inductive Graph Upload (`D-29`):** Remains deferred until an audited inductive GNN outperforms or matches the tuned tabular baseline without leakage.
- **Grounded Reporting (`H6`):** Enable only after `>=2` real LLM families pass on `>=30` archived cases and all adversarial verifier probes.

*Evidence: `docs/readiness/RELEASE_CHECKLIST.md`, `docs/DECISIONS.md`, commit `c0c80de`*
