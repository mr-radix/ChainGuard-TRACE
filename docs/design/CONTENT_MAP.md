# Landing Copy & Source Map (`CONTENT_MAP.md`)

All landing copy is centralized in `web/src/content/copy.ts` and audited by `tests/contract/test_web_copy_and_claims.py`.

| UI Region | Copy Text | Source / Justification |
|---|---|---|
| Demo Banner | `DEMO, NOT LAUNCHED: Free research demo for testing only. Outputs are risk assessments and leads for human review, never findings of fact.` | Non-numeric (`PROTOCOL.md`, `STANDING_NON_CLAIMS`) |
| Header Brand | `CHAINGUARD / TRACE` | Project identity |
| Header Nav | `Overview`, `Evidence`, `Reliability`, `Docs`, `Playground`, `Paper` | Site navigation |
| Scene 1 Kicker | `Free research demo` | Non-numeric (`PROTOCOL.md`) |
| Scene 1 Title (`h1`) | `Follow the flow. Know when to doubt it.` | Non-numeric (Prompt copy spec) |
| Scene 1 Intro | `Most tools hand you a score. This project studies when a score can be trusted, and says so when it cannot.` | Non-numeric (Prompt copy spec) |
| Scene 2 Title | `Introducing ChainGuard-TRACE` | Non-numeric (Prompt copy spec) |
| Scene 2 Subtitle | `Calibrated, explainable, evidence-linked risk leads` | Non-numeric (Prompt copy spec) |
| Scene 2 Text | `A research project on Bitcoin transaction risk models: honest temporal evaluation, calibrated probabilities, abstention, and a traceable evidence record for every result.` | Non-numeric (`PROTOCOL.md`, Bitcoin-only) |
| Scene 2 Standard Block | `Three ideas behind every result` — `Calibration`, `Abstention`, `Evidence trail` | Non-numeric (`CLAIMS.md` Rows 22, 23, 26) |
| Scene 3 Capture | `When the data changes` | Non-numeric (Prompt copy spec) |
| Scene 3 Text | `Models trained on the past can fail when the world shifts. In our benchmark tests performance collapsed after time step 43. We show it instead of hiding it.` | `CLAIMS.md` Row 18 (`phase2_baselines/manifest.json`: pre-shift `40..42` AP `0.8870` vs post-shift `43..49` AP `0.0387`; linked to Evaluation Card) |
| Scene 3 Magnifier | `Evidence record` / `traceable to source` | Non-numeric (`EvidenceObject v1`) |
| Scene 3 Standard Block | `Every output carries its evidence` — model version, what was not evaluated, and limitations (`D-25`, `D-26`) | Non-numeric (`CLAIMS.md`, `DECISIONS.md`) |
| Scene 4 Block Title | `Four tools, honest limits` | Non-numeric (Prompt copy spec) |
| Scene 4 Reveal 1 (`Benchmark Explorer`) | `Inspect audited Elliptic benchmark predictions and abstention reasons; no raw feature vectors or live data.` | Non-numeric (`D-27`, `Elliptic CC BY-NC-ND 4.0`) |
| Scene 4 Reveal 2 (`Model Lab`) | `Compare tabular baselines, lower-performing GraphSAGE and hybrid models, calibration curves, and the step-43 shift collapse.` | `CLAIMS.md` Rows 18, 19, 20, 22 |
| Scene 4 Reveal 3 (`Pattern Lab`) | `Run descriptive structural detectors with explicit pattern status; heuristics are not proof of identity or guilt.` | `CLAIMS.md` Rows 13, 25 |
| Scene 4 Reveal 4 (`Live Check`) | `Query Bitcoin addresses or transactions for on-chain facts and pattern status; live model scoring is not enabled.` | Non-numeric (`Decision D-25`) |
| Scene 4 Closing | `Try it, question it` — `Playground`, `Docs`, `Paper` | Non-numeric (Prompt copy spec) |
| Footer Attribution & Legal | `Elliptic Data Set (Weber et al., 2019), CC BY-NC-ND 4.0`, `Privacy & Terms (DRAFT)`, `Takedown & Contact` | `DATA_LICENSES.md`, `PRIVACY_DRAFT.md`, `TERMS_DRAFT.md` |
