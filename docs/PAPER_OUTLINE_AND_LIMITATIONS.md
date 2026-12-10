# ChainGuard-TRACE: Paper Narrative & Limitations (`v0.1.0-trace`)

## 1. Core Contributions & Narrative Order
1. **Leakage-Free Temporal Evaluation Protocol (`PROTOCOL.md`):** Chronological splits (`1..34` train, `35..39` val, `40..49` test), rolling-origin windows (`w1..w4`), validation-only scalers/thresholds/calibrators, unknown (`-1`) exclusion from metrics, and time-block bootstrap 95% CIs.
2. **Distribution Shift & Negative Graph/Temporal Results:**
   - **Engine W (BitcoinHeist):** Held-out `2016–2017` PR-AUC `0.0318` vs `0.0256` base rate (>96% false alarms).
   - **H1 (Negative):** Tuned tabular `XGBoost` (`0.6728` AP) outperforms all tested static GNNs (`0.4235 ± 0.0365`).
   - **H2 (Negative under Amendment A2):** `HybridGatedModel` beats static GNNs on `w1..w4`, but `hybrid_static_no_temporal` beats `hybrid_full` on `w3` and `w4`.
   - **Step-43 Collapse & H3 (Negative):** Pre-shift (`40..42`) `XGBoost` AP `0.8870` collapses to `0.0387` post-shift (`43..49`); unsupervised feature-mean drift did not fire prior to collapse (`first_alert_step=None`).
   - **E11 (Negative):** Standalone degree/fan-out heuristics achieve `0.0000` precision/recall on Elliptic++ test `40..49`.
3. **Reliability Layer (E7, E8, E9, H4):** Platt (`0.0242` ECE) and Isotonic (`0.0183` ECE) improve calibration over raw (`0.0479`). `AbstentionPolicy` lowers selective risk at `0.50` coverage (`0.0073`, 95% CI `[0.0024, 0.0154]`) strictly below always-predict (`[0.0182, 0.0422]`), while operating-point `0.9874` coverage has overlapping CIs (`[0.0154, 0.0391]` vs `[0.0182, 0.0422]`).
4. **Explainability & Grounded Reporting (E10, E14, H5, H6):** Local perturbation beats random-10 deletion on `n=100` flagged cases for XGBoost (`0.8030`) and RF (`0.5130`), with mixed global-importance margin (`+0.0988` XGB vs `-0.0184` RF). Across `gemma3:4b` and `qwen3.5:4b` (`n=30`), hardened `verify_report` cuts unsupported claims from `1.0000` (`S1`) and `0.9056` (`S2`) to `0.0000` (`S3`).

## 2. Explicit Limitations
- **Label Uncertainty:** Provider annotations (`illicit`/`licit`) are not ground-truth criminal adjudications; `157,205` Elliptic nodes are `unknown`.
- **Single-Chain & Static Dataset Scope:** Validated on Bitcoin (`Elliptic`, `Elliptic++`, `BitcoinHeist`) only; no live-chain feature ingestion.
- **Unvalidated Heuristics:** Clustering/taint/peel heuristics carry `validation_status="unvalidated"`.
- **LLM Sentence Survival:** Strict verification rejects paraphrased feature-index numbers (`S2` survival `0.1889` Gemma / `0.0000` Qwen), requiring claims-first deterministic rendering for production reports.
- **Security Dependencies:** `docs/SECURITY_DEPS.md` documents `25` known advisories in `torch==2.5.1` and `pytest==8.3.3` (not executed in the `XGBoost` serving path).
