# ChainGuard-TRACE Paper Primary-Source Verification Dossier

Generated via `/research` primary-source audit against `experiments/phase*/manifest.json`, `configs/`, `PROTOCOL.md`, `docs/CLAIMS.md`, `docs/DECISIONS.md`, `docs/data/E0_DATA_AUDIT.md`, and `src/chainguard_trace/`.

---

## 1. Verified Claims & Metrics Table

| Paper Claim / Metric | Paper Value | Primary Source File + Key / Line | Verified Value | Status |
|---|---|---|---|---|
| **E2 XGBoost (engineered) AP** | `0.6744` | `experiments/phase2_baselines/manifest.json` (`e2_engineered.xgboost.ap_mean`) | `0.67435193541636` (F1 `0.7078`) | **VERIFIED** |
| **E2 XGBoost (native 165) AP** | `0.6719` | `experiments/phase2_baselines/manifest.json` (`e2_native.xgboost.ap_mean`) | `0.6719368029879361` (F1 `0.7165`) | **VERIFIED** |
| **E2 Random Forest (engineered) AP** | `0.6644` | `experiments/phase2_baselines/manifest.json` (`e2_engineered.random_forest.ap_mean`) | `0.6643507165895584 ± 0.0010` (F1 `0.7177`) | **VERIFIED** |
| **E2 Logistic Regression (native) AP** | `0.2086` | `experiments/phase2_baselines/manifest.json` (`e2_native.logistic_regression.ap_mean`) | `0.20856862311335028` (F1 `0.3604`) | **VERIFIED** |
| **Elliptic test base rate (40–49)** | `0.0569` | `experiments/phase2_baselines/manifest.json` (`e2_native.base_rate.ap_mean`, `n=11,184`, `illicit_count=636`) | `0.05686695278969957` | **VERIFIED** |
| **E3 GraphSAGE (2-layer both) AP** | `0.4235 ± 0.0365` | `experiments/phase3_graph_temporal/manifest.json` (`e3_static_gnn.graphsage_2layer_both`) | `0.4234639099217713 ± 0.03647286389274319` (F1 `0.4441 ± 0.0289`) | **VERIFIED (H1 Negative)** |
| **E6 Hybrid Gated (full) AP** | `0.5248 ± 0.0533` | `experiments/phase3_graph_temporal/manifest.json` (`e6_hybrid_ablations.hybrid_full`) | `0.5247544090649422 ± 0.0532559756184642` (F1 `0.5191 ± 0.0439`) | **VERIFIED** |
| **H2 Rolling-origin windows (`w1..w4`)** | Beats static-no-temporal on `0/4` windows | `experiments/phase3_graph_temporal/manifest.json` (`e6_rolling_origin`); `scripts/run_phase3_graph_temporal.py:269-281` | `hybrid_full` beats `graphsage_2layer_both` on 4/4 (`0.7282/0.8887/0.5994/0.4663` vs `0.6939/0.8283/0.5769/0.4057`), but beats `hybrid_static_no_temporal` outside 1-std on `0/4` | **VERIFIED (H2 Not Supported)** |
| **E5 Pre-shift vs Post-shift XGBoost AP** | `0.8870` -> `0.0387` | `experiments/phase2_baselines/manifest.json` (`e5_shift_analysis.xgboost`) | Pre `40..42`: `0.886974`; Post `43..49`: `0.038706` | **VERIFIED** |
| **E7 Calibration ECE (Raw / Platt / Isotonic)** | `0.0479` / `0.0242` / `0.0183` | `experiments/phase4_reliability/manifest.json` (`e7_calibration`) | Raw `0.047897`, Platt `0.024229`, Isotonic `0.018341` | **VERIFIED** |
| **E8 Drift (`H3` Negative)** | Feature `first_alert_step=None`, Score PSI `43` | `experiments/phase4_reliability/manifest.json` (`e8_abstention_drift`) | `first_alert_step: null`, `first_score_alert_step: 43`, `drift_threshold: 0.9936` | **VERIFIED (H3 Negative)** |
| **E8 Abstention (`H4`)** | `0.0073 [0.0024, 0.0154]` vs `0.0281 [0.0182, 0.0422]` (`0.50` cov); inconclusive at `0.9874` | `experiments/phase4_reliability/manifest.json` (`e8_abstention_drift`) | At `0.50` cov (`n=5592`): `0.007332 [0.002421, 0.015357]`; at `0.9874` (`n=11043`): `0.025084 [0.015432, 0.039113]` | **VERIFIED** |
| **E9 State-Aware Fusion** | F1 `0.7193`, ECE `0.0174` | `experiments/phase4_reliability/manifest.json` (`e9_fusion.fused`) | F1 `0.719298`, ECE `0.017441` (AP `0.6628`) | **VERIFIED** |
| **E10 Explainability (`n=100`)** | XGBoost `+0.8030` vs random, `+0.0988` vs global | `experiments/phase5_explain_actors/manifest.json` (`e10_explanations.by_model.xgboost`) | `n_evaluated: 100`, `mean_deletion_gap_vs_random: 0.803027`, `mean_deletion_gap_vs_global: 0.098803` | **VERIFIED** |
| **E11 Heuristics (`fanout_ge_10`)** | Prec `0.0000`, Rec `0.0000`, AP `0.0569` | `experiments/phase5_explain_actors/manifest.json` (`e11_heuristics.fanout_ge_10`); `scripts/run_phase5_explain_heuristics_actors.py:122-135` | `precision: 0.0`, `recall: 0.0`, `average_precision: 0.056867` (`n=11,184`, `636` illicit) | **VERIFIED** |
| **E13 Actor XGBoost (private)** | AP `0.2693`, base rate `0.0595` | `experiments/phase5_explain_actors/manifest.json` (`e13_actors.models`) | `xgboost.ap_mean: 0.269304`, `base_rate.ap_mean: 0.059459` | **VERIFIED** |
| **E14 Grounded Reporting (`n=30`)** | S1 `1.0000`, S2 `0.9056`, S3 `0.0000` | `experiments/phase6_reporting/manifest.json` (`settings`); `scripts/run_phase6_reporting.py:30` | `n_cases: 30`, `llm_models: ["gemma3:4b", "qwen3.5:4b"]`; S1 `1.0`, S2 `0.905556`, S3 `0.0` | **VERIFIED** |
| **E15 Robustness (missing attrs)** | Clean `0.6710` -> 50% `0.2237` | `experiments/phase7_robustness/manifest.json` (`robustness`) | `clean: 0.670978`, `missing_attrs_50pct: 0.223679` (`train: 3.107s`, `0.00047 ms/tx`) | **VERIFIED** |
| **Engine W (BitcoinHeist)** | PR-AUC `0.0318` vs `0.0256` base rate | `research/engine_w/EVAL_REPORT_engine_w.md:15,121,357`; `docs/DECISIONS.md:15` | XGBoost PR-AUC `0.031801` vs `0.0256` base rate | **VERIFIED** |
| **Elliptic dataset & leakage caveats** | 203,769 nodes, 49 steps (`2016-01`..`2017-10`), block `575,059` aggregates, train/test address overlap | `docs/data/E0_DATA_AUDIT.md:8-18`; `PROTOCOL.md:82`; `docs/DECISIONS.md:160-162` | Verified across `E0_DATA_AUDIT.md` and `D-26` | **VERIFIED** |

