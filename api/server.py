"""Secured, typed ChainGuard-TRACE REST API server (v1)."""

import json
import os
import time
import uuid
from collections import defaultdict
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

import numpy as np
from xgboost import XGBClassifier

from api.artifact_loader import VerifiedArtifactLoader
from src.chainguard_trace import __version__ as CODE_VERSION
from src.chainguard_trace.evidence.builder import build_evidence_object
from src.chainguard_trace.explain.explainer import LocalPerturbationExplainer
from src.chainguard_trace.forensics.runner import (
    get_heuristics_catalog,
    run_heuristics_on_graph,
)
from src.chainguard_trace.reporting.pipeline import generate_grounded_report
from src.chainguard_trace.schema.address import validate_crypto_address
from src.chainguard_trace.schema.evidence import (
    STANDING_NON_CLAIMS,
    ComponentOutput,
    EvidenceObject,
    EvidenceRecord,
    HeuristicHit,
)
from src.chainguard_trace.uncertainty.abstention import AbstentionPolicy

ALLOWED_SCORE_KEYS = frozenset({"case_id", "blockchain", "subject_type", "subject_id"})


class TraceArtifactRuntime:
    """Verified, allowlist-checked runtime for ChainGuard-TRACE champion inference."""

    def __init__(self, allowlist_path: str | Path) -> None:
        allow_p = Path(allowlist_path)
        allow_data = json.loads(allow_p.read_text(encoding="utf-8"))
        loader = VerifiedArtifactLoader(allowlist_path=str(allow_p))
        files = allow_data.get("files", {})

        meta_path = str(files["champion_metadata"])
        xgb_path = str(files["champion_xgb"])

        self.metadata = loader.load_json_verified("champion_metadata", meta_path)
        self.meta_sha256 = loader.verify_file("champion_metadata", meta_path)
        self.xgb_sha256 = loader.verify_file("champion_xgb", xgb_path)

        self.xgb = XGBClassifier()
        self.xgb.load_model(xgb_path)

        prep = self.metadata["preprocessor"]
        self.mean = np.asarray(prep["mean"], dtype=np.float32)
        self.std = np.where(np.asarray(prep["std"], dtype=np.float32) == 0.0, 1.0, np.asarray(prep["std"], dtype=np.float32))
        self.feature_cols: list[str] = list(self.metadata["feature_cols"])

        platt = self.metadata["platt_calibrator"]
        self.platt_coef = float(platt["coef"])
        self.platt_intercept = float(platt["intercept"])

        policy_cfg = self.metadata["policy"]
        self.policy = AbstentionPolicy(**policy_cfg["abstention"])

        drift_cfg = self.metadata["drift_detector"]
        self.drift_threshold = float(drift_cfg["threshold"])
        self.drift_mean = np.asarray(drift_cfg["train_mean"], dtype=np.float32)
        self.drift_std = np.asarray(drift_cfg["train_std"], dtype=np.float32)

        sdrift_cfg = self.metadata.get("score_drift_detector", {})
        self.score_psi_threshold = float(sdrift_cfg.get("psi_threshold", 0.25))
        self.score_bin_edges = np.asarray(sdrift_cfg.get("bin_edges", []), dtype=float)
        self.score_ref_dist = np.asarray(sdrift_cfg.get("ref_dist", []), dtype=float)

        self.tx_to_idx: dict[int, int] = {}
        self.time_steps: np.ndarray | None = None
        self.X_raw: np.ndarray | None = None
        idx_path = files.get("feature_index")
        if idx_path and Path(idx_path).is_file():
            npz = np.load(idx_path)
            tx_ids = npz["tx_ids"]
            self.time_steps = npz["time_steps"]
            self.X_raw = npz["X_raw"]
            self.tx_to_idx = {int(tx): i for i, tx in enumerate(tx_ids)}

    def _calibrate(self, raw_prob: np.ndarray) -> np.ndarray:
        p = np.clip(np.asarray(raw_prob, dtype=float), 1e-6, 1.0 - 1e-6)
        logits = np.log(p / (1.0 - p))
        z = np.clip(self.platt_coef * logits + self.platt_intercept, -30.0, 30.0)
        return np.clip(1.0 / (1.0 + np.exp(-z)), 0.0, 1.0)

    def _predict_scaled(self, X_scaled: np.ndarray) -> np.ndarray:
        return self._calibrate(self.xgb.predict_proba(X_scaled)[:, 1])

    def model_summary(self) -> dict[str, Any]:
        return {
            "model_id": self.metadata["model_id"],
            "version": self.metadata["version"],
            "data_source": self.metadata["data_source"],
            "calibration_status": self.metadata["calibration_status"],
            "validation_period": self.metadata["validation_period"],
            "split_id": self.metadata["split_id"],
            "sha256": self.xgb_sha256,
            "indexed_transactions": len(self.tx_to_idx),
        }

    def score_subject(self, case_id: str, subject_type: str, subject_id: str) -> EvidenceObject:
        tx_int: int | None = None
        try:
            tx_int = int(subject_id)
        except ValueError:
            tx_int = None

        if tx_int is None or tx_int not in self.tx_to_idx or self.X_raw is None or self.time_steps is None:
            return build_evidence_object(
                case_id=case_id,
                subject_type=subject_type,
                subject_id=subject_id,
                code_version=CODE_VERSION,
                split_id=str(self.metadata["split_id"]),
                decision_status="insufficient_evidence",
                calibrated_risk=0.0,
                components=[
                    ComponentOutput("tabular", self.metadata["model_id"], self.metadata["version"], "not_evaluated", None, "unavailable", self.metadata["data_source"]),
                ],
                evidence_records=[
                    EvidenceRecord("ev-lookup", "feature", "Subject ID not found in indexed dataset feature store; abstaining.", 0.0, "neutral", 0.0, "abstention_policy", [f"elliptic:{subject_id}"]),
                ],
                heuristic_hits=[],
                data_quality={"missing_fraction": 1.0, "period_reliability": "unknown"},
                limitations=["subject_not_in_feature_store", "no_live_chain_ingestion"],
            )

        row_idx = self.tx_to_idx[tx_int]
        x_raw = self.X_raw[row_idx]
        step = int(self.time_steps[row_idx])
        x_scaled = ((x_raw - self.mean) / self.std).astype(np.float32)

        cal_prob = float(self._predict_scaled(x_scaled.reshape(1, -1))[0])

        # Step-level drift check across all indexed transactions at the same time step
        step_mask = self.time_steps == step
        X_step_scaled = ((self.X_raw[step_mask] - self.mean) / self.std).astype(np.float32)
        step_mean = np.nanmean(X_step_scaled, axis=0)
        z_diff = (step_mean - self.drift_mean) / self.drift_std
        drift_score = float(np.sqrt(np.mean(np.square(z_diff))))
        drift_alert = drift_score > self.drift_threshold

        score_psi = 0.0
        score_drift_alert = False
        if len(self.score_bin_edges) > 1 and len(self.score_ref_dist) > 0:
            step_probs = self._predict_scaled(X_step_scaled)
            counts, _ = np.histogram(step_probs, bins=self.score_bin_edges)
            cur = np.maximum(counts / max(len(step_probs), 1), 1e-4)
            score_psi = float(np.sum((cur - self.score_ref_dist) * np.log(cur / self.score_ref_dist)))
            score_drift_alert = score_psi > self.score_psi_threshold

        decision_status = self.policy.decide_one(
            calibrated_prob=cal_prob,
            missing_fraction=0.0,
            component_disagreement=0.0,
            drift_alert=drift_alert or score_drift_alert,
        )

        explainer = LocalPerturbationExplainer(self._predict_scaled)
        attr = explainer.explain_instance(x_scaled)
        top_idx = np.argsort(np.abs(attr))[::-1][:3]
        recs = [
            EvidenceRecord(
                evidence_id=f"ev-{j+1}",
                evidence_type="feature",
                description=f"{self.feature_cols[int(fi)]} attribution",
                value=round(float(attr[int(fi)]), 4),
                direction="increases_risk" if attr[int(fi)] > 0 else "decreases_risk",
                magnitude=round(abs(float(attr[int(fi)])), 4),
                explainer="local_perturbation",
                source_pointers=[f"elliptic:{tx_int}:{self.feature_cols[int(fi)]}"],
            )
            for j, fi in enumerate(top_idx)
        ]

        return build_evidence_object(
            case_id=case_id,
            subject_type=subject_type,
            subject_id=str(tx_int),
            code_version=CODE_VERSION,
            split_id=str(self.metadata["split_id"]),
            decision_status=decision_status,
            calibrated_risk=round(cal_prob, 6),
            components=[
                ComponentOutput(
                    "tabular",
                    self.metadata["model_id"],
                    self.metadata["version"],
                    "evaluated",
                    round(cal_prob, 6),
                    self.metadata["calibration_status"],
                    self.metadata["data_source"],
                ),
                ComponentOutput(
                    "gnn",
                    None,
                    None,
                    "not_evaluated",
                    None,
                    "unavailable",
                    None,
                ),
            ],
            evidence_records=recs,
            heuristic_hits=[
                HeuristicHit("none", {}, "not_run", "none", "unvalidated"),
            ],
            data_quality={
                "missing_fraction": 0.0,
                "time_step": step,
                "drift_score": round(drift_score, 4),
                "drift_alert": drift_alert,
                "score_drift_psi": round(score_psi, 4),
                "score_drift_alert": score_drift_alert,
                "period_reliability": "unreliable" if (drift_alert or score_drift_alert) else "nominal",
            },
            limitations=["dataset_label_uncertainty", "no_live_chain_ingestion"],
        )


