"""Tests for scripts/verify_human_evidence.py budget and UNVERIFIED gates."""

import json

from scripts.verify_human_evidence import check_fps_benchmark, check_lighthouse, evaluate_all


def test_missing_human_evidence_stays_unverified(tmp_path):
    rows = evaluate_all(tmp_path)
    assert all(r["status"] == "UNVERIFIED" for r in rows)


def test_lighthouse_and_fps_budgets_pass_and_fail(tmp_path):
    lh_ok = tmp_path / "lh_ok.json"
    lh_ok.write_text(json.dumps({
        "categories": {
            "performance": {"score": 0.92},
            "accessibility": {"score": 0.98},
            "best-practices": {"score": 1.0},
            "seo": {"score": 0.96},
        },
        "audits": {
            "largest-contentful-paint": {"numericValue": 1800},
            "cumulative-layout-shift": {"numericValue": 0.01},
            "total-blocking-time": {"numericValue": 80},
        },
    }), encoding="utf-8")
    assert check_lighthouse(lh_ok, min_perf=80)["status"] == "PASS"

    lh_bad = tmp_path / "lh_bad.json"
    lh_bad.write_text(json.dumps({
        "categories": {"performance": {"score": 0.70}, "accessibility": {"score": 0.98}, "best-practices": {"score": 1.0}, "seo": {"score": 0.96}},
        "audits": {"largest-contentful-paint": {"numericValue": 3100}, "cumulative-layout-shift": {"numericValue": 0.01}, "total-blocking-time": {"numericValue": 80}},
    }), encoding="utf-8")
    assert check_lighthouse(lh_bad, min_perf=80)["status"] == "FAIL"

    fps_ok = tmp_path / "fps.json"
    fps_ok.write_text(json.dumps({"high_median_fps": 59, "balanced_median_fps": 48, "low_median_fps": 33, "heap_growth_pct": 1.2, "min_contrast": 6.1}), encoding="utf-8")
    assert check_fps_benchmark(fps_ok)["status"] == "PASS"