---

## 2. Verified Splits, Seeds & Hyperparameters

- **Splits (`configs/splits/elliptic_splits.json`):** `fixed_chronological` (`train [1,34]`, `val [35,39]`, `test [40,49]`); `pre_post_shift` (`pre [40,42]`, `post [43,49]`); `rolling_origin_windows` (`w1..w4`); `E13` address-disjoint (`train=245,667`, `val=30,756`, `test=82,998`; overlapping addresses excluded: `val=8,222`, `test=18,567`).
- **Seeds & Bootstrap:** `seeds=[42, 43, 44, 45, 46]`, `n_bootstraps=500` time-block bootstraps (`E2`, `E3`, `E4`, `E6`, `E12`, `E13`); single seed `42` for deterministic XGBoost/RF in `E7`–`E10`, `E14`, `E15`.
- **Tabular (`src/chainguard_trace/models/tabular/baselines.py:50-65` vs `configs/models/tabular_baselines.json`):** `XGBClassifier` in `baselines.py` runs `n_estimators=150`, `max_depth=6`, `learning_rate=0.08`, `early_stopping_rounds=20`, `eval_metric="aucpr"`, `scale_pos_weight=neg/pos` + `PlattCalibrator` (`0.6719` native AP in `E2`). Phase 4/7 scripts (`E7`, `E15`) use `n_estimators=100`, `eval_metric="logloss"` (`0.6710` uncalibrated AP).
- **Static GNNs (`scripts/run_phase3_graph_temporal.py:137,159-160`):** `ConfigurableGNN` (`hidden_dim=64`, `num_layers` in `{1,2,3}`, `dropout=0.2`, `epochs=40` fixed / `30` rolling, `lr=0.005`, `weight_decay=1e-4`).
- **Hybrid Gated (`scripts/run_phase3_graph_temporal.py:178-179`):** `HybridGatedModel` (`hidden_dim=64`, `dropout=0.2`, `epochs=40` fixed / `30` rolling, `lr=0.005`).
- **Reliability Policy (`configs/reliability/policy.json`):** `calibration_method="platt"`, `high_risk_threshold=0.65`, `low_risk_threshold=0.25`, `max_missing_fraction=0.20`, `max_component_disagreement=0.40`, `ScoreDriftDetector(n_bins=10, psi_threshold=0.25)`.
- **E14 LLMs (`scripts/run_phase6_reporting.py:30,57`):** `gemma3:4b` and `qwen3.5:4b` via local Ollama (`temperature=0.0`, `num_predict=140`, `seed=42`).

