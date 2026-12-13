#!/usr/bin/env python3
"""Print a PASS/FAIL Launch Preflight table for ChainGuard-TRACE."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.chainguard_trace.ops.launch_guards import evaluate_launch_guards


def main() -> int:
    res = evaluate_launch_guards()
    print(f"{'ID':<8} {'Check':<30} {'Status':<8} {'Detail'}")
    print("-" * 78)
    for c in res["checks"]:
        print(f"{c['id']:<8} {c['name']:<30} {c['status']:<8} {c['detail']}")
    print("-" * 78)
    print("OVERALL:", "PASS" if res["passed"] else "FAIL")
    return 0 if res["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
