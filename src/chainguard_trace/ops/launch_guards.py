"""Production launch-guard validator for ChainGuard-TRACE."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

RESERVED_DOMAINS = (".example", ".test", ".invalid", ".localhost", "example.com", "example.org", "example.net")
FORBIDDEN_HOSTS = ("jsdelivr.net", "fonts.googleapis.com", "fonts.gstatic.com", "images.higgs.ai", "cloudfront.net")


def _is_truthy(val: str | None, default: bool = False) -> bool:
    if val is None:
        return default
    return val.strip().lower() in ("1", "true", "yes", "on")


def evaluate_launch_guards(env: dict[str, str] | None = None, repo_root: Path | None = None) -> dict[str, Any]:
    """Evaluate all production launch guards and return a structured PASS/FAIL table."""
    cfg = env if env is not None else dict(os.environ)
    root = repo_root if repo_root is not None else Path(".")
    checks: list[dict[str, str]] = []

    # LG-01: Takedown / grievance contact (email or https URL) must be configured and non-reserved
    contact = (cfg.get("CHAINGUARD_TAKEDOWN_EMAIL") or cfg.get("CHAINGUARD_TAKEDOWN_CONTACT") or "").strip().lower()
    is_valid_url = contact.startswith("https://") and not any(d in contact for d in RESERVED_DOMAINS)
    is_valid_email = "@" in contact and not any(contact.endswith(d) or f"@{d}" in contact for d in RESERVED_DOMAINS)
    if not contact or not (is_valid_url or is_valid_email):
        checks.append({"id": "LG-01", "name": "Takedown Contact", "status": "FAIL", "detail": "Missing or reserved/example domain"})
    else:
        checks.append({"id": "LG-01", "name": "Takedown Contact", "status": "PASS", "detail": "Configured non-reserved domain"})

    # LG-02: Operator name configured and non-placeholder
    op = cfg.get("CHAINGUARD_OPERATOR_NAME", "").strip()
    if not op or op.lower() in ("placeholder", "tbd", "todo", "example"):
        checks.append({"id": "LG-02", "name": "Operator Name", "status": "FAIL", "detail": "Missing or placeholder"})
    else:
        checks.append({"id": "LG-02", "name": "Operator Name", "status": "PASS", "detail": op})

    # LG-03: Demo banner cannot be disabled while PRIVACY_DRAFT / TERMS_DRAFT remain DRAFT
    demo_on = _is_truthy(cfg.get("CHAINGUARD_DEMO_BANNER", "1"), default=True)
    priv_p = root / "docs/PRIVACY_DRAFT.md"
    terms_p = root / "docs/TERMS_DRAFT.md"
    has_draft = any(p.is_file() and "DRAFT" in p.read_text(encoding="utf-8") for p in (priv_p, terms_p))
    if has_draft and not demo_on:
        checks.append({"id": "LG-03", "name": "Demo Banner vs Draft Docs", "status": "FAIL", "detail": "DEMO banner off while DRAFT docs exist"})
    else:
        checks.append({"id": "LG-03", "name": "Demo Banner vs Draft Docs", "status": "PASS", "detail": "Consistent"})

    # LG-04: Consent notice version present
    c_ver = cfg.get("CHAINGUARD_CONSENT_VERSION", "").strip()
    if not c_ver:
        checks.append({"id": "LG-04", "name": "Consent Version", "status": "FAIL", "detail": "CHAINGUARD_CONSENT_VERSION missing"})
    else:
        checks.append({"id": "LG-04", "name": "Consent Version", "status": "PASS", "detail": c_ver})

    # LG-05: Live model flag off unless gate-pass artifact exists
    live_on = _is_truthy(cfg.get("CHAINGUARD_LIVE_MODEL_ENABLED", "0"), default=False)
    live_gate = root / "artifacts/live_gate_passed.json"
    if live_on and not live_gate.is_file():
        checks.append({"id": "LG-05", "name": "Live Model Gate", "status": "FAIL", "detail": "Enabled without artifacts/live_gate_passed.json"})
    else:
        checks.append({"id": "LG-05", "name": "Live Model Gate", "status": "PASS", "detail": "Disabled or gated"})

    # LG-06: Graph Upload / Reports flags off unless prerequisite artifacts exist
    graph_on = _is_truthy(cfg.get("CHAINGUARD_GRAPH_UPLOAD_ENABLED", "0"), default=False)
    reports_on = _is_truthy(cfg.get("CHAINGUARD_REPORTS_ENABLED", "0"), default=False)
    graph_art = root / "artifacts/inductive_gnn_audited.json"
    rep_art = root / "experiments/phase6_reporting/manifest.json"
    if graph_on and not graph_art.is_file():
        checks.append({"id": "LG-06", "name": "Feature Flags", "status": "FAIL", "detail": "Graph Upload on without audited inductive artifact"})
    elif reports_on and not rep_art.is_file():
        checks.append({"id": "LG-06", "name": "Feature Flags", "status": "FAIL", "detail": "Reports on without phase6 manifest"})
    else:
        checks.append({"id": "LG-06", "name": "Feature Flags", "status": "PASS", "detail": "Gated"})

    # LG-07: Built web assets free of third-party hosts & CSP present in server
    dist_assets = root / "web/dist/assets"
    ext_hits: list[str] = []
    if dist_assets.is_dir():
        for asset in list(dist_assets.glob("*.js")) + list(dist_assets.glob("*.css")):
            txt = asset.read_text(encoding="utf-8", errors="ignore")
            for host in FORBIDDEN_HOSTS:
                if host in txt:
                    ext_hits.append(f"{asset.name}:{host}")
    srv_py = root / "api/server.py"
    has_csp = srv_py.is_file() and "Content-Security-Policy" in srv_py.read_text(encoding="utf-8")
    if ext_hits or not has_csp:
        checks.append({"id": "LG-07", "name": "CSP & Zero Third-Party Hosts", "status": "FAIL", "detail": f"ext={ext_hits}, csp={has_csp}"})
    else:
        checks.append({"id": "LG-07", "name": "CSP & Zero Third-Party Hosts", "status": "PASS", "detail": "Clean"})

    passed = all(c["status"] == "PASS" for c in checks)
    return {"passed": passed, "checks": checks}


def enforce_launch_guards(env: dict[str, str] | None = None, repo_root: Path | None = None) -> None:
    """Raise RuntimeError if running in production mode and any launch guard fails."""
    cfg = env if env is not None else dict(os.environ)
    if cfg.get("CHAINGUARD_ENV", "").strip().lower() != "production":
        return
    res = evaluate_launch_guards(cfg, repo_root=repo_root)
    if not res["passed"]:
        failed = [f"{c['id']}({c['detail']})" for c in res["checks"] if c["status"] != "PASS"]
        raise RuntimeError(f"Production launch guards failed: {', '.join(failed)}")
