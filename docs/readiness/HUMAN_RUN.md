# Human-Run Evidence Guide (`HUMAN_RUN.md`)

Run these commands on a machine with network access and Docker/Playwright/TeX installed. Save all outputs into `docs/readiness/human_evidence/` and run `.venv/bin/python scripts/verify_human_evidence.py`.

## 1. Headless Browser, Screenshots, Lighthouse & Axe (`AUD-05`)
```bash
# Install Playwright & Lighthouse once while online
npx playwright install chromium
npm install -g lighthouse @axe-core/cli

# Serve built site locally
cd web && npx vite preview --host 127.0.0.1 --port 4173 &
PREVIEW_PID=$!

# Capture Lighthouse JSON (mobile preset)
mkdir -p docs/readiness/human_evidence
lighthouse http://127.0.0.1:4173/ --output=json --output-path=docs/readiness/human_evidence/lighthouse_landing.json --chrome-flags="--headless"
lighthouse http://127.0.0.1:4173/docs --output=json --output-path=docs/readiness/human_evidence/lighthouse_docs.json --chrome-flags="--headless"
lighthouse http://127.0.0.1:4173/playground --output=json --output-path=docs/readiness/human_evidence/lighthouse_playground.json --chrome-flags="--headless"
lighthouse http://127.0.0.1:4173/paper --output=json --output-path=docs/readiness/human_evidence/lighthouse_paper.json --chrome-flags="--headless"

# Capture CPU/GPU info and 360 / 768 / 1440 px screenshots
lscpu | head -n 20 > docs/readiness/human_evidence/machine_info.txt
nvidia-smi >> docs/readiness/human_evidence/machine_info.txt 2>/dev/null || true
npx playwright screenshot --viewport-size="360,800" http://127.0.0.1:4173/ docs/readiness/human_evidence/shot_360.png
npx playwright screenshot --viewport-size="768,1024" http://127.0.0.1:4173/ docs/readiness/human_evidence/shot_768.png
npx playwright screenshot --viewport-size="1440,900" http://127.0.0.1:4173/ docs/readiness/human_evidence/shot_1440.png
kill $PREVIEW_PID
```

## 2. Coverage & Offline Vulnerability Scan (`P2_04`, `P7`)
```bash
.venv/bin/pip install pytest-cov pip-audit
.venv/bin/python -m pytest --cov=src --cov=api --cov-report=term-missing > docs/readiness/human_evidence/coverage.txt
.venv/bin/pip-audit -r requirements.lock.txt --format json > docs/readiness/human_evidence/pip_audit.json
```

## 3. Paper & Book PDF Compile (`P12`)
```bash
cd paper && pdflatex -interaction=nonstopmode main.tex && bibtex main && pdflatex -interaction=nonstopmode main.tex && pdflatex -interaction=nonstopmode main.tex
cp main.pdf ../docs/readiness/human_evidence/paper_compiled.pdf
```

## 4. Container Dry-Run, Backup/Restore & Rollback Drills (`AUD-06`)
```bash
docker compose build > docs/readiness/human_evidence/docker_build.txt 2>&1
docker compose up -d && curl -fsS http://127.0.0.1:8090/health > docs/readiness/human_evidence/compose_health.json
# Backup & restore drill into scratch sqlite file
cp data/chainguard.db /tmp/backup_test.db && sqlite3 /tmp/backup_test.db "PRAGMA integrity_check;" > docs/readiness/human_evidence/backup_drill.txt
docker compose down
```

## 5. Self-Hosted `Exo 2` Fonts (SIL OFL)
```bash
npm install @fontsource/exo-2
cp node_modules/@fontsource/exo-2/files/exo-2-latin-300-normal.woff2 web/public/fonts/exo2-300.woff2
cp node_modules/@fontsource/exo-2/files/exo-2-latin-400-normal.woff2 web/public/fonts/exo2-400.woff2
cp node_modules/@fontsource/exo-2/files/exo-2-latin-500-normal.woff2 web/public/fonts/exo2-500.woff2
cp node_modules/@fontsource/exo-2/LICENSE docs/readiness/human_evidence/EXO2_OFL_LICENSE.txt
```

## 6. Verify All Imported Evidence
```bash
.venv/bin/python scripts/verify_human_evidence.py
```
