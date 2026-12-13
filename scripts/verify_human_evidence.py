#!/usr/bin/env python3
"""Verify human-supplied evidence files in docs/readiness/human_evidence/ against audit budgets."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

EVIDENCE_DIR = Path("docs/readiness/human_evidence")


def check_lighthouse(path: Path, min_perf: int) -> dict[str, Any]:
    if not path.is_file():
        return {"file": path.name, "status": "UNVERIFIED", "detail": "File absent"}
    data = json.loads(path.read_text(encoding="utf-8"))
    cats = data.get("categories", {})
    audits = data.get("audits", {})
    perf = round(cats.get("performance", {}).get("score", 0) * 100)
    a11y = round(cats.get("accessibility", {}).get("score", 0) * 100)
    bp = round(cats.get("best-practices", {}).get("score", 0) * 100)
    seo = round(cats.get("seo", {}).get("score", 0) * 100)
    lcp_ms = float(audits.get("largest-contentful-paint", {}).get("numericValue", 99999))
    cls_val = float(audits.get("cumulative-layout-shift", {}).get("numericValue", 9.9))
    tbt_ms = float(audits.get("total-blocking-time", {}).get("numericValue", 99999))

    ok = (
        perf >= min_perf
        and a11y >= 95
        and bp >= 95
        and seo >= 95
        and lcp_ms <= 2500.0
        and cls_val <= 0.05
        and tbt_ms <= 200.0
    )
    return {
        "file": path.name,
        "status": "PASS" if ok else "FAIL",
        "detail": f"perf={perf} a11y={a11y} bp={bp} seo={seo} LCP={lcp_ms:.0f}ms CLS={cls_val:.3f} TBT={tbt_ms:.0f}ms",
    }


def check_fps_benchmark(path: Path) -> dict[str, Any]:
    if not path.is_file():
        return {"file": path.name, "status": "UNVERIFIED", "detail": "File absent"}
    data = json.loads(path.read_text(encoding="utf-8"))
    ok = (
        float(data.get("high_median_fps", 0)) >= 55.0
        and float(data.get("balanced_median_fps", 0)) >= 45.0
        and float(data.get("low_median_fps", 0)) >= 30.0
        and float(data.get("heap_growth_pct", 100)) < 5.0
        and float(data.get("min_contrast", 0)) >= 4.5
    )
    return {
        "file": path.name,
        "status": "PASS" if ok else "FAIL",
        "detail": json.dumps(data),
    }


def evaluate_all(base_dir: Path = EVIDENCE_DIR) -> list[dict[str, Any]]:
    results = [
        check_lighthouse(base_dir / "lighthouse_landing.json", min_perf=80),
        check_lighthouse(base_dir / "lighthouse_docs.json", min_perf=90),
        check_lighthouse(base_dir / "lighthouse_playground.json", min_perf=90),
        check_lighthouse(base_dir / "lighthouse_paper.json", min_perf=90),
        check_fps_benchmark(base_dir / "runtime_bench.json"),
    ]
    for name in ("coverage.txt", "pip_audit.json", "paper_compiled.pdf", "backup_drill.txt"):
        p = base_dir / name
        results.append({
            "file": name,
            "status": "PASS" if p.is_file() and p.stat().st_size > 0 else "UNVERIFIED",
            "detail": f"size={p.stat().st_size}B" if p.is_file() else "File absent",
        })
    return results


def main() -> int:
    rows = evaluate_all()
    for r in rows:
        print(f"{r['status']:<10} {r['file']:<28} {r['detail']}")
    return 0 if all(r["status"] == "PASS" for r in rows) else 1


if __name__ == "__main__":
    raise SystemExit(main())
