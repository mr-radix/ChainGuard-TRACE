# Documentation Index

This index maps the documentation for **ChainGuard-TRACE**, a research project on Bitcoin transaction-graph risk assessment, temporal evaluation, calibration, abstention, and evidence-linked reporting.

> **Status:** Free, non-commercial research demo. Validated on historical Bitcoin benchmark data only. Live ML risk scoring is disabled.

## Document Map

| Document | Purpose |
|---|---|
| [README.md](../README.md) | Project overview, status, what it does and does not do, quick start, and contact |
| [LICENSE](../LICENSE) | Non-Commercial Personal and Educational Use License |
| [NOTICE](../NOTICE) / [DATA_LICENSES.md](../DATA_LICENSES.md) | Third-party dataset attributions, code/font licences, and data restrictions |
| [CITATION.cff](../CITATION.cff) | Citation metadata |
| [CHANGELOG.md](../CHANGELOG.md) | User-visible changes by release |
| [CONTRIBUTING.md](../CONTRIBUTING.md) | Setup, tests, linters, guard-test rules, and how claims are updated |
| [SECURITY.md](../SECURITY.md) | Vulnerability reporting, scope, and response process |
| [architecture.md](architecture.md) | System components, data flow, and where safety guarantees are enforced |
| [data.md](data.md) | Datasets, provenance, splits, leakage caveats, and how to obtain files |
| [evaluation.md](evaluation.md) | Pre-registered hypotheses, evaluation splits, metrics, and amendments ([PROTOCOL.md](../PROTOCOL.md)) |
| [reproducing.md](reproducing.md) | Clean-checkout reproduction steps, hardware, tolerance, and manifest checks |
| [results.md](results.md) | Manifest-backed results, step-43 shift, and negative results |
| [limitations.md](limitations.md) | All known data, model, heuristic, and operational limitations |
| [ethics.md](ethics.md) | Intended use, prohibited uses, non-claims, and takedown process |
| [privacy.md](privacy.md) | Data map, retention, rights tooling, and open legal questions (**DRAFT**) |
| [deployment.md](deployment.md) | Configuration, container build, TLS, backup/restore, rollback, and kill switches |
| [api.md](api.md) | REST API routes, schemas, validation, rate limits, and `EvidenceObject` fields |
| [CLAIMS.md](CLAIMS.md) | Claims register linking public statements to manifests and evidence |
| [DECISIONS.md](DECISIONS.md) | Append-only engineering and research decision log |
| [model-cards/elliptic_trace.md](model-cards/elliptic_trace.md) | Model card for the Elliptic benchmark runtime model |
| [reproducibility/EVIDENCE.md](reproducibility/EVIDENCE.md) | SHA-256 index of archived verification evidence |

## Reader Paths

- **Investigator / Analyst:** [README.md](../README.md) -> [limitations.md](limitations.md) -> [ethics.md](ethics.md) -> [model-cards/elliptic_trace.md](model-cards/elliptic_trace.md)
- **ML Researcher:** [data.md](data.md) -> [evaluation.md](evaluation.md) -> [results.md](results.md) -> [reproducing.md](reproducing.md) -> [CLAIMS.md](CLAIMS.md)
- **Operator:** [architecture.md](architecture.md) -> [deployment.md](deployment.md) -> [api.md](api.md) -> [SECURITY.md](../SECURITY.md)
- **Legal / Compliance Reviewer:** [privacy.md](privacy.md) -> [ethics.md](ethics.md) -> [DATA_LICENSES.md](../DATA_LICENSES.md) -> [limitations.md](limitations.md)
