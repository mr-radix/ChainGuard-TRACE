# Building the ChainGuard-TRACE Research Paper (`paper/BUILD.md`)

1. **Sync Paper Sources from Clean-HEAD Manifests:**
   ```bash
   .venv/bin/python scripts/generate_paper.py
   ```
   *(The script fails if any manifest-backed metric disagrees with `docs/CLAIMS.md`.)*

2. **Compile PDF (requires a TeX distribution with `pdflatex` and `bibtex`):**
   ```bash
   cd paper
   pdflatex -interaction=nonstopmode main.tex
   bibtex main
   pdflatex -interaction=nonstopmode main.tex
   pdflatex -interaction=nonstopmode main.tex
   ```

3. **Human-Only Pre-Submission Gates:**
   - Complete author names, affiliations, funding, competing-interest, and AI-assistance disclosure fields in `paper/main.tex` (`HUMAN-ONLY`).
   - Verify `docs/paper/LITERATURE_TO_VERIFY.md` references.
