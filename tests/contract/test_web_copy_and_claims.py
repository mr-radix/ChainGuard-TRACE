"""Copy-lint (banned terms) and claims-sync contract tests for web/."""

import json
import re
from pathlib import Path

from scripts.generate_web_claims import build_claims_data

BANNED_PHRASES = [
    r"\bcriminal\b",
    r"\bcriminals\b",
    r"\blaunderer\b",
    r"\blaunderers\b",
    r"\bscammer\b",
    r"\bscammers\b",
    r"\bguilty\b",
    r"\bowned by\b",
    r"\bbelongs to\b",
    r"\bdetects fraud\b",
    r"\bcatches criminals\b",
    r"\b99% accurate\b",
    r"\bai-powered security\b",
    r"\bcourt-ready\b",
    r"\benterprise-grade\b",
    r"\basset freeze\b",
    r"\bleakage-free\b",
]


def test_web_copy_has_no_banned_terms():
    web_src = Path("web/src")
    files = list(web_src.rglob("*.ts")) + list(web_src.rglob("*.tsx"))
    assert files, "Expected TypeScript files in web/src"
    for p in files:
        text = p.read_text(encoding="utf-8")
        # Strip explicit non-claim negations? No, even in negations we avoided banned words!
        for pat in BANNED_PHRASES:
            m = re.search(pat, text, flags=re.IGNORECASE)
            assert m is None, f"Banned phrase '{pat}' found in {p}: {m.group(0)}"


def test_web_claims_data_is_in_sync_with_manifests():
    generated_path = Path("web/src/generated/claimsData.json")
    assert generated_path.is_file(), "Missing web/src/generated/claimsData.json"
    on_disk = json.loads(generated_path.read_text(encoding="utf-8"))
    expected = build_claims_data()
    assert on_disk == expected, "web/src/generated/claimsData.json is out of sync with clean-HEAD manifests"
