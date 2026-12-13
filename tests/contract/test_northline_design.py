"""Contract tests for Northline design compliance, privacy (DPDP), and copy hygiene."""

import re
import subprocess
import sys
from pathlib import Path


def test_no_northline_or_goose_study_branding_in_web():
    web_files = list(Path("web/src").rglob("*.ts")) + list(Path("web/src").rglob("*.tsx")) + [Path("web/index.html")]
    forbidden = [
        r"northline\s+migration",
        r"snow[\s-]goose",
        r"200x\s+zoom",
        r"five[\s-]year\s+study",
        r"images\.higgs\.ai",
        r"sky-creatures-models",
        r"jsdelivr\.net",
        r"fonts\.googleapis\.com",
    ]
    for p in web_files:
        text = p.read_text(encoding="utf-8")
        for pat in forbidden:
            m = re.search(pat, text, flags=re.IGNORECASE)
            assert m is None, f"Forbidden Northline/CDN string '{pat}' found in {p}: {m.group(0)}"


def test_no_default_storage_writes_in_landing_or_app():
    for rel in ("web/src/App.tsx", "web/src/pages/LandingPage.tsx"):
        text = Path(rel).read_text(encoding="utf-8")
        assert "localStorage." not in text, f"Default localStorage access found in {rel}"
        assert "document.cookie" not in text, f"Cookie write found in {rel}"


import pytest


@pytest.mark.skipif(
    not Path("web/dist").is_dir(),
    reason="web/dist/ not built in clean clone; run `cd web && npm ci && npm run build`",
)
def test_web_budgets_and_csp_script():
    res = subprocess.run([sys.executable, "scripts/check_web_budgets.py"], capture_output=True, text=True, check=False)
    assert res.returncode == 0, f"Budget check failed:\n{res.stdout}\n{res.stderr}"
