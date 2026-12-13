"""Regression tests for production-mode Launch Guards and launch_preflight."""

import pytest


def test_launch_guards_block_placeholders_and_missing_gates(tmp_path):
    from src.chainguard_trace.ops.launch_guards import evaluate_launch_guards

    # 1. Reserved .example takedown domain must fail in production
    res = evaluate_launch_guards({
        "CHAINGUARD_ENV": "production",
        "CHAINGUARD_TAKEDOWN_EMAIL": "research-takedown@chainguard-trace.example",
        "CHAINGUARD_OPERATOR_NAME": "ChainGuard Research",
        "CHAINGUARD_CONSENT_VERSION": "2026-12-v1",
        "CHAINGUARD_DEMO_BANNER": "1",
    })
    assert not res["passed"]
    assert any(c["id"] == "LG-01" and c["status"] == "FAIL" for c in res["checks"])

    # 2. Turning off demo banner while DRAFT docs remain must fail
    res2 = evaluate_launch_guards({
        "CHAINGUARD_ENV": "production",
        "CHAINGUARD_TAKEDOWN_EMAIL": "abuse@chainguard-research.org",
        "CHAINGUARD_OPERATOR_NAME": "Mr Radix",
        "CHAINGUARD_CONSENT_VERSION": "2026-12-v1",
        "CHAINGUARD_DEMO_BANNER": "0",
    })
    assert not res2["passed"]
    assert any(c["id"] == "LG-03" and c["status"] == "FAIL" for c in res2["checks"])

    # 3. Missing consent version must fail
    res3 = evaluate_launch_guards({
        "CHAINGUARD_ENV": "production",
        "CHAINGUARD_TAKEDOWN_EMAIL": "abuse@chainguard-research.org",
        "CHAINGUARD_OPERATOR_NAME": "Mr Radix",
        "CHAINGUARD_CONSENT_VERSION": "",
        "CHAINGUARD_DEMO_BANNER": "1",
    })
    assert not res3["passed"]
    assert any(c["id"] == "LG-04" and c["status"] == "FAIL" for c in res3["checks"])

    # 4. Enabling live model without gate-pass artifact must fail
    res4 = evaluate_launch_guards({
        "CHAINGUARD_ENV": "production",
        "CHAINGUARD_TAKEDOWN_EMAIL": "abuse@chainguard-research.org",
        "CHAINGUARD_OPERATOR_NAME": "Mr Radix",
        "CHAINGUARD_CONSENT_VERSION": "2026-12-v1",
        "CHAINGUARD_DEMO_BANNER": "1",
        "CHAINGUARD_LIVE_MODEL_ENABLED": "1",
    })
    assert not res4["passed"]
    assert any(c["id"] == "LG-05" and c["status"] == "FAIL" for c in res4["checks"])

    # 5. Enabling Graph Upload without audited inductive artifact must fail
    res5 = evaluate_launch_guards({
        "CHAINGUARD_ENV": "production",
        "CHAINGUARD_TAKEDOWN_EMAIL": "abuse@chainguard-research.org",
        "CHAINGUARD_OPERATOR_NAME": "Mr Radix",
        "CHAINGUARD_CONSENT_VERSION": "2026-12-v1",
        "CHAINGUARD_DEMO_BANNER": "1",
        "CHAINGUARD_GRAPH_UPLOAD_ENABLED": "1",
    })
    assert not res5["passed"]
    assert any(c["id"] == "LG-06" and c["status"] == "FAIL" for c in res5["checks"])

    # 6. Valid production config with demo banner on and real contact passes
    res_ok = evaluate_launch_guards({
        "CHAINGUARD_ENV": "production",
        "CHAINGUARD_TAKEDOWN_EMAIL": "takedown@chainguard-research.org",
        "CHAINGUARD_OPERATOR_NAME": "Mr Radix",
        "CHAINGUARD_CONSENT_VERSION": "2026-12-v1",
        "CHAINGUARD_DEMO_BANNER": "1",
    })
    assert res_ok["passed"], f"Expected valid production config to pass: {res_ok}"
