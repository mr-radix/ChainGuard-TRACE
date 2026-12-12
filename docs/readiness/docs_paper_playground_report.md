# ChainGuard-TRACE: Docs Portal, Public Playground & Research Paper Report

**Branch:** `feature/docs-paper-playground` (branched from `release/readiness`)  
**Date:** 2026-12-12  
**Status:** Engineering & verification complete; human-only actions remain in `docs/readiness/RELEASE_CHECKLIST.md`.

## 1. What Was Built

### Documentation Portal (`/docs`)
- **Build-time generator:** `scripts/generate_docs_portal.py` compiles `docs/book/*.md` (23 pages including front matter, Chapters 1–20, and Appendices A–M) into `web/src/generated/docsIndex.json` with version (`v0.1.1-trace`), git commit hash, last-verified date, headings, reader paths, and evidence footers, plus copies `docs/book/BOOK.md` to `web/public/downloads/BOOK.md`.
- **Safe Markdown Renderer:** `web/src/components/SafeMarkdown.tsx` renders headings, tables, lists, code blocks, and links purely in React without `dangerouslySetInnerHTML`, filtering link URLs to `https?://`, `/`, or `#` only.
- **UI:** `web/src/pages/DocsPortalPage.tsx` provides sidebar chapter tree, per-page TOC, breadcrumbs, prev/next navigation, reader-path filters, client-side full-text search, evidence footer, repository issue link, and `BOOK.md` download.

### Public Playground (`/playground`)
- **Playground Home & Routing:** `web/src/pages/CheckCenter.tsx` and `web/src/App.tsx` wire `/`, `/docs`, `/playground`, `/paper`, `/evidence`, and `/legal` via `history.pushState` and `api/server.py` SPA fallback.
- **5-Minute Guided Tour:** `web/src/pages/tabs/GuidedTourTab.tsx` walks through synthetic examples (calibrated risk, abstention, step-43 drift, heuristics pattern status, disabled live model) and ends with a client-side non-scored self-check quiz.
- **Break It Labs:** `web/src/pages/tabs/BreakItLabsTab.tsx` provides interactive precomputed explorations of Time Machine (step-43 collapse), Missing-Data Lab (`E15`: `0.6710` clean → `0.2237` at 50% missing), and Calibration Lab (`E7`: raw `0.0479` → Platt `0.0242` / Isotonic `0.0183`).
- **API Sandbox:** `web/src/pages/tabs/ApiSandboxTab.tsx` runs live anonymous requests against `/health`, `/v1/models`, `/v1/public/claims`, and `/v1/heuristics`.
- **Shareable Links Policy:** Share links (`?tab=...`) are enabled strictly for synthetic/benchmark views and disabled for `live` and `rows` (ephemeral, never stored or logged).

### Research Paper (`paper/` and `/paper`)
- **Generator & Manifest Sync:** `scripts/generate_paper.py` generates `paper/main.tex`, `paper/main.md`, `paper/refs.bib`, `paper/CITATION.cff`, `paper/README_BUILD.md`, `paper/tables/results_summary.tex`, `paper/figures/step43_shift.{png,pdf}`, `paper/figures/missingness_e15.{png,pdf}`, and `docs/paper/LITERATURE_TO_VERIFY.md`, and syncs `.tex`/`.md`/`.bib`/`CITATION.cff` to `web/public/downloads/`.
- **Web Paper View:** `web/src/pages/PaperPage.tsx` adds download buttons for LaTeX, Markdown, BibTeX, and `CITATION.cff`, plus a manifest-verified Negative Results Summary Box.

## 2. What Is Hidden / Disabled and Why
- **Experimental Live Model (`D-25`):** Disabled (`"Experimental live model: not enabled"`). No validated model exists for current 2026 chain data.
- **Elliptic++ Public Serving (`D-27`):** Not served or displayed (no licence found in upstream repository).
- **Dataset Annotations (`D-28`):** Hidden by default pending written counsel/dataset-owner permission.
- **Graph Upload (`D-29`):** Deferred until an audited inductive GNN artifact exists; GraphSAGE is shown strictly as a lower-performing comparison (`0.4235 ± 0.0365`).
- **Grounded Reporting UI (`B6` / `H6`):** Hidden in Check Center (`H6 UNVERIFIED`: 0 real LLM family evaluations run).
- **Compiled Paper PDF (`paper/main.pdf`):** Not built offline because `pdflatex` and `pandoc` are not installed in this environment; build instructions are in `paper/README_BUILD.md`.

## 3. Verification & Evidence IDs
- `B8.3`: Docs index integrity, `SafeMarkdown.tsx` XSS/URL guard, and `BOOK.md` download (`tests/contract/test_docs_paper_playground.py`).
- `B8.4`: Frontend TypeScript + Vite build (`npm run build`), SPA route serving (`/docs`, `/playground`, `/paper`, `/evidence`, `/legal`), and copy/claims lint (`tests/contract/test_web_copy_and_claims.py`).
- `B12.2`: Paper sources, figures, tables, BibTeX, `CITATION.cff`, manifest sync, and banned-term scan (`tests/contract/test_docs_paper_playground.py`).

## 4. Literature Awaiting Author Verification
- See `docs/paper/LITERATURE_TO_VERIFY.md` for optional citations (e.g., EvolveGCN, Temporal Graph Networks, TADDY, recent 2024–2026 Bitcoin AML benchmarks) that were intentionally excluded from `paper/refs.bib` because they could not be verified offline.

## 5. Human-Only Items & Push Commands
- All human-only items (history cleanup per `HISTORY_CLEANUP.md`, legal/DPDP review, dataset permissions, author/AI-disclosure placeholders, `pdflatex` compilation, venue template) are listed in `docs/readiness/RELEASE_CHECKLIST.md`.
- **Do NOT push from this uncleaned repo** (contains historical binary blobs per `F-02`). Follow `docs/readiness/HISTORY_CLEANUP.md` on a fresh clone first, then push from `~/chainguard_public_clean`.
