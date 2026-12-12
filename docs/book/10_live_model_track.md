# Chapter 10: Live-Model Track (Track L Feasibility & Deferral)

## 10.1 Track L0 Feasibility Findings (`Decision D-25`)
- **Why Elliptic Cannot Score Live 2026 Chain Data:** Elliptic features are opaque, span `2016–2017` (mostly pre-SegWit), and include block-`575,059` address aggregates (`D-26`).
- **DFRWS 2026 Mapping (`D-26`):** A third-party mapping (`~99.5%`) exists in literature, treated as an unverified CC BY-NC-ND 4.0 derivative (not redistributed; GPL-3 builder code excluded).
- **Current Decision:** **Track L = Path B (Deferred).** Live ML scoring stays disabled (`"Experimental live model: not enabled: no validated model for current chain data"`).

## 10.2 Pre-Registered Gates Required to Enable Live Scoring
1. Dated `PROTOCOL.md` amendment with real-timestamp chronological splits (`train < val < test`) and rolling windows.
2. Point-in-time feature extractor with train/serve parity tests on recorded fixtures (zero future leakage; missing neighborhood fields never zero-filled).
3. Lower bound of time-block bootstrap 95% CI for test AP above a declared multiple of base rate, ECE below bound, and `>=5` seeds without collapse.
4. Enforced **validated-horizon** rule: scores automatically disable (`model_stale`) outside `N` weeks or when drift/period monitors fail.

*Evidence: `docs/LIVE_MODEL_FEASIBILITY.md`, `docs/DECISIONS.md` (`D-25`, `D-26`), commit `c0c80de`*
