# ChainGuard-TRACE Independent Release Readiness Report

**Audit Date:** 2026-12-12 | **Branch:** `release/readiness` | **Base Tag:** `pre-readiness` (`07ab01a`)  
**Scope:** Free, non-commercial research demo and research repository (`v0.1.1-trace`). Not a claim that models detect crime in live real-world settings.

---

## 1. Publication Target Verdicts

| Target | Verdict | Justification |
|---|---|---|
| **T1: GitHub Public (Code + Docs)** | **NOT READY** | Working tree (`HEAD`) is clean, `NOTICE` + `DATA_LICENSES.md` + `LICENSE` are aligned, and `0` secrets were found (`B9_B11_history_scan.txt`). **However**, git history (`--all`) contains 5 blobs > 1 MB and historical `exported_models/*.joblib` / `elliptic_graphsage.pt` weights (`F-02`). Must run fresh-clone cleanup (`docs/readiness/HISTORY_CLEANUP.md`) before pushing publicly. |
| **T2: Website Demo** | **READY AFTER HUMAN ACTIONS** | All interactive tools (`Benchmark Explorer`, `Model Lab`, `Row Upload`, `GraphSAGE Comparison`, `Heuristics Lab`, `Live Check`, `Paper`, `Legal/DPDP`) work honestly with real SHA-256 verified models (`XGBoost`, `GraphSAGE`), ephemeral processing, 24/24 verifier rejection (`F-05`), and `"DEMO, NOT LAUNCHED"` banner. Remaining gates are `HUMAN-ONLY` (`F-07`: legal review of `DRAFT` privacy/terms/DPDP Gazette date, dataset counsel permissions, provider terms, placeholder takedown contact, offline Lighthouse `UNVERIFIED`). |
| **T3: Paper / Preprint** | **READY AFTER HUMAN ACTIONS** | `CLAIMS.md` (`v0.1.1-trace`), `MODEL_CARD_elliptic_trace.md`, `README.md` (`F-08`), and `docs/book/` are reconciled to clean-`HEAD` manifests (`dirty=false`), negative results (`H1`, `H2`, `H3`, `Engine W`, `E11`) are prominent, and `D-26` Elliptic leakage caveats are documented. Remaining gate: final author/ethics sign-off (`RELEASE_CHECKLIST.md`). |

---

## 2. Readiness Scorecard (0–10)

| Dimension | Score | Derivation |
|---|---|---|
| **Engineering Completeness** | **9.0 / 10** | Full API + React/TS web app + SQLite auth/keys + containers + CI; `Reports` UI intentionally hidden (`D-23`). |
| **Evaluation Validity** | **8.5 / 10** | Strict chronological splits, validation-only calibration/thresholds, 5 seeds, `D-26` Elliptic feature-level leakage caveats explicitly disclosed. |
| **Research Rigor** | **9.0 / 10** | Pre-registered `PROTOCOL.md` + Amendments `A1–A8`; negative results (`H1`, `H2`, `H3`, `E11`, `Engine W`) published prominently. |
| **Reproducibility** | **9.0 / 10** | Exact `requirements.lock.txt` (10/10 match), 12/12 dataset SHA-256 match, clean-`HEAD` manifests (`dirty=false`), clean-clone tests pass without `Dataset/`. |
| **Reliability Layer** | **8.5 / 10** | Platt calibration (`0.0242` ECE), `AbstentionPolicy`, `FeatureDriftDetector` + `ScoreDriftDetector`, OOD checks; `H3` negative documented honestly. |
| **Explainability** | **8.5 / 10** | `LocalPerturbationExplainer` (`E10`, `n=100`, `+0.8030` vs random) + typed `EvidenceRecord`s. |
| **Evidence & Provenance** | **9.5 / 10** | `EvidenceObject` v1.1.0 enforces all 4 decision statuses (`B4_evidence_50.txt`), non-empty `source_pointers`, `not_evaluated` != 0, standing non-claims. |
| **Heuristics Validity** | **9.0 / 10** | Real 6-detector runner (`runner.py`), `pattern_status` semantics, CoinJoin caution, `E11` `0.0000` prec/rec Evaluation Cards. |
| **Security** | **8.5 / 10** | SHA-256 allowlist (`weights_only=True`), SSRF guard + circuit breaker, CSV-injection escape, `0` secrets in history (`B9`), `0` `pickle` in web tier; `pip-audit`/TLS offline `UNVERIFIED`. |
| **Privacy / Legal Readiness** | **7.5 / 10** | `DPDP_COMPLIANCE_MAP.md`, `PRIVACY_DRAFT.md`, `TERMS_DRAFT.md`, 18+ gate, zero query logging, export/delete tools built; legal review & Gazette check `HUMAN-ONLY`. |
| **Claims Honesty** | **9.5 / 10** | Generated `claimsData.json`, copy-lint banned-term CI gate, `README.md` & `CLAIMS.md` reconciled. |
| **Documentation** | **9.5 / 10** | 22-chapter generated `docs/book/` + `BOOK.md` (`pandoc` unavailable offline -> Markdown only), `NOTICE`, `DATA_LICENSES.md`, `DEPLOY.md`, `SECURITY.md`. |
| **Overall** | **8.8 / 10** | Strong engineering, honest science, and solid security; blocked from immediate `T1` push by historical blobs (`F-02`) and from `T2` launch by `HUMAN-ONLY` legal/permission gates (`F-07`). |

