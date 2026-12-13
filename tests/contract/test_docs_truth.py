"""Contract tests enforcing banned-term hygiene and documentation truth."""

import re
from pathlib import Path

BANNED_PATTERNS = (
    r"\bcourt-ready\b",
    r"\benterprise-grade\b",
    r"\basset freeze\b",
    r"\bverified illicit\b",
    r"\bproven to be\b",
    r"\bzero temporal data leakage\b",
    r"\bmulti-chain threat detection\b",
)

DOC_PATHS = (
    "README.md",
    "SECURITY.md",
    "docs/deployment.md",
    "docs/model-cards/elliptic_trace.md",
    "docs/ethics.md",
    "docs/limitations.md",
    "docs/privacy.md",
)


def test_no_banned_terms_in_public_docs() -> None:
    root = Path(__file__).resolve().parents[2]
    for rel in DOC_PATHS:
        text = (root / rel).read_text(encoding="utf-8")
        for pat in BANNED_PATTERNS:
            assert re.search(pat, text, flags=re.IGNORECASE) is None, f"Banned pattern '{pat}' found in {rel}"


def test_readme_not_stale() -> None:
    root = Path(__file__).resolve().parents[2]
    readme = (root / "README.md").read_text(encoding="utf-8")
    assert "74 Passing Tests" not in readme
    assert "Phase 0 Fixes Pending" not in readme
    assert "Not yet downloaded" not in readme
