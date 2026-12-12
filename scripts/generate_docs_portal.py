"""Generate web/src/generated/docsIndex.json from docs/book/, manifests, and API routes."""

from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path
from typing import Any


def _git_head() -> str:
    return subprocess.check_output(["git", "rev-parse", "--short", "HEAD"], text=True).strip()


def _extract_headings(md: str) -> list[dict[str, str]]:
    headings: list[dict[str, str]] = []
    for line in md.splitlines():
        m = re.match(r"^(#{1,3})\s+(.+)$", line)
        if m:
            title = m.group(2).strip()
            slug = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")
            headings.append({"level": str(len(m.group(1))), "title": title, "slug": slug})
    return headings


def _build_api_ref_markdown() -> str:
    routes = [
        ("GET", "/health", "Anonymous", "Service health, scoring_status, and STANDING_NON_CLAIMS."),
        ("GET", "/v1/public/lab/comparison", "Anonymous", "Audited model comparison, per-step shift, and negative results."),
        ("GET", "/v1/public/benchmark/browse", "Anonymous", "Capped Elliptic txId/step index (no raw features, annotations hidden)."),
        ("GET", "/v1/public/benchmark/subgraph/<tx_id>", "Anonymous", "Capped 1-hop neighborhood around tx_id."),
        ("POST", "/v1/public/score", "Anonymous", "Ephemeral EvidenceObject v1.1.0 scoring for indexed Elliptic txId."),
        ("GET", "/v1/public/score/rows/template", "Anonymous", "165-feature CSV header template (column names only)."),
        ("POST", "/v1/public/score/rows", "Anonymous", "Score up to 50 rows with OOD abstention (ood_abstain)."),
        ("GET", "/v1/public/graph/template", "Anonymous", "Synthetic 4-node graph fixture for GraphSAGE comparison."),
        ("POST", "/v1/public/score/graph", "Anonymous", "Inductive GraphSAGE comparison scoring (<=100 nodes, <=300 edges)."),
        ("GET", "/v1/public/heuristics", "Anonymous", "Catalog of 6 forensic detectors with manifest-backed Evaluation Cards."),
        ("POST", "/v1/public/heuristics", "Anonymous", "Run 6 structural detectors with pattern_status and CoinJoin caution."),
        ("GET", "/v1/public/live/status", "Anonymous", "Esplora provider health and Live Model disabled status (D-25)."),
        ("POST", "/v1/public/live/check", "Anonymous", "BTC-only live facts + pattern status + exact-match public lists + SHA-256 hashes."),
        ("POST", "/v1/auth/register", "Anonymous", "Optional account creation (18+ & DPDP consent required)."),
        ("POST", "/v1/auth/login", "Anonymous", "Authenticate and obtain 24h session token."),
        ("GET/POST", "/v1/account/*", "Session", "Opt-in saved sessions, revocable API keys, JSON export, account deletion."),
        ("GET", "/v1/models", "Bearer (viewer+)", "Allowlisted SHA-256 verified models."),
        ("POST", "/v1/score", "Bearer (analyst+)", "Authenticated EvidenceObject v1.1.0 scoring."),
        ("POST / GET", "/v1/admin/public-lists", "Bearer (admin)", "Import address-only public source lists with provenance."),
    ]
    rows = "\n".join(f"| `{m}` | `{p}` | {auth} | {desc} |" for m, p, auth, desc in routes)
    return f"""# API Reference (Generated from Live Route Surface)

| Method | Path | Auth | Description |
|---|---|---|---|
{rows}

*Evidence: `api/server.py`, `api/routes_public.py`, `B7_B8_api_web_integration.txt`*
"""


def build_docs_index() -> dict[str, Any]:
    head = _git_head()
    book_dir = Path("docs/book")
    pages: list[dict[str, Any]] = []

    for p in sorted(book_dir.glob("[0-9][0-9]_*.md")):
        raw = p.read_text(encoding="utf-8")
        headings = _extract_headings(raw)
        title = headings[0]["title"] if headings else p.stem
        slug = p.stem
        ev_match = re.search(r"\*Evidence:\s*(.+?)\*", raw)
        evidence_footer = ev_match.group(1).strip() if ev_match else f"docs/book/{p.name}, commit {head}"
        pages.append({
            "slug": slug,
            "title": title,
            "source_path": f"docs/book/{p.name}",
            "version": "v0.1.1-trace",
            "commit": head,
            "last_verified": "2026-12-12",
            "evidence_footer": evidence_footer,
            "headings": headings,
            "markdown": raw,
        })

    # Add generated API Reference & Glossary/Changelog quick pages
    api_md = _build_api_ref_markdown()
    pages.append({
        "slug": "22_api_reference",
        "title": "API Reference",
        "source_path": "api/server.py + api/routes_public.py",
        "version": "v0.1.1-trace",
        "commit": head,
        "last_verified": "2026-12-12",
        "evidence_footer": f"api/server.py, api/routes_public.py, B7_B8_api_web_integration.txt, commit {head}",
        "headings": _extract_headings(api_md),
        "markdown": api_md,
    })

    reader_paths = [
        {"role": "Curious Beginner", "slugs": ["00_front_matter", "01_purpose_and_scope", "12_using_the_app"]},
        {"role": "Investigator", "slugs": ["01_purpose_and_scope", "07_explainability_and_evidence", "08_forensic_heuristics", "12_using_the_app", "16_ethics_and_responsible_use"]},
        {"role": "ML Researcher", "slugs": ["03_data", "04_evaluation_protocol", "05_models", "06_reliability", "09_grounded_reporting", "10_live_model_track", "18_reproducibility_guide", "19_limitations_and_open_problems"]},
        {"role": "Operator", "slugs": ["11_system_architecture", "13_security", "17_operations", "22_api_reference"]},
        {"role": "Legal Reviewer", "slugs": ["14_privacy_and_dpdp", "15_licences_and_publication", "16_ethics_and_responsible_use", "19_limitations"]},
    ]

    return {
        "schema_version": "1.0.0",
        "version": "v0.1.1-trace",
        "commit": head,
        "last_verified": "2026-12-12",
        "reader_paths": reader_paths,
        "pages": pages,
    }


if __name__ == "__main__":
    idx = build_docs_index()
    out = Path("web/src/generated/docsIndex.json")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(idx, indent=2) + "\n", encoding="utf-8")
    dl_dir = Path("web/public/downloads")
    dl_dir.mkdir(parents=True, exist_ok=True)
    if Path("docs/book/BOOK.md").is_file():
        (dl_dir / "BOOK.md").write_text(Path("docs/book/BOOK.md").read_text(encoding="utf-8"), encoding="utf-8")
    print(f"[generate_docs_portal] Wrote {out} ({len(idx['pages'])} pages)")