---

## 3. Primary Citations Verification (`paper/refs.bib` & `docs/paper/LITERATURE_TO_VERIFY.md`)

- **Verified against local repo docs:** `weber2019anti` (`arXiv:1908.02591`, `docs/LIVE_MODEL_FEASIBILITY.md:13`), `safar2026opacity` (DFRWS USA 2026, `docs/LIVE_MODEL_FEASIBILITY.md:20`, `PROTOCOL.md:82`, `docs/DECISIONS.md:160`).
- **Verified against primary bibliographic records (`LITERATURE_TO_VERIFY.md`):** `elmougy2023demystifying` (`arXiv:2306.06108`), `bellei2024elliptic2` (`arXiv:2404.19109`, full 9-author list expanded), `akcora2020bitcoinheist` (`arXiv:1906.07852`), `hamilton2017inductive` (`arXiv:1706.02216`), `chen2016xgboost` (`arXiv:1603.02754`), `kipf2017gcn` (`arXiv:1609.02907`), `velickovic2018gat` (`arXiv:1710.10903`), `pareja2020evolvegcn` (`arXiv:1902.10191`), `grinsztajn2022tree` (NeurIPS 2022), `platt1999probabilistic` (MIT Press 1999), `zadrozny2002transforming` (KDD 2002), `guo2017calibration` (ICML 2017), `geifman2017selectivenet` (NeurIPS 2017), `gama2014survey` (ACM CSUR 2014), and `lundberg2017unified` (NeurIPS 2017).

---

## 4. Discrepancies Found & Resolved

1. **Resolved:** Updated `paper/main.md` `H6`/`E14` summary and `paper/main.tex` Figure 5 caption to accurately reflect the `2` real local LLM families (`gemma3:4b`, `qwen3.5:4b`) on `n=30` real Elliptic `txId`s per `experiments/phase6_reporting/manifest.json`.
2. **Resolved:** Expanded `bellei2024elliptic2` co-authors in `paper/refs.bib` and added verified comparative citations across GNNs, tabular deep learning, calibration, abstention, concept drift, and attribution.
3. **Documented for Author Review:** `configs/models/tabular_baselines.json` lists `n_estimators: 100` while `baselines.py` uses `150` with early stopping; manifest commits (`f1d70fa`..`ce5c78b`) predate head doc commits (`dirty=false`).
