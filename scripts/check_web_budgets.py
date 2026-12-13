#!/usr/bin/env python3
"""Verify ChainGuard-TRACE web build budgets, CSP hygiene, and zero third-party hosts."""

import gzip
import re
import sys
from pathlib import Path

DIST = Path("web/dist")
ASSETS = DIST / "assets"

BUDGET_INITIAL_JS_GZ_KB = 150.0
BUDGET_CSS_GZ_KB = 60.0
BUDGET_3D_CHUNK_GZ_KB = 700.0
BUDGET_POSTER_KB = 120.0


def gz_kb(path: Path) -> float:
    return len(gzip.compress(path.read_bytes(), compresslevel=9)) / 1024.0


def main() -> int:
    if not DIST.is_dir() or not ASSETS.is_dir():
        print("FAIL: web/dist/ not found. Run `cd web && npm run build` first.")
        return 1

    index_js = sorted(ASSETS.glob("index-*.js"))
    index_css = sorted(ASSETS.glob("index-*.css"))
    northline_js = sorted(ASSETS.glob("NorthlineCanvas-*.js"))
    poster = DIST / "poster-northline.svg"
    index_html = DIST / "index.html"

    assert len(index_js) == 1, f"Expected 1 index-*.js, found {len(index_js)}"
    assert len(index_css) == 1, f"Expected 1 index-*.css, found {len(index_css)}"
    assert len(northline_js) == 1, f"Expected 1 NorthlineCanvas-*.js, found {len(northline_js)}"
    assert poster.is_file(), "Missing dist/poster-northline.svg"
    assert index_html.is_file(), "Missing dist/index.html"

    init_js_kb = gz_kb(index_js[0])
    css_kb = gz_kb(index_css[0])
    chunk_3d_kb = gz_kb(northline_js[0])
    poster_kb = poster.stat().st_size / 1024.0

    print(f"Initial JS (gzip): {init_js_kb:.2f} kB (budget <= {BUDGET_INITIAL_JS_GZ_KB} kB)")
    print(f"Initial CSS (gzip): {css_kb:.2f} kB (budget <= {BUDGET_CSS_GZ_KB} kB)")
    print(f"3D Chunk (gzip): {chunk_3d_kb:.2f} kB (budget <= {BUDGET_3D_CHUNK_GZ_KB} kB)")
    print(f"Poster SVG: {poster_kb:.2f} kB (budget <= {BUDGET_POSTER_KB} kB)")

    failures = []
    if init_js_kb > BUDGET_INITIAL_JS_GZ_KB:
        failures.append(f"Initial JS {init_js_kb:.2f} kB > {BUDGET_INITIAL_JS_GZ_KB} kB")
    if css_kb > BUDGET_CSS_GZ_KB:
        failures.append(f"Initial CSS {css_kb:.2f} kB > {BUDGET_CSS_GZ_KB} kB")
    if chunk_3d_kb > BUDGET_3D_CHUNK_GZ_KB:
        failures.append(f"3D chunk {chunk_3d_kb:.2f} kB > {BUDGET_3D_CHUNK_GZ_KB} kB")
    if poster_kb > BUDGET_POSTER_KB:
        failures.append(f"Poster {poster_kb:.2f} kB > {BUDGET_POSTER_KB} kB")

    # CSP & Privacy checks on built HTML/JS/CSS
    html_text = index_html.read_text(encoding="utf-8")
    inline_scripts = re.findall(r"<script(?![^>]*\bsrc=)[^>]*>", html_text, flags=re.IGNORECASE)
    if inline_scripts:
        failures.append(f"Inline <script> found in dist/index.html: {inline_scripts}")

    for asset in list(ASSETS.glob("*.js")) + list(ASSETS.glob("*.css")):
        txt = asset.read_text(encoding="utf-8", errors="ignore")
        for forbidden in ("jsdelivr.net", "fonts.googleapis.com", "fonts.gstatic.com", "images.higgs.ai", "cloudfront.net"):
            if forbidden in txt:
                failures.append(f"Forbidden external host '{forbidden}' found in {asset.name}")

    if failures:
        for f in failures:
            print(f"FAIL: {f}")
        return 1

    print("PASS: All web budgets, CSP hygiene, and zero-external-host checks passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
