# ChainGuard-TRACE Release Checklist (Human-Only Actions)

All automated engineering checks on `release/readiness` are complete. The items below require **human/owner action** before public release or deployment.

## 1. Before Public GitHub Push (Target T1)
- [ ] **Run history cleanup on a fresh clone** (`docs/readiness/HISTORY_CLEANUP.md`) to strip pre-cleanup `exported_models/*.joblib` & `elliptic_graphsage.pt` blobs (`F-02`).
- [ ] **Verify cleaned clone history:**
  ```bash
  git rev-list --objects --all | grep -E '\.(joblib|pt|pth|pkl|npz|parquet)$|Dataset/'
  ```
- [ ] **Commands to push ONLY from the cleaned clone** (do NOT push uncleaned history):
  ```bash
  cd ~/chainguard_public_clean
  git remote add public https://github.com/mr-radix/ChainGuard-TRACE.git
  git push public release/readiness:main
  git push public --tags
  ```

## 2. Before Public Website Launch (Target T2)
- [ ] **Dataset permissions (`D-28`):** Obtain written permission/counsel sign-off for Elliptic (`CC BY-NC-ND 4.0`) demo outputs, uploaded-schema scoring, and whether dataset annotations may be displayed (currently hidden).
- [ ] **Legal review (`D-30`):** Legal counsel review of `docs/PRIVACY_DRAFT.md`, `docs/TERMS_DRAFT.md`, and `docs/DPDP_COMPLIANCE_MAP.md` (verify DPDP Rules 2025 commencement dates in the official Gazette; confirm CERT-In applicability).
- [ ] **Provider & vendor details:** Confirm Esplora provider (`CHAINGUARD_ESPLORA_URL`) terms/rate limits, hosting VPS/container vendor & country, and replace `[PLACEHOLDER]` takedown email in `web/src/content/copy.ts` and `docs/PRIVACY_DRAFT.md`.
- [ ] **Secrets, dependency scan & TLS:** Rotate `CHAINGUARD_TRACE_API_TOKEN`, run `pip-audit` / `npm audit` online, run Lighthouse mobile/accessibility audit on staging (`>=90` perf / `>=95` a11y), and verify Caddy TLS + DB backup/restore.
- [ ] **Remove `"DEMO, NOT LAUNCHED"` banner** only after all items above are signed off.

## 3. Before Paper / Preprint Submission (Target T3)
- [ ] **Author details & affiliations:** Replace placeholders in `paper/main.tex`, `paper/main.md`, and `paper/CITATION.cff` with final author names, affiliations, ORCID, and competing-interests statement.
- [ ] **AI-assistance disclosure:** Complete the AI-assistance disclosure section truthfully per target venue policy.
- [ ] **Literature verification:** Verify and complete optional references in `docs/paper/LITERATURE_TO_VERIFY.md` before adding any citations beyond the verified `paper/refs.bib` set.
- [ ] **Venue selection & PDF build:** Select venue template (if applicable) and compile `paper/main.tex` to PDF using `pdflatex` + `bibtex` (see `paper/README_BUILD.md`; `pdflatex`/`pandoc` were unavailable offline).
- [ ] **Ethics & disclosure review:** Confirm `docs/ETHICS_AND_RELEASE.md` and `D-26` Elliptic leakage caveats are accurately stated in the camera-ready PDF.
- [ ] **Repository release tag:** Tag `v0.1.1-trace` on the cleaned public repository.
