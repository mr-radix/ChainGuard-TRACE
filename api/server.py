"""Secured, typed ChainGuard-TRACE REST API server (v1)."""

import json
import os
import time
import uuid
from collections import defaultdict
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

from src.chainguard_trace import __version__ as CODE_VERSION
from src.chainguard_trace.evidence.builder import build_evidence_object
from src.chainguard_trace.reporting.pipeline import generate_grounded_report
from src.chainguard_trace.schema.evidence import (
    STANDING_NON_CLAIMS,
    ComponentOutput,
    EvidenceObject,
    EvidenceRecord,
    HeuristicHit,
)
from src.model_serving import validate_crypto_address


class TraceServiceState:
    """In-memory service state for cases, auth tokens/roles, rate limiting, and config."""

    def __init__(
        self,
        tokens: dict[str, str] | None = None,
        allowed_origins: list[str] | None = None,
        max_request_bytes: int = 65536,
        rate_limit_per_minute: int = 120,
    ) -> None:
        # Tokens map secret -> role ('viewer', 'analyst', 'admin')
        if tokens is not None:
            self.tokens = dict(tokens)
        else:
            env_tok = os.environ.get("CHAINGUARD_TRACE_API_TOKEN", "")
            self.tokens = {env_tok: "admin"} if env_tok else {}
        self.allowed_origins = set(allowed_origins or ["http://localhost:8090", "http://127.0.0.1:8090"])
        self.max_request_bytes = max_request_bytes
        self.rate_limit_per_minute = rate_limit_per_minute
        self.cases: dict[str, EvidenceObject] = {}
        self.rate_buckets: dict[str, list[float]] = defaultdict(list)

    def authenticate(self, auth_header: str | None) -> str | None:
        if not auth_header or not auth_header.startswith("Bearer "):
            return None
        token = auth_header.removeprefix("Bearer ").strip()
        return self.tokens.get(token)

    def check_rate_limit(self, client_ip: str) -> bool:
        now = time.time()
        window = [t for t in self.rate_buckets[client_ip] if now - t < 60.0]
        if len(window) >= self.rate_limit_per_minute:
            self.rate_buckets[client_ip] = window
            return False
        window.append(now)
        self.rate_buckets[client_ip] = window
        return True


