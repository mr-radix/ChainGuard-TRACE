# Building the ChainGuard-TRACE Research Paper (`paper/BUILD.md`)

1. **Verify Metrics Against Clean-HEAD Manifests:**
   All quantitative claims in `paper/main.tex`, `paper/main.md`, and `paper/tables/results_summary.tex` must match `docs/CLAIMS.md` and `experiments/phase*/manifest.json` (`dirty=false`).

2. **Compile PDF (requires a TeX distribution with `pdflatex` and `bibtex`):**
   ```bash
   cd paper
   pdflatex -interaction=nonstopmode main.tex
   bibtex main
   pdflatex -interaction=nonstopmode main.tex
   pdflatex -interaction=nonstopmode main.tex
   ```

3. **Human-Only Pre-Submission Gates:**
   - Complete author names, affiliations, funding, competing-interest, and AI-assistance disclosure fields in `paper/main.tex` (`[VERIFY]`).
   - Verify `docs/paper/LITERATURE_TO_VERIFY.md` references.