---

## 3. Before-and-After Table (First Pass vs. Now)

| Finding | First Pass (Phase A/B) | Now (Post-Phase D) |
|---|---|---|
| `F-01` | `test_live_scoring_with_release_artifact` failed (`assert 2 == 1`) | **FIXED** (`8e19cb0`): asserts both XGBoost and GraphSAGE comparison models. |
| `F-02` | Git history contains `exported_models/*.joblib` & `.pt` blobs | **DOCUMENTED** (`HISTORY_CLEANUP.md`): main repo untouched; `T1` marked **NOT READY**. |
| `F-03` | `docs/DPDP_COMPLIANCE_MAP.md` missing | **FIXED** (`fe53629`): created & verified against `db.py` & `routes_public.py`. |
| `F-04` | `NOTICE` and `DATA_LICENSES.md` missing | **FIXED** (`fe53629`): created with full Elliptic/BitcoinHeist/Elliptic++ attributions. |
| `F-05` | 11/14 extended adversarial probes slipped through `verify_report` | **FIXED** (`8fd0609`): hardened homoglyph map, unit check, ID mismatch check, `5e-5` tol (24/24 rejected). |
| `F-06` | `B4` check only observed 2 of 4 decision statuses | **FIXED** (`fe53629`): all 4 decision statuses verified across 52 cases. |
| `F-07` | Legal/counsel/provider/takedown items open | **HUMAN-ONLY**: tracked in `RELEASE_CHECKLIST.md`. |
| `F-08` | `README.md` cited stale `0.6728` and omitted `D-26` caveat | **FIXED** (`fe53629`): synced with `CLAIMS.md` (`0.6744` / `0.6710` + `D-26`). |

---

## 4. Human-Only Action List (Owner)
1. **Git History Cleanup (`T1`):** Run `docs/readiness/HISTORY_CLEANUP.md` on a fresh clone before pushing to public GitHub.
2. **Dataset Permissions (`T2`):** Confirm Elliptic (`CC BY-NC-ND 4.0`) demo rights & annotation visibility (`D-28`).
3. **Legal & DPDP Sign-Off (`T2`):** Legal review of `PRIVACY_DRAFT.md`, `TERMS_DRAFT.md`, `DPDP_COMPLIANCE_MAP.md`, DPDP Rules 2025 Gazette dates, provider country, and real takedown contact.
4. **Ops & Audit (`T2`):** Online `pip-audit`/`npm audit`, Lighthouse mobile/a11y check, Caddy TLS + backup/restore drill, remove `"DEMO, NOT LAUNCHED"` banner.