class TraceAPIHandler(BaseHTTPRequestHandler):
    state: TraceServiceState = TraceServiceState()

    def log_message(self, format: str, *args: Any) -> None:
        return

    def _cors_headers(self) -> dict[str, str]:
        origin = self.headers.get("Origin", "")
        if origin in self.state.allowed_origins:
            return {"Access-Control-Allow-Origin": origin, "Vary": "Origin"}
        return {}

    def _send_json(self, payload: dict[str, Any], status: int = 200, req_id: str | None = None) -> None:
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        if req_id:
            self.send_header("X-Request-ID", req_id)
        for k, v in self._cors_headers().items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body)

    def _require_role(self, allowed_roles: set[str], req_id: str) -> str | None:
        role = self.state.authenticate(self.headers.get("Authorization"))
        if role is None:
            self._send_json(
                {"status": "error", "error_code": "unauthorized", "message": "Authentication required", "request_id": req_id},
                status=401,
                req_id=req_id,
            )
            return None
        if role not in allowed_roles:
            self._send_json(
                {"status": "error", "error_code": "forbidden", "message": f"Role '{role}' lacks permission", "request_id": req_id},
                status=403,
                req_id=req_id,
            )
            return None
        return role

    def do_GET(self) -> None:
        req_id = str(uuid.uuid4())
        if self.path in ("/", "/dashboard"):
            dash_path = Path("dashboard/index.html")
            if dash_path.is_file():
                html = dash_path.read_bytes()
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(html)))
                self.send_header("X-Request-ID", req_id)
                self.end_headers()
                self.wfile.write(html)
                return

        if self.path == "/health":
            self._send_json(
                {"status": "ok", "service": "chainguard-trace", "version": CODE_VERSION, "non_claims": STANDING_NON_CLAIMS},
                status=200,
                req_id=req_id,
            )
            return

        if not self.state.check_rate_limit(self.client_address[0]):
            self._send_json({"status": "error", "error_code": "rate_limited", "request_id": req_id}, status=429, req_id=req_id)
            return

        if self._require_role({"viewer", "analyst", "admin"}, req_id) is None:
            return

        if self.path == "/v1/models":
            self._send_json(
                {"code_version": CODE_VERSION, "supported_chains": ["BTC"], "models": []},
                status=200,
                req_id=req_id,
            )
            return

        if self.path == "/v1/heuristics":
            self._send_json(
                {
                    "heuristics": [
                        {"name": "coinjoin_heuristic", "validation_status": "unvalidated"},
                        {"name": "monotonic_peel_chain", "validation_status": "unvalidated"},
                        {"name": "fanout_ge_10", "validation_status": "validated_low_precision"},
                    ]
                },
                status=200,
                req_id=req_id,
            )
            return

        if self.path.startswith("/v1/evidence/"):
            case_id = self.path.removeprefix("/v1/evidence/")
            ev = self.state.cases.get(case_id)
            if ev is None:
                self._send_json({"status": "error", "error_code": "not_found", "request_id": req_id}, status=404, req_id=req_id)
                return
            self._send_json({"evidence": ev.to_dict()}, status=200, req_id=req_id)
            return

        self._send_json({"status": "error", "error_code": "not_found", "request_id": req_id}, status=404, req_id=req_id)

    def do_POST(self) -> None:
        req_id = str(uuid.uuid4())
        if not self.state.check_rate_limit(self.client_address[0]):
            self._send_json({"status": "error", "error_code": "rate_limited", "request_id": req_id}, status=429, req_id=req_id)
            return

        if self._require_role({"analyst", "admin"}, req_id) is None:
            return

        length = int(self.headers.get("Content-Length", "0"))
        if length <= 0 or length > self.state.max_request_bytes:
            self._send_json({"status": "error", "error_code": "payload_too_large_or_empty", "request_id": req_id}, status=413, req_id=req_id)
            return

        try:
            payload = json.loads(self.rfile.read(length).decode("utf-8"))
        except (json.JSONDecodeError, UnicodeDecodeError):
            self._send_json({"status": "error", "error_code": "invalid_json", "request_id": req_id}, status=400, req_id=req_id)
            return

        if self.path == "/v1/score":
            chain = str(payload.get("blockchain", "BTC")).upper()
            if chain != "BTC":
                self._send_json(
                    {"status": "error", "error_code": "unsupported_chain", "message": "Only BTC is validated.", "request_id": req_id},
                    status=422,
                    req_id=req_id,
                )
                return

            subject_type = str(payload.get("subject_type", "transaction"))
            subject_id = str(payload.get("subject_id", ""))
            if subject_type == "address" and not validate_crypto_address(subject_id, "BTC"):
                self._send_json(
                    {"status": "error", "error_code": "invalid_btc_address", "request_id": req_id},
                    status=422,
                    req_id=req_id,
                )
                return

            if "caller_score" in payload:
                self._send_json(
                    {"status": "error", "error_code": "unprovenanced_score_rejected", "message": "Caller-supplied scores without registry provenance are rejected.", "request_id": req_id},
                    status=422,
                    req_id=req_id,
                )
                return

            case_id = str(payload.get("case_id") or f"case-{req_id[:8]}")
            ev = build_evidence_object(
                case_id=case_id,
                subject_type=subject_type,
                subject_id=subject_id or "unspecified",
                code_version=CODE_VERSION,
                split_id="fixed_chronological",
                decision_status="insufficient_evidence",
                calibrated_risk=0.0,
                components=[
                    ComponentOutput("tabular", None, None, "not_evaluated", None, "unavailable", None),
                    ComponentOutput("gnn", None, None, "not_evaluated", None, "unavailable", None),
                ],
                evidence_records=[
                    EvidenceRecord("ev-init", "feature", "No validated artifact loaded in registry; abstaining.", 0.0, "neutral", 0.0, "abstention_policy", [f"api:{subject_id or 'unspecified'}"])
                ],
                heuristic_hits=[
                    HeuristicHit("none", {}, "not_run", "none", "unvalidated")
                ],
                data_quality={"missing_fraction": 1.0, "period_reliability": "unknown"},
                limitations=["no_validated_serving_artifact_loaded"],
            )
            self.state.cases[case_id] = ev
            self._send_json({"evidence": ev.to_dict()}, status=200, req_id=req_id)
            return

        if self.path == "/v1/report":
            case_id = str(payload.get("case_id", ""))
            ev_obj = self.state.cases.get(case_id)
            if ev_obj is None:
                self._send_json({"status": "error", "error_code": "not_found", "request_id": req_id}, status=404, req_id=req_id)
                return
            report = generate_grounded_report(ev_obj, apply_verifier=True)
            self._send_json({"report": report}, status=200, req_id=req_id)
            return

        self._send_json({"status": "error", "error_code": "not_found", "request_id": req_id}, status=404, req_id=req_id)


def create_server(host: str = "127.0.0.1", port: int = 8090, state: TraceServiceState | None = None) -> ThreadingHTTPServer:
    if state is not None:
        TraceAPIHandler.state = state
    return ThreadingHTTPServer((host, port), TraceAPIHandler)


if __name__ == "__main__":
    cfg_path = Path("configs/serving/serving.json")
    cfg = json.loads(cfg_path.read_text()) if cfg_path.is_file() else {}
    srv = create_server(
        host=cfg.get("host", "127.0.0.1"),
        port=int(cfg.get("port", 8090)),
    )
    print(f"[chainguard-trace-api] Listening on {srv.server_address}")
    srv.serve_forever()
