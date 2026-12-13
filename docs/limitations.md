# Limitations and Open Problems

Every limitation below applies to all models, heuristics, and demo outputs in ChainGuard-TRACE.

1. **Historical Data Span and Era:** Elliptic spans 2016-01 to 2017-10 (mostly pre-SegWit). Patterns observed there do not reflect current Bitcoin transaction structure or modern mixing/custodial behavior.
2. **Feature-Level Temporal Leakage (`D-26`):** Elliptic local features include address-level aggregates computed at a single future reference time (block `575,059`). Train and test splits also share addresses. Reported metrics are chronological splits with feature-level leakage caveats, not leakage-free generalization.
3. **Label Provenance and Unknowns:** Dataset labels are provider annotations, not ground truth about criminal behavior. `77.15%` of Elliptic nodes are unknown/unlabeled and are excluded from metrics; unknown never means licit.
4. **Truncated 1-Hop Neighborhoods:** Elliptic provides 1-hop same-step edges only (`0` cross-step edges), omitting multi-hop UTXO history.
5. **Distribution Shift and Model Staleness:** Performance collapses after time step 43 (XGBoost AP drops from `0.8870` to `0.0387`), and unsupervised feature-mean drift did not fire before the collapse.
6. **Zero-Performing Standalone Heuristics:** Standalone degree/fan-out heuristics scored `0.0000` precision and `0.0000` recall on Elliptic++ test `40..49`. CoinJoin and custodial patterns frequently trigger false positives.
7. **No Live ML Scoring:** Benchmark models are never used to score live Bitcoin transactions or addresses. The Live Model remains disabled (`D-25`).
8. **Bitcoin Only:** Only Bitcoin on the listed benchmark datasets is evaluated. Other chains are rejected with HTTP 422 (`src/multichain_pipeline.py` is schema normalization only).
9. **Missing Data Sensitivity:** Under `50%` missing features (`E15`), XGBoost AP drops from `0.6710` to `0.2237`.
10. **Real-World Uncertainty:** Performance on historical benchmarks does not predict performance on future or out-of-domain data.
