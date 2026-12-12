# Chapter 4: The Evaluation Protocol

All experiments follow `PROTOCOL.md` (v1.0 + Amendments A1–A8):
- **Fixed chronological split:** Train `1..34`, Validation `35..39`, Test `40..49`.
- **Pre/Post shift:** Pre-shift `40..42`, Post-shift `43..49`.
- **Rolling windows:** `w1..w4` defined in `configs/splits/elliptic_splits.json`.
- **Leakage rules:** Scalers, imputers, calibrators, and thresholds fit on train/val only; unknown (`-1`) labels excluded from metrics; 5 seeds (`[42..46]`) with time-block bootstrap 95% CIs.

*Evidence: `B1_integrity.txt`, `B2_manifests.txt`, `PROTOCOL.md`, commit `7bcb945`*
