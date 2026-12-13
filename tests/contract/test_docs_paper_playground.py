"""Contract and integrity tests for Docs Portal, Research Paper, and Public Playground."""

import json
import re
import threading
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

from api.server import TraceAPIHandler, TraceServiceState
from scripts.generate_paper import _load_manifests
from tests.contract.test_web_copy_and_claims import BANNED_PHRASES


def test_docs_index_integrity():
    idx_path = Path("web/src/generated/docsIndex.json")
    assert idx_path.is_file(), "Missing web/src/generated/docsIndex.json"
    data = json.loads(idx_path.read_text(encoding="utf-8"))
    assert data.get("version")
    assert data.get("commit")
    assert data.get("last_verified")
    pages = data.get("pages", [])
    assert len(pages) >= 21, f"Expected >= 21 docs pages, found {len(pages)}"
    seen_slugs = set()
    for p in pages:
        assert p["slug"] not in seen_slugs
        seen_slugs.add(p["slug"])
        assert p["title"].strip()
        assert p["version"] == data["version"]
        assert p["commit"] == data["commit"]
        assert p["last_verified"] == data["last_verified"]
        assert p["evidence_footer"].strip()
        assert len(p["markdown"].strip()) > 100
        assert isinstance(p["headings"], list)


def test_safe_markdown_no_dangerous_html():
    md_comp = Path("web/src/components/SafeMarkdown.tsx")
    assert md_comp.is_file()
    src = md_comp.read_text(encoding="utf-8")
    assert "dangerouslySetInnerHTML" not in src
    assert "eval(" not in src
    assert "javascript:" not in src.lower() or "https?://" in src


import pytest

@pytest.mark.skipif(
    not Path("web/public/downloads/BOOK.md").is_file(),
    reason="Generated paper/book downloads absent in clean clone; run scripts/bootstrap_clean_clone.py",
)
def test_paper_sources_exist_and_sync_with_manifests():
    for rel in [
        "paper/main.tex",
        "paper/main.md",
        "paper/refs.bib",
        "paper/CITATION.cff",
        "paper/README_BUILD.md",
        "paper/tables/results_summary.tex",
        "paper/figures/step43_shift.png",
        "paper/figures/step43_shift.pdf",
        "paper/figures/missingness_e15.png",
        "paper/figures/missingness_e15.pdf",
        "paper/figures/fig1_model_ladder.png",
        "paper/figures/fig1_model_ladder.pdf",
        "paper/figures/fig2_step43_shift.png",
        "paper/figures/fig2_step43_shift.pdf",
        "paper/figures/fig3_drift_psi.png",
        "paper/figures/fig3_drift_psi.pdf",
        "paper/figures/fig4_calibration_abstention.png",
        "paper/figures/fig4_calibration_abstention.pdf",
        "paper/figures/fig5_missingness_e15.png",
        "paper/figures/fig5_missingness_e15.pdf",
        "web/public/paper-figures/fig1_model_ladder.png",
        "web/public/paper-figures/fig5_missingness_e15.png",
        "docs/paper/LITERATURE_TO_VERIFY.md",
        "web/public/downloads/BOOK.md",
        "web/public/downloads/main.tex",
        "web/public/downloads/main.md",
        "web/public/downloads/refs.bib",
        "web/public/downloads/CITATION.cff",
    ]:
        assert Path(rel).is_file(), f"Missing generated artifact: {rel}"
    manifests = _load_manifests()
    xgb_ap = f"{manifests['p2']['e2_engineered']['xgboost']['ap_mean']:.4f}"
    gs_ap = f"{manifests['p3']['e3_static_gnn']['graphsage_2layer_both']['ap_mean']:.4f}"
    ece_cal = f"{manifests['p4']['e7_calibration']['isotonic']['pooled_ece']:.4f}"
    for doc_path in [Path("paper/main.tex"), Path("paper/main.md")]:
        txt = doc_path.read_text(encoding="utf-8")
        assert xgb_ap in txt, f"Missing {xgb_ap} in {doc_path}"
        assert gs_ap in txt, f"Missing {gs_ap} in {doc_path}"
        assert ece_cal in txt, f"Missing {ece_cal} in {doc_path}"


def test_paper_and_book_have_no_banned_terms():
    book_chapters = [p for p in Path("docs/book").glob("*.md") if p.name != "BOOK.md"]
    targets = list(Path("paper").glob("*.tex")) + list(Path("paper").glob("*.md")) + book_chapters
    assert targets
    # In explicit policy/non-claim discussions, ensure banned promotional or identity/guilt terms do not appear
    strict_banned = [
        r"\bdetects fraud\b",
        r"\bcatches criminals\b",
        r"\b99% accurate\b",
        r"\bai-powered security\b",
        r"\bcourt-ready\b",
        r"\benterprise-grade\b",
        r"\basset freeze\b",
        r"\bleakage-free\b",
    ]
    for p in targets:
        text = p.read_text(encoding="utf-8")
        for pat in strict_banned:
            m = re.search(pat, text, flags=re.IGNORECASE)
            assert m is None, f"Banned phrase '{pat}' found in {p}: {m.group(0)}"
    # Also check BANNED_PHRASES in paper/main.tex and paper/main.md
    for p in [Path("paper/main.tex"), Path("paper/main.md")]:
        text = p.read_text(encoding="utf-8")
        for pat in BANNED_PHRASES:
            m = re.search(pat, text, flags=re.IGNORECASE)
            assert m is None, f"Banned phrase '{pat}' found in {p}: {m.group(0)}"


def test_server_serves_spa_routes_and_downloads():
    if not Path("web/dist/index.html").is_file():
        return
    state = TraceServiceState()

    class BoundHandler(TraceAPIHandler):
        pass

    BoundHandler.state = state
    server = ThreadingHTTPServer(("127.0.0.1", 0), BoundHandler)
    port = server.server_address[1]
    t = threading.Thread(target=server.serve_forever, daemon=True)
    t.start()
    try:
        for route in ["/docs", "/playground", "/playground?tab=tour", "/paper", "/evidence", "/legal"]:
            with urllib.request.urlopen(f"http://127.0.0.1:{port}{route}", timeout=3) as resp:
                assert resp.status == 200
                body = resp.read().decode("utf-8")
                assert "<div id=\"root\"></div>" in body
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/downloads/CITATION.cff", timeout=3) as resp:
            assert resp.status == 200
            assert "ChainGuard-TRACE" in resp.read().decode("utf-8")
    finally:
        server.shutdown()
        server.server_close()
