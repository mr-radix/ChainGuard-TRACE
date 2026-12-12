# Building the Research Paper PDF

```bash
cd paper
pdflatex main.tex && bibtex main && pdflatex main.tex && pdflatex main.tex
```
*(Note: `pdflatex` and `pandoc` were not installed offline in the build environment.)*
