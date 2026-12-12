# Chapter 9: Grounded Reporting & Adversarial Verifier

Across `n=30` real Elliptic cases and 2 local LLM families (`gemma3:4b`, `qwen3.5:4b`):
- `S1` (unconstrained) unsupported-claim rate: `1.0000`
- `S2` (retrieved, no verifier): `0.9056`
- `S3` (retrieved + hardened `verify_report`): `0.0000`

The deterministic verifier (`src/chainguard_trace/reporting/pipeline.py`) rejects 24/24 adversarial probes including Cyrillic homoglyphs, wrong units, case/tx ID mismatches, and prohibited terms (`F-05`). The Reports UI remains hidden (`Decision D-23`).

*Evidence: `B6_reporting_verifier.txt`, `experiments/phase6_reporting/manifest.json`, commit `fe53629`*
