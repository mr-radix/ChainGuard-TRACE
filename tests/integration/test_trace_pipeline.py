"""End-to-end integration test for ChainGuard-TRACE pipeline on a tiny fixture."""

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression

from src.chainguard_trace.audit.data_audit import audit_elliptic_dataset
from src.chainguard_trace.calibration.calibrators import PlattCalibrator
from src.chainguard_trace.evaluation.metrics import compute_full_metrics
from src.chainguard_trace.ingestion.elliptic import (
    load_split_config,
    prepare_elliptic_tabular_splits,
)
from src.chainguard_trace.schema.evidence import (
    EVIDENCE_SCHEMA_VERSION,
    ComponentOutput,
    EvidenceObject,
    EvidenceRecord,
    validate_evidence_object,
)
from src.chainguard_trace.uncertainty.abstention import (
    AbstentionPolicy,
    FeatureDriftDetector,
)


def test_end_to_end_trace_pipeline():
    rng = np.random.default_rng(7)
    rows, classes = [], []
    tx_id = 1
    for step in range(1, 50):
        for i in range(8):
            y_val = 1 if i < 2 else (0 if i < 6 else -1)
            loc = 2.0 if y_val == 1 else 0.0
            feats = rng.normal(loc=loc, scale=1.0, size=6)
            rows.append([tx_id, step, *feats])
            classes.append({"txId": tx_id, "class": str(y_val), "class_mapped": y_val})
            tx_id += 1
    cols = ["txId", "time_step"] + [f"feature_{i}" for i in range(1, 7)]
    features_df = pd.DataFrame(rows, columns=cols)
    features_df.attrs["data_source"] = "real_fixture"
    classes_df = pd.DataFrame(classes)
    classes_df.attrs["data_source"] = "real_fixture"
    edgelist_df = pd.DataFrame({"txId1": [1, 2], "txId2": [2, 3]})

    audit = audit_elliptic_dataset(features_df, classes_df, edgelist_df)
    assert audit["cross_step_edges"] == 0
    assert audit["node_count"] == 49 * 8

    cfg = load_split_config("configs/splits/elliptic_splits.json")
    splits = prepare_elliptic_tabular_splits(features_df, classes_df, cfg)

    clf = LogisticRegression(random_state=42).fit(splits["X_train"], splits["y_train"])
    val_raw = clf.predict_proba(splits["X_val"])[:, 1]
    test_raw = clf.predict_proba(splits["X_test"])[:, 1]

    cal = PlattCalibrator().fit(val_raw, splits["y_val"])
    test_cal = cal.predict(test_raw)

    drift = FeatureDriftDetector().fit(splits["X_train"], splits["X_val"], splits["steps_val"])
    step_40_mask = splits["steps_test"] == 40
    drift_alert = drift.is_alert(splits["X_test"][step_40_mask])

    policy = AbstentionPolicy()
    decisions = policy.decide_batch(test_cal, drift_alerts=np.full(len(test_cal), drift_alert))
    assert len(decisions) == len(test_cal)

    metrics = compute_full_metrics(splits["y_test"], test_cal)
    assert metrics["average_precision"] > 0.5

    ev = EvidenceObject(
        case_id="fixture-case-1",
        subject_type="transaction",
        subject_id="tx-1",
        versions={"schema_version": EVIDENCE_SCHEMA_VERSION, "code_version": "0.1.0", "split_id": cfg.name},
        decision={"status": decisions[0], "calibrated_risk": float(test_cal[0])},
        components=[
            ComponentOutput(
                component_type="tabular",
                model_id="logistic_regression",
                version="seed-42",
                evaluation_state="evaluated",
                calibrated_score=float(test_cal[0]),
                calibration_status=cal.status,
                data_source=splits["data_source"],
            )
        ],
        evidence_records=[
            EvidenceRecord(
                evidence_id="ev-1",
                evidence_type="feature",
                description="Calibrated tabular score",
                value=float(test_cal[0]),
                direction="increases_risk" if test_cal[0] > 0.5 else "decreases_risk",
                magnitude=abs(float(test_cal[0]) - 0.5),
                explainer="calibrated_prob",
                source_pointers=["fixture:tx-1"],
            )
        ],
        heuristic_hits=[],
        data_quality={"missing_fraction": 0.0, "drift_alert": drift_alert},
        limitations=["synthetic_fixture_test"],
    )
    validate_evidence_object(ev)
