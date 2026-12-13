# ChainGuard-TRACE Content Map

Every numeric performance claim rendered on the Landing Page and Model Lab is generated from clean-`HEAD` manifests into `web/src/generated/claimsData.json` via `scripts/generate_web_claims.py` and verified against `docs/CLAIMS.md` by `tests/contract/test_web_copy_and_claims.py`.

| UI Section / Component | Claim / Metric | Source in `docs/CLAIMS.md` / Manifest |
|---|---|---|
| Hero / Demo Banner / What It Is Not | Non-numeric standing non-claims & scope | Non-numeric (`PROTOCOL.md`, `STANDING_NON_CLAIMS`) |
| Live Model Status Banner | `"Experimental live model: not enabled: no validated model for current chain data"` | Non-numeric (`Decision D-25`) |
| Evaluation Card: XGBoost (Engineered) | AP `0.6744`, F1 `0.7078`, 95% CI `[0.0558, 0.8298]`, base rate `0.0569`, 5 seeds | `CLAIMS.md` Row 18 / `phase2_baselines/manifest.json` |
| Evaluation Card: Random Forest (Engineered) | AP `0.6644 ± 0.0010`, F1 `0.7177`, base rate `0.0569`, 5 seeds | `CLAIMS.md` Row 18 / `phase2_baselines/manifest.json` |
| Evaluation Card: GraphSAGE (`2layer_both`) | AP `0.4235 ± 0.0365`, F1 `0.4441`, base rate `0.0569`, 5 seeds | `CLAIMS.md` Row 19 (H1 Negative) / `phase3_graph_temporal/manifest.json` |
| Evaluation Card: Hybrid Gated (`hybrid_full`) | AP `0.5248 ± 0.0533`, F1 `0.5191`, `0/4` rolling windows | `CLAIMS.md` Row 20 (H2 Not Supported) / `phase3_graph_temporal/manifest.json` |
| Evaluation Card: Platt + State-Aware Fusion | Platt ECE `0.0242` (raw `0.0479`), Fusion F1 `0.7193` | `CLAIMS.md` Row 22 / `phase4_reliability/manifest.json` |
| Evaluation Card: `fanout_ge_10` (E11) | Precision `0.0000`, Recall `0.0000`, Base rate `0.0569` | `CLAIMS.md` Row 25 / `phase5_explain_actors/manifest.json` |
| Per-Step Shift Chart (Steps 40–49) | Pre-shift `40..42` AP `0.8870` -> Post-shift `43..49` AP `0.0387`, first feature drift alert `None` | `CLAIMS.md` Rows 18, 23 / `phase2_baselines` & `phase4_reliability` |
| Negative Results: Engine W | PR-AUC `0.0318` vs `0.0256` base rate (>96% false alarms) | `CLAIMS.md` Row 17 / `EVAL_REPORT_engine_w.md` |
| E14 Grounded Reporting | Unsupported rate `1.0000` (S1), `0.9056` (S2) -> `0.0000` (S3) | `CLAIMS.md` Row 26 / `phase6_reporting/manifest.json` |
| E15 Robustness & Latency | Clean AP `0.6710` -> `0.2237` (50% missing); `0.00047 ms/tx` | `CLAIMS.md` Row 27 / `phase7_robustness/manifest.json` |