class TraceServiceState:
    """In-memory service state for cases, auth tokens/roles, rate limiting, and verified runtime."""

    def __init__(
        self,
        tokens: dict[str, str] | None = None,
        allowed_origins: list[str] | None = None,
        max_request_bytes: int = 65536,
        rate_limit_per_minute: int = 120,
        allowlist_path: str | Path | None = None,
    ) -> None:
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

        self.runtime: TraceArtifactRuntime | None = None
        if allowlist_path is not None:
            self.runtime = TraceArtifactRuntime(allowlist_path)
        else:
            default_allow = Path("artifacts/release/allowlist.json")
            if default_allow.is_file():
                self.runtime = TraceArtifactRuntime(default_allow)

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
    timeout = 10.0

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
                {
                    "status": "ok",
                    "service": "chainguard-trace",
                    "version": CODE_VERSION,
                    "scoring_status": "ready" if self.state.runtime is not None else "no_artifact_loaded",
                    "non_claims": STANDING_NON_CLAIMS,
                },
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
            models = [self.state.runtime.model_summary()] if self.state.runtime is not None else []
            self._send_json(
                {"code_version": CODE_VERSION, "supported_chains": ["BTC"], "models": models},
                status=200,
                req_id=req_id,
            )
            return

        if self.path == "/v1/heuristics":
            self._send_json(
                {"heuristics": get_heuristics_catalog()},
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

        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            self._send_json({"status": "error", "error_code": "invalid_content_length", "request_id": req_id}, status=400, req_id=req_id)
            return

        if length <= 0 or length > self.state.max_request_bytes:
            self._send_json({"status": "error", "error_code": "payload_too_large_or_empty", "request_id": req_id}, status=413, req_id=req_id)
            return

        try:
            payload = json.loads(self.rfile.read(length).decode("utf-8"))
        except (json.JSONDecodeError, UnicodeDecodeError):
            self._send_json({"status": "error", "error_code": "invalid_json", "request_id": req_id}, status=400, req_id=req_id)
            return

        if not isinstance(payload, dict):
            self._send_json({"status": "error", "error_code": "invalid_payload", "request_id": req_id}, status=400, req_id=req_id)
            return

        if self.path == "/v1/score":
            unexpected = sorted(set(payload.keys()) - ALLOWED_SCORE_KEYS)
            if unexpected:
                self._send_json(
                    {
                        "status": "error",
                        "error_code": "unprovenanced_or_unexpected_field",
                        "message": f"Unexpected or unprovenanced fields rejected: {unexpected}",
                        "request_id": req_id,
                    },
                    status=422,
                    req_id=req_id,
                )
                return

            chain = str(payload.get("blockchain", "BTC")).upper()
            if chain != "BTC":
                self._send_json(
                    {"status": "error", "error_code": "unsupported_chain", "message": "Only BTC is validated.", "request_id": req_id},
                    status=422,
                    req_id=req_id,
                )
                return

            subject_type = str(payload.get("subject_type", "transaction"))
            subject_id = str(payload.get("subject_id", "")).strip()
            if subject_type == "address" and not validate_crypto_address(subject_id, "BTC"):
                self._send_json(
                    {"status": "error", "error_code": "invalid_btc_address", "request_id": req_id},
                    status=422,
                    req_id=req_id,
                )
                return

            case_id = str(payload.get("case_id") or f"case-{req_id[:8]}")
            if self.state.runtime is not None:
                ev = self.state.runtime.score_subject(
                    case_id=case_id,
                    subject_type=subject_type,
                    subject_id=subject_id or "unspecified",
                )
            else:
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

        if self.path == "/v1/heuristics":
            try:
                res = run_heuristics_on_graph(payload)
            except (ValueError, TypeError) as exc:
                self._send_json(
                    {"status": "error", "error_code": "invalid_graph", "message": str(exc), "request_id": req_id},
                    status=422,
                    req_id=req_id,
                )
                return
            self._send_json(res, status=200, req_id=req_id)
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
    srv = ThreadingHTTPServer((host, port), TraceAPIHandler)
    srv.request_queue_size = 64
    return srv


if __name__ == "__main__":
    cfg_path = Path("configs/serving/serving.json")
    cfg = json.loads(cfg_path.read_text()) if cfg_path.is_file() else {}
    srv = create_server(
        host=cfg.get("host", "127.0.0.1"),
        port=int(cfg.get("port", 8090)),
    )
    print(f"[chainguard-trace-api] Listening on {srv.server_address}")
    srv.serve_forever()
