# Chapter 4: The Evaluation Protocol

## 4.1 Chronological & Rolling-Origin Splits
All experiments follow `PROTOCOL.md` (v1.0 + Amendments A1–A8) defined in `configs/splits/elliptic_splits.json`:

| Split Regime | Step / Partition Range | Purpose | Leakage Guard |
|---|---|---|---|
| **Fixed Chronological** | Train `1..34`, Val `35..39`, Test `40..49` | Primary benchmark (`E2`, `E3`, `E7`) | Test touched once per final config |
| **Pre / Post Shift** | Pre-shift `40..42` vs Post-shift `43..49` | Regime collapse measurement (`E5`) | Same model evaluated without re-tuning |
| **Rolling Windows** | `w1..w4` expanding origin windows | Temporal gating evaluation (`E6`, `H2`) | Hyperparameters & thresholds per-window val only |
| **Address-Disjoint** | Non-overlapping address IDs (`E13`) | Elliptic++ Actor transfer evaluation | Prevents `61,487` multi-step address leakage |

## 4.2 Statistical & Leakage Rules
- **Validation-Only Fitting:** Scalers, imputers (`preserve_nan=True`), Platt/Isotonic calibrators, and operating thresholds are fit strictly on training/validation steps.
- **Seeds & Intervals:** Stochastic models run across **5 seeds (`[42..46]`)** with time-block bootstrap 95% confidence intervals.
- **Unknown Exclusion:** Label `-1` (`unknown`) is excluded from all precision, recall, F1, AP, and ECE calculations.

## 4.3 Protocol Amendments Log (`A1–A8`)
Amendments `A1–A8` were recorded with dates and rationales before running the experiments they govern (e.g., `A2` rolling-window rule for `H2`, `A6` deterministic verifier + 2 LLM families for `H6`, `A8` heuristic validation-only tuning for `E11`).

*Evidence: `B1_integrity.txt`, `B2_manifests.txt`, `PROTOCOL.md`, commit `b77c4e2`*
