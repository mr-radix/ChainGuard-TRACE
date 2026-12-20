"""Secured, typed ChainGuard-TRACE REST API server (v1)."""

import fnmatch
import hashlib
import ipaddress
import json
import os
import threading
import time
import uuid
from collections import defaultdict
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import TYPE_CHECKING, Any

import numpy as np

if TYPE_CHECKING:
    from src.chainguard_trace.models.graph.gnn import ConfigurableGNN

from api.artifact_loader import VerifiedArtifactLoader
from api.routes_public import handle_public_get, handle_public_post
from api.validation import parse_json_strict, validate_route_payload
from src.chainguard_trace import __version__ as CODE_VERSION
from src.chainguard_trace.evidence.builder import build_evidence_object
from src.chainguard_trace.explain.explainer import LocalPerturbationExplainer
from src.chainguard_trace.forensics.runner import (
    get_heuristics_catalog,
    run_heuristics_on_graph,
)
from src.chainguard_trace.live.provider import EsploraProvider, is_valid_btc_txid
from src.chainguard_trace.live.public_lists import PublicSourceRegistry
from src.chainguard_trace.reporting.pipeline import generate_grounded_report
from src.chainguard_trace.schema.address import validate_crypto_address
from src.chainguard_trace.schema.evidence import (
    STANDING_NON_CLAIMS,
    ComponentOutput,
    EvidenceObject,
    EvidenceRecord,
    HeuristicHit,
)
from src.chainguard_trace.storage.db import TraceStore
from src.chainguard_trace.uncertainty.abstention import AbstentionPolicy

ALLOWED_SCORE_KEYS = frozenset({"case_id", "blockchain", "subject_type", "subject_id"})


class TraceArtifactRuntime:
    """Verified, allowlist-checked runtime for ChainGuard-TRACE champion inference."""

    def __init__(self, allowlist_path: str | Path) -> None:
        from xgboost import XGBClassifier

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

        # Optional SHA-256 verified inductive GraphSAGE (lower-performing comparison)
        self.graphsage: "ConfigurableGNN | None" = None
        self.gs_meta: dict[str, Any] | None = None
        self.gs_mean: np.ndarray | None = None
        self.gs_std: np.ndarray | None = None
        gs_w_path = files.get("graphsage_weights")
        gs_m_path = files.get("graphsage_metadata")
        if gs_w_path and gs_m_path and Path(gs_w_path).is_file() and Path(gs_m_path).is_file():
            from src.chainguard_trace.models.graph.gnn import ConfigurableGNN

            self.gs_meta = loader.load_json_verified("graphsage_metadata", str(gs_m_path))
            state_dict = loader.load_torch_weights_only("graphsage_weights", str(gs_w_path))
            gs_model = ConfigurableGNN(
                in_features=len(self.gs_meta["feature_cols"]),
                hidden_dim=int(self.gs_meta["hidden_dim"]),
                num_layers=int(self.gs_meta["num_layers"]),
                arch="graphsage",
            )
            gs_model.load_state_dict(state_dict)
            gs_model.eval()
            self.graphsage = gs_model
            gs_prep = self.gs_meta["preprocessor"]
            self.gs_mean = np.asarray(gs_prep["mean"], dtype=np.float32)
            self.gs_std = np.where(np.asarray(gs_prep["std"], dtype=np.float32) == 0.0, 1.0, np.asarray(gs_prep["std"], dtype=np.float32))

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

    def score_feature_rows(self, rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """Score caller-supplied rows in the benchmark feature schema with OOD abstention."""
        if not rows or len(rows) > 50:
            raise ValueError("Row batch must contain between 1 and 50 rows.")
        results: list[dict[str, Any]] = []
        ood_cutoff = max(self.drift_threshold * 1.5, 2.5)
        allowed_row_keys = frozenset(self.feature_cols) | {"row_id", "txId"}
        for idx, row in enumerate(rows):
            if not isinstance(row, dict):
                raise TypeError(f"Row {idx} must be an object.")
            unexpected_row = sorted(set(row.keys()) - allowed_row_keys)
            if unexpected_row:
                safe_bad = [str(k)[:32] for k in unexpected_row[:5]]
                raise ValueError(f"Row {idx} contains unexpected or forbidden keys: {safe_bad}")
            vec = np.empty(len(self.feature_cols), dtype=np.float32)
            missing = 0
            for ci, col in enumerate(self.feature_cols):
                val = row.get(col)
                if val is None or val == "":
                    vec[ci] = np.nan
                    missing += 1
                else:
                    fval = float(val)
                    if not np.isfinite(fval):
                        raise ValueError(f"Row {idx} feature '{col}' must be finite.")
                    vec[ci] = fval
            missing_frac = missing / max(len(self.feature_cols), 1)
            x_scaled = ((vec - self.mean) / self.std).astype(np.float32)
            finite_mask = np.isfinite(x_scaled)
            if finite_mask.any():
                z_diff = (np.nan_to_num(x_scaled, nan=0.0) - self.drift_mean) / np.where(self.drift_std == 0, 1.0, self.drift_std)
                ood_dist = float(np.sqrt(np.mean(np.square(z_diff))))
            else:
                ood_dist = float("inf")
            is_ood = not np.isfinite(ood_dist) or ood_dist > ood_cutoff
            cal_prob = float(self._predict_scaled(x_scaled.reshape(1, -1))[0])
            if is_ood or missing_frac > self.policy.max_missing_fraction:
                status = "insufficient_evidence"
                reason = "ood_abstain" if is_ood else "missing_features_abstain"
            else:
                status = self.policy.decide_one(
                    calibrated_prob=cal_prob,
                    missing_fraction=missing_frac,
                    component_disagreement=0.0,
                    drift_alert=False,
                )
                reason = "confidence_band" if status == "insufficient_evidence" else "threshold_passed"
            results.append({
                "row_index": idx,
                "decision_status": status,
                "abstention_reason": reason,
                "calibrated_risk": round(cal_prob, 6),
                "ood_distance": round(ood_dist, 4) if np.isfinite(ood_dist) else None,
                "missing_fraction": round(missing_frac, 4),
                "model_id": self.metadata["model_id"],
                "version": self.metadata["version"],
                "banner": "Scored in the benchmark feature space; not a statement about any real-world entity.",
            })
        return results

    def browse_transactions(self, step: int | None = None, limit: int = 25) -> list[dict[str, Any]]:
        """Return capped txId + time_step index entries (no raw features per Decision D-28)."""
        if self.time_steps is None or not self.tx_to_idx:
            return []
        cap = min(max(limit, 1), 25)
        out: list[dict[str, Any]] = []
        for tx_id, idx in self.tx_to_idx.items():
            st = int(self.time_steps[idx])
            if step is not None and st != step:
                continue
            out.append({"tx_id": str(tx_id), "time_step": st})
            if len(out) >= cap:
                break
        return out

    def get_subgraph(self, tx_id: str, max_nodes: int = 25) -> dict[str, Any]:
        """Return capped 1-hop neighborhood around tx_id (no raw feature vectors)."""
        try:
            tx_int = int(tx_id)
        except ValueError as exc:
            raise ValueError("Invalid Elliptic txId.") from exc
        if tx_int not in self.tx_to_idx:
            raise KeyError(f"txId {tx_id} not found in benchmark index.")
        edge_path = Path("Dataset/Elliptic/elliptic_txs_edgelist.csv")
        edges: list[dict[str, str]] = []
        nodes: set[str] = {str(tx_int)}
        if edge_path.is_file():
            with edge_path.open("r", encoding="utf-8") as f:
                next(f, None)
                for line in f:
                    parts = line.strip().split(",")
                    if len(parts) != 2:
                        continue
                    u, v = parts[0], parts[1]
                    if u == str(tx_int) or v == str(tx_int):
                        edges.append({"source": u, "target": v})
                        nodes.add(u)
                        nodes.add(v)
                        if len(nodes) >= max_nodes:
                            break
        return {
            "center_tx_id": str(tx_int),
            "time_step": int(self.time_steps[self.tx_to_idx[tx_int]]) if self.time_steps is not None else None,
            "nodes": [{"id": n} for n in sorted(nodes)],
            "edges": edges,
            "capped": len(nodes) >= max_nodes,
        }

    def score_graph_upload(self, nodes: list[dict[str, Any]], edges: list[dict[str, Any]]) -> dict[str, Any]:
        """Run inductive GraphSAGE on a caller-supplied graph with caps and graph-level OOD checks."""
        import torch

        from src.chainguard_trace.models.graph.gnn import prepare_edge_direction

        if self.graphsage is None or self.gs_meta is None or self.gs_mean is None or self.gs_std is None:
            raise RuntimeError("Audited GraphSAGE artifact is not loaded.")
        if not nodes or len(nodes) > 100:
            raise ValueError("Graph must contain between 1 and 100 nodes.")
        if len(edges) > 300:
            raise ValueError("Graph edge count exceeds cap of 300.")

        feat_cols: list[str] = list(self.gs_meta["feature_cols"])
        node_ids: list[str] = []
        id_to_idx: dict[str, int] = {}
        X_mat = np.zeros((len(nodes), len(feat_cols)), dtype=np.float32)

        for i, n in enumerate(nodes):
            if not isinstance(n, dict) or not str(n.get("id", "")).strip():
                raise ValueError(f"Node at index {i} missing non-empty 'id'.")
            nid = str(n["id"]).strip()
            if nid in id_to_idx:
                raise ValueError(f"Duplicate node id '{nid}'.")
            feats = n.get("features", n)
            if not isinstance(feats, dict):
                raise TypeError(f"Node '{nid}' features must be an object.")
            forbidden = {"score", "risk", "calibrated_risk", "label", "decision"} & set(feats.keys())
            if forbidden:
                raise ValueError(f"Node '{nid}' contains forbidden keys: {sorted(forbidden)}")
            for ci, col in enumerate(feat_cols):
                val = feats.get(col, 0.0)
                fval = float(0.0 if val is None or val == "" else val)
                if not np.isfinite(fval):
                    raise ValueError(f"Node '{nid}' feature '{col}' must be finite.")
                X_mat[i, ci] = fval
            id_to_idx[nid] = i
            node_ids.append(nid)

        src_idx: list[int] = []
        dst_idx: list[int] = []
        for ei, e in enumerate(edges):
            if not isinstance(e, dict):
                raise TypeError(f"Edge at index {ei} must be an object.")
            u = str(e.get("source", "")).strip()
            v = str(e.get("target", "")).strip()
            if u not in id_to_idx or v not in id_to_idx:
                raise ValueError(f"Edge at index {ei} references unknown node '{u}' or '{v}'.")
            src_idx.append(id_to_idx[u])
            dst_idx.append(id_to_idx[v])

        X_scaled = ((X_mat - self.gs_mean) / self.gs_std).astype(np.float32)
        x_t = torch.from_numpy(X_scaled)
        raw_ei = (
            torch.tensor([src_idx, dst_idx], dtype=torch.long)
            if src_idx
            else torch.empty((2, 0), dtype=torch.long)
        )
        bi_ei = prepare_edge_direction(raw_ei, str(self.gs_meta.get("edge_direction", "both")))

        with torch.no_grad():
            raw_probs = torch.sigmoid(self.graphsage(x_t, bi_ei)).cpu().numpy()

        platt = self.gs_meta["platt_calibrator"]
        p = np.clip(raw_probs.astype(float), 1e-6, 1.0 - 1e-6)
        logits = np.log(p / (1.0 - p))
        z = np.clip(float(platt["coef"]) * logits + float(platt["intercept"]), -30.0, 30.0)
        cal_probs = np.clip(1.0 / (1.0 + np.exp(-z)), 0.0, 1.0)

        mean_feat_dist = float(np.mean(np.abs(X_scaled)))
        avg_deg = (2.0 * len(edges)) / max(len(nodes), 1)
        train_deg = float(self.gs_meta["graph_stats"]["train_mean_degree"])
        graph_ood = mean_feat_dist > 3.5 or avg_deg > max(train_deg * 8.0, 20.0)

        node_results = []
        for i, nid in enumerate(node_ids):
            cp = float(cal_probs[i])
            if graph_ood:
                status = "insufficient_evidence"
                reason = "graph_ood_abstain"
            else:
                status = self.policy.decide_one(calibrated_prob=cp, missing_fraction=0.0, component_disagreement=0.0, drift_alert=False)
                reason = "confidence_band" if status == "insufficient_evidence" else "threshold_passed"
            node_results.append({
                "node_id": nid,
                "decision_status": status,
                "abstention_reason": reason,
                "calibrated_score": round(cp, 6),
                "raw_score": round(float(raw_probs[i]), 6),
            })

        return {
            "model_id": self.gs_meta["model_id"],
            "version": self.gs_meta["version"],
            "role": "lower_performing_comparison",
            "edge_direction": self.gs_meta.get("edge_direction", "both"),
            "label": "Graph supplied by you; scores depend on the neighbors you provide. Lower-performing comparison model (H1 negative).",
            "graph_checks": {
                "node_count": len(nodes),
                "edge_count": len(edges),
                "mean_degree": round(avg_deg, 3),
                "mean_feature_z": round(mean_feat_dist, 4),
                "graph_ood_triggered": graph_ood,
            },
            "nodes": node_results,
        }


class TraceServiceState:
    """In-memory service state for cases, auth tokens/roles, rate limiting, and verified runtime."""

    def __init__(
        self,
        tokens: dict[str, str] | None = None,
        allowed_origins: list[str] | None = None,
        max_request_bytes: int = 65536,
        rate_limit_per_minute: int = 120,
        allowlist_path: str | Path | None = None,
        provider: EsploraProvider | None = None,
        db_path: str | Path | None = None,
        defer_runtime: bool = False,
    ) -> None:
        if tokens is not None:
            self.tokens = dict(tokens)
        else:
            env_tok = os.environ.get("CHAINGUARD_TRACE_API_TOKEN", "")
            self.tokens = {env_tok: "admin"} if env_tok else {}
        default_origins = ["http://localhost:8090", "http://127.0.0.1:8090", "http://localhost:5173"]
        raw_origins = allowed_origins if allowed_origins is not None else default_origins
        extra_origins = [
            o.strip().rstrip("/")
            for o in os.environ.get("CHAINGUARD_CORS_ORIGINS", "").split(",")
            if o.strip()
        ]
        self.allowed_origins = {o.strip().rstrip("/") for o in raw_origins if o.strip()} | set(extra_origins)
        self.max_request_bytes = max_request_bytes
        self.rate_limit_per_minute = rate_limit_per_minute
        self.cases: dict[str, EvidenceObject] = {}
        self.case_owners: dict[str, str] = {}
        self.rate_buckets: dict[str, list[float]] = defaultdict(list)
        self.trusted_proxies: set[str] = {
            p.strip()
            for p in os.environ.get("CHAINGUARD_TRUSTED_PROXIES", "127.0.0.1,::1").split(",")
            if p.strip()
        }
        self.trust_private_proxies: bool = os.environ.get("CHAINGUARD_TRUST_PRIVATE_PROXIES", "0") == "1"
        self.provider: EsploraProvider | None = provider if provider is not None else EsploraProvider.from_env()
        self.public_lists = PublicSourceRegistry()
        self.store = TraceStore(db_path or os.environ.get("CHAINGUARD_DB_PATH", ":memory:"))

        self._allowlist_path = allowlist_path
        self._runtime_lock = threading.Lock()
        self._runtime_event = threading.Event()
        self._runtime_loading = False
        self.runtime: TraceArtifactRuntime | None = None
        if not defer_runtime:
            self.load_runtime()

    def is_runtime_loading(self) -> bool:
        return self._runtime_loading and not self._runtime_event.is_set()

    def load_runtime(self) -> None:
        with self._runtime_lock:
            if self._runtime_event.is_set():
                return
            self._runtime_loading = True
            try:
                if self._allowlist_path is not None:
                    self.runtime = TraceArtifactRuntime(self._allowlist_path)
                else:
                    default_allow = Path("artifacts/release/allowlist.json")
                    if default_allow.is_file():
                        self.runtime = TraceArtifactRuntime(default_allow)
            finally:
                self._runtime_loading = False
                self._runtime_event.set()

    def ensure_runtime(self, timeout: float = 60.0) -> TraceArtifactRuntime | None:
        if self.runtime is not None:
            return self.runtime
        if self._runtime_loading:
            self._runtime_event.wait(timeout=timeout)
        return self.runtime

    def authenticate(self, auth_header: str | None) -> str | None:
        if not auth_header or not auth_header.startswith("Bearer "):
            return None
        token = auth_header.removeprefix("Bearer ").strip()
        if token in self.tokens:
            return self.tokens[token]
        if token.startswith("cg_"):
            return self.store.authenticate_api_key(token)
        sess = self.store.get_session_user(token)
        return str(sess["role"]) if sess else None

    def current_user(self, auth_header: str | None) -> dict[str, Any] | None:
        if not auth_header or not auth_header.startswith("Bearer "):
            return None
        token = auth_header.removeprefix("Bearer ").strip()
        return self.store.get_session_user(token)

    def principal_id(self, auth_header: str | None) -> str | None:
        if not auth_header or not auth_header.startswith("Bearer "):
            return None
        token = auth_header.removeprefix("Bearer ").strip()
        user = self.store.get_session_user(token)
        if user is not None:
            return f"user:{user['id']}"
        if self.authenticate(auth_header) is not None:
            digest = hashlib.sha256(token.encode("utf-8")).hexdigest()[:16]
            return f"token:{digest}"
        return None

    def is_origin_allowed(self, origin: str) -> bool:
        normalized = origin.strip().rstrip("/")
        if not normalized:
            return False
        if "*" in self.allowed_origins or normalized in self.allowed_origins:
            return True
        org_scheme, org_sep, org_host = normalized.partition("://")
        for pat in self.allowed_origins:
            if "*" not in pat:
                continue
            pat_scheme, pat_sep, pat_host = pat.partition("://")
            if pat_sep and org_sep and pat_scheme == org_scheme and fnmatch.fnmatchcase(org_host, pat_host):
                return True
        return False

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
    state: TraceServiceState = TraceServiceState(defer_runtime=True)
    timeout = 10.0

    def log_message(self, format: str, *args: Any) -> None:
        return

    def _cors_headers(self) -> dict[str, str]:
        req_path = self.path.split("?", 1)[0]
        origin = self.headers.get("Origin", "").strip().rstrip("/")
        if origin and self.state.is_origin_allowed(origin):
            return {"Access-Control-Allow-Origin": origin, "Vary": "Origin"}
        if req_path == "/health":
            return {"Access-Control-Allow-Origin": "*"}
        return {}

    def do_OPTIONS(self) -> None:
        self.send_response(204)
        self.send_header("Content-Length", "0")
        cors = self._cors_headers()
        if cors:
            for k, v in cors.items():
                self.send_header(k, v)
            self.send_header("Access-Control-Allow-Methods", "GET, HEAD, POST, OPTIONS")
            self.send_header("Access-Control-Allow-Headers", "Content-Type, Authorization")
            self.send_header("Access-Control-Max-Age", "600")
        self.end_headers()

    def do_HEAD(self) -> None:
        req_path = self.path.split("?", 1)[0]
        if req_path == "/health":
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", "0")
            for k, v in self._cors_headers().items():
                self.send_header(k, v)
            self.end_headers()
            return
        self.send_response(404)
        self.send_header("Content-Length", "0")
        self.end_headers()

    def _send_json(self, payload: dict[str, Any], status: int = 200, req_id: str | None = None) -> None:
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Content-Security-Policy", "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; object-src 'none'; frame-ancestors 'none'")
        if req_id:
            self.send_header("X-Request-ID", req_id)
        for k, v in self._cors_headers().items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body)

    def _client_ip(self) -> str:
        peer_ip = self.client_address[0]
        is_trusted = peer_ip in self.state.trusted_proxies
        if not is_trusted and self.state.trust_private_proxies:
            try:
                is_trusted = ipaddress.ip_address(peer_ip).is_private
            except ValueError:
                is_trusted = False
        if is_trusted:
            xff = self.headers.get("X-Forwarded-For", "")
            if xff:
                candidate = xff.split(",")[0].strip()
                try:
                    ipaddress.ip_address(candidate)
                    return candidate
                except ValueError:
                    pass
            xri = self.headers.get("X-Real-IP", "").strip()
            if xri:
                try:
                    ipaddress.ip_address(xri)
                    return xri
                except ValueError:
                    pass
        return peer_ip

    def _can_access_case(self, case_id: str, role: str, req_id: str, read_only: bool = False) -> bool:
        owner = self.state.case_owners.get(case_id)
        if owner is None or role == "admin" or (read_only and role == "viewer"):
            return True
        principal = self.state.principal_id(self.headers.get("Authorization"))
        if principal is not None and principal == owner:
            return True
        self._send_json(
            {"status": "error", "error_code": "forbidden", "message": "Case belongs to another principal", "request_id": req_id},
            status=403,
            req_id=req_id,
        )
        return False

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
        req_path = self.path.split("?", 1)[0]
        spa_routes = ("/", "/dashboard", "/docs", "/playground", "/paper", "/evidence", "/legal")
        if (
            req_path in spa_routes
            or req_path in ("/robots.txt", "/sitemap.xml", "/social-card.svg")
            or req_path.startswith(("/assets/", "/downloads/", "/paper-figures/"))
        ):
            dist_root = Path("web/dist").resolve()
            rel = "index.html" if req_path in spa_routes else req_path.lstrip("/")
            candidate = (dist_root / rel).resolve()
            if candidate.is_relative_to(dist_root) and candidate.is_file():
                ctype = (
                    "text/html; charset=utf-8" if candidate.suffix == ".html"
                    else "application/javascript; charset=utf-8" if candidate.suffix == ".js"
                    else "text/css; charset=utf-8" if candidate.suffix == ".css"
                    else "image/svg+xml" if candidate.suffix == ".svg"
                    else "image/png" if candidate.suffix == ".png"
                    else "application/xml" if candidate.suffix == ".xml"
                    else "application/pdf" if candidate.suffix == ".pdf"
                    else "text/markdown; charset=utf-8" if candidate.suffix == ".md"
                    else "text/plain; charset=utf-8"
                )
                body = candidate.read_bytes()
                self.send_response(200)
                self.send_header("Content-Type", ctype)
                self.send_header("Content-Length", str(len(body)))
                self.send_header("X-Content-Type-Options", "nosniff")
                self.send_header("X-Frame-Options", "DENY")
                self.send_header("X-Request-ID", req_id)
                self.end_headers()
                self.wfile.write(body)
                return
            dash_path = Path("dashboard/index.html")
            if req_path in ("/", "/dashboard") and dash_path.is_file():
                html = dash_path.read_bytes()
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(html)))
                self.send_header("X-Request-ID", req_id)
                self.end_headers()
                self.wfile.write(html)
                return

        if req_path == "/health":
            self._send_json(
                {
                    "status": "ok",
                    "service": "chainguard-trace",
                    "version": CODE_VERSION,
                    "scoring_status": (
                        "ready"
                        if self.state.runtime is not None
                        else "loading"
                        if self.state.is_runtime_loading()
                        else "no_artifact_loaded"
                    ),
                    "non_claims": STANDING_NON_CLAIMS,
                },
                status=200,
                req_id=req_id,
            )
            return

        if not self.state.check_rate_limit(self._client_ip()):
            self._send_json({"status": "error", "error_code": "rate_limited", "request_id": req_id}, status=429, req_id=req_id)
            return

        if handle_public_get(self, req_id):
            return

        if self.path.startswith("/v1/account/"):
            user = self.state.current_user(self.headers.get("Authorization"))
            if user is None:
                self._send_json({"status": "error", "error_code": "unauthorized", "request_id": req_id}, status=401, req_id=req_id)
                return
            if self.path == "/v1/account/me":
                self._send_json({"user": user}, status=200, req_id=req_id)
                return
            if self.path == "/v1/account/sessions":
                self._send_json({"sessions": self.state.store.list_saved_sessions(user["id"])}, status=200, req_id=req_id)
                return
            if self.path == "/v1/account/api-keys":
                self._send_json({"api_keys": self.state.store.list_api_keys(user["id"])}, status=200, req_id=req_id)
                return
            if self.path == "/v1/account/export":
                self._send_json(self.state.store.export_user_data(user["id"]), status=200, req_id=req_id)
                return
            self._send_json({"status": "error", "error_code": "not_found", "request_id": req_id}, status=404, req_id=req_id)
            return

        if self._require_role({"viewer", "analyst", "admin"}, req_id) is None:
            return

        if self.path == "/v1/models":
            models = [self.state.runtime.model_summary()] if self.state.runtime is not None else []
            if self.state.runtime is not None and self.state.runtime.gs_meta is not None:
                models.append({
                    "model_id": self.state.runtime.gs_meta["model_id"],
                    "version": self.state.runtime.gs_meta["version"],
                    "role": "lower_performing_comparison",
                    "data_source": self.state.runtime.gs_meta["data_source"],
                    "calibration_status": self.state.runtime.gs_meta["calibration_status"],
                })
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

        if self.path == "/v1/lab/comparison":
            claims_path = Path("web/src/generated/claimsData.json")
            data = json.loads(claims_path.read_text(encoding="utf-8")) if claims_path.is_file() else {}
            self._send_json(data, status=200, req_id=req_id)
            return

        if self.path == "/v1/score/rows/template":
            cols = self.state.runtime.feature_cols if self.state.runtime is not None else [f"Local_feature_{i}" for i in range(1, 94)] + [f"Aggregate_feature_{i}" for i in range(1, 73)]
            self._send_json({"feature_cols": cols, "csv_header": ",".join(cols)}, status=200, req_id=req_id)
            return

        if self.path.startswith("/v1/benchmark/browse"):
            if self.state.runtime is None:
                self._send_json({"items": []}, status=200, req_id=req_id)
                return
            step_val: int | None = None
            if "step=" in self.path:
                try:
                    step_val = int(self.path.split("step=")[1].split("&")[0])
                except ValueError:
                    step_val = None
            self._send_json(
                {"items": self.state.runtime.browse_transactions(step=step_val, limit=25), "annotations_hidden": True},
                status=200,
                req_id=req_id,
            )
            return

        if self.path.startswith("/v1/benchmark/subgraph/"):
            tx_id = self.path.removeprefix("/v1/benchmark/subgraph/").strip()
            if self.state.runtime is None:
                self._send_json({"status": "error", "error_code": "no_runtime", "request_id": req_id}, status=503, req_id=req_id)
                return
            try:
                sub = self.state.runtime.get_subgraph(tx_id)
            except (ValueError, KeyError) as exc:
                self._send_json({"status": "error", "error_code": "not_found", "message": str(exc), "request_id": req_id}, status=404, req_id=req_id)
                return
            self._send_json(sub, status=200, req_id=req_id)
            return

        if self.path == "/v1/live/status":
            prov = self.state.provider.health_summary() if self.state.provider is not None else {"configured": False}
            self._send_json(
                {
                    "provider": prov,
                    "live_model": {
                        "enabled": False,
                        "status": "model_disabled",
                        "message": "Experimental live model: not enabled: no validated model for current chain data",
                    },
                },
                status=200,
                req_id=req_id,
            )
            return

        if self.path == "/v1/public-lists":
            self._send_json({"lists": self.state.public_lists.list_metadata()}, status=200, req_id=req_id)
            return

        if self.path.startswith("/v1/evidence/"):
            case_id = self.path.removeprefix("/v1/evidence/")
            ev = self.state.cases.get(case_id)
            if ev is None:
                self._send_json({"status": "error", "error_code": "not_found", "request_id": req_id}, status=404, req_id=req_id)
                return
            role = self.state.authenticate(self.headers.get("Authorization")) or ""
            if not self._can_access_case(case_id, role, req_id, read_only=True):
                return
            self._send_json({"evidence": ev.to_dict()}, status=200, req_id=req_id)
            return

        self._send_json({"status": "error", "error_code": "not_found", "request_id": req_id}, status=404, req_id=req_id)

    def do_POST(self) -> None:
        req_id = str(uuid.uuid4())
        if not self.state.check_rate_limit(self._client_ip()):
            self._send_json({"status": "error", "error_code": "rate_limited", "request_id": req_id}, status=429, req_id=req_id)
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
            payload = parse_json_strict(self.rfile.read(length))
        except (json.JSONDecodeError, UnicodeDecodeError):
            self._send_json({"status": "error", "error_code": "invalid_json", "request_id": req_id}, status=400, req_id=req_id)
            return
        except (ValueError, TypeError) as exc:
            self._send_json({"status": "error", "error_code": "invalid_payload", "message": str(exc), "request_id": req_id}, status=422, req_id=req_id)
            return

        req_path = self.path.split("?", 1)[0]
        val_err = validate_route_payload(req_path, payload)
        if val_err is not None:
            self._send_json({"status": "error", "error_code": "unprovenanced_or_unexpected_field", "message": val_err, "request_id": req_id}, status=422, req_id=req_id)
            return

        if handle_public_post(self, payload, req_id, ALLOWED_SCORE_KEYS):
            return

        if self.path.startswith("/v1/account/"):
            user = self.state.current_user(self.headers.get("Authorization"))
            if user is None:
                self._send_json({"status": "error", "error_code": "unauthorized", "request_id": req_id}, status=401, req_id=req_id)
                return
            if self.path == "/v1/account/sessions":
                item = self.state.store.save_session_item(
                    user["id"],
                    title=str(payload.get("title", "Saved session")),
                    tool=str(payload.get("tool", "unknown")),
                    result=dict(payload.get("result", {})),
                )
                self._send_json({"saved": item}, status=201, req_id=req_id)
                return
            if self.path == "/v1/account/sessions/delete":
                item_id = payload.get("id")
                deleted = self.state.store.delete_saved_session(user["id"], int(item_id) if item_id is not None else None)
                self._send_json({"deleted_count": deleted}, status=200, req_id=req_id)
                return
            if self.path == "/v1/account/api-keys":
                key = self.state.store.create_api_key(user["id"], scope=str(user["role"]))
                self._send_json({"api_key": key}, status=201, req_id=req_id)
                return
            if self.path == "/v1/account/api-keys/revoke":
                ok = self.state.store.revoke_api_key(user["id"], int(payload.get("id", -1)))
                self._send_json({"revoked": ok}, status=200, req_id=req_id)
                return
            if self.path == "/v1/account/delete":
                ok = self.state.store.delete_user(user["id"])
                self._send_json({"deleted": ok}, status=200, req_id=req_id)
                return
            self._send_json({"status": "error", "error_code": "not_found", "request_id": req_id}, status=404, req_id=req_id)
            return

        if self._require_role({"analyst", "admin"}, req_id) is None:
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
            role = self.state.authenticate(self.headers.get("Authorization")) or ""
            if case_id in self.state.cases and not self._can_access_case(case_id, role, req_id):
                return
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
            principal = self.state.principal_id(self.headers.get("Authorization"))
            if principal is not None and case_id not in self.state.case_owners:
                self.state.case_owners[case_id] = principal
            self._send_json({"evidence": ev.to_dict()}, status=200, req_id=req_id)
            return

        if self.path == "/v1/score/rows":
            if self.state.runtime is None:
                self._send_json({"status": "error", "error_code": "no_runtime", "request_id": req_id}, status=503, req_id=req_id)
                return
            rows = payload.get("rows")
            if not isinstance(rows, list):
                self._send_json({"status": "error", "error_code": "invalid_payload", "message": "Expected 'rows' list.", "request_id": req_id}, status=422, req_id=req_id)
                return
            try:
                scored = self.state.runtime.score_feature_rows(rows)
            except (ValueError, TypeError) as exc:
                self._send_json({"status": "error", "error_code": "invalid_rows", "message": str(exc), "request_id": req_id}, status=422, req_id=req_id)
                return
            self._send_json({"results": scored}, status=200, req_id=req_id)
            return

        if self.path == "/v1/live/check":
            chain = str(payload.get("blockchain", "BTC")).upper()
            if chain != "BTC":
                self._send_json({"status": "error", "error_code": "unsupported_chain", "message": "Only BTC is validated.", "request_id": req_id}, status=422, req_id=req_id)
                return
            if self.state.provider is None:
                self._send_json({"status": "error", "error_code": "provider_not_configured", "message": "No Esplora provider configured.", "request_id": req_id}, status=503, req_id=req_id)
                return
            subject_type = str(payload.get("subject_type", "address"))
            if subject_type not in {"address", "transaction"}:
                self._send_json(
                    {"status": "error", "error_code": "invalid_subject_type", "message": "subject_type must be 'address' or 'transaction'.", "request_id": req_id},
                    status=422,
                    req_id=req_id,
                )
                return
            subject_id = str(payload.get("subject_id", "")).strip()
            if subject_type == "address" and not validate_crypto_address(subject_id, "BTC"):
                self._send_json({"status": "error", "error_code": "invalid_btc_address", "request_id": req_id}, status=422, req_id=req_id)
                return
            if subject_type == "transaction" and not is_valid_btc_txid(subject_id):
                self._send_json({"status": "error", "error_code": "invalid_btc_txid", "request_id": req_id}, status=422, req_id=req_id)
                return
            try:
                facts = (
                    self.state.provider.fetch_transaction(subject_id)
                    if subject_type == "transaction"
                    else self.state.provider.fetch_address(subject_id)
                )
            except (RuntimeError, ValueError, TypeError, PermissionError) as exc:
                self._send_json({"status": "error", "error_code": "provider_error", "message": str(exc), "request_id": req_id}, status=502, req_id=req_id)
                return
            heuristics_out = (
                run_heuristics_on_graph({"source_node": subject_id[:12] if subject_type == "transaction" else subject_id, "edges": facts["edges"]})
                if facts.get("edges")
                else {"detectors": []}
            )
            public_matches = self.state.public_lists.exact_match(subject_id)
            self._send_json(
                {
                    "subject_type": subject_type,
                    "subject_id": subject_id,
                    "decision_status": "pattern_only",
                    "live_model": {
                        "enabled": False,
                        "status": "model_disabled",
                        "message": "Experimental live model: not enabled: no validated model for current chain data",
                    },
                    "on_chain_facts": facts,
                    "pattern_statuses": heuristics_out.get("detectors", []),
                    "public_source_matches": public_matches,
                    "non_claims": STANDING_NON_CLAIMS,
                },
                status=200,
                req_id=req_id,
            )
            return

        if self.path == "/v1/admin/public-lists":
            if self._require_role({"admin"}, req_id) is None:
                return
            try:
                meta = self.state.public_lists.import_list(payload)
            except (ValueError, TypeError) as exc:
                self._send_json({"status": "error", "error_code": "invalid_public_list", "message": str(exc), "request_id": req_id}, status=422, req_id=req_id)
                return
            self._send_json({"imported": meta}, status=200, req_id=req_id)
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
            role = self.state.authenticate(self.headers.get("Authorization")) or ""
            if not self._can_access_case(case_id, role, req_id, read_only=True):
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
    from src.chainguard_trace.ops.launch_guards import enforce_launch_guards

    enforce_launch_guards()
    cfg_path = Path("configs/serving/serving.json")
    cfg = json.loads(cfg_path.read_text()) if cfg_path.is_file() else {}
    host = os.environ.get("CHAINGUARD_HOST") or os.environ.get("HOST") or cfg.get("host", "127.0.0.1")
    port = int(os.environ.get("PORT") or os.environ.get("CHAINGUARD_PORT") or cfg.get("port", 8090))
    srv = create_server(host=host, port=port)
    print(f"[chainguard-trace-api] Listening on {srv.server_address}")
    print(f"[chainguard-trace-api] CORS origins: {sorted(TraceAPIHandler.state.allowed_origins)}")
    threading.Thread(target=TraceAPIHandler.state.load_runtime, daemon=True).start()
    srv.serve_forever()
