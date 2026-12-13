# How to Tune Quality (`QUALITY_TUNING_GUIDE.md`)

For operators and reviewers tuning the ChainGuard-TRACE Northline 3D landing experience:

1. **In-App Controls (Bottom-Right HUD):**
   - Click **Simple view** to disable WebGL2 immediately and show stacked 2D sections.
   - Use the **Quality** dropdown (`Auto`, `High`, `Balanced`, `Low`, `Simple`) to test any tier in-memory without writing cookies or `localStorage`.
   - **Sound** is off by default and only creates a Web Audio context when clicked.

2. **Code-Level Tier Constants (`web/src/northline/quality.ts`):**
   - `TIER_CONFIGS` controls `dprCap`, `renderScale`, `birdCount`, `particleCount`, `fluidSize`, `chromaticTaps`, `grainEnabled`, `pointerParallax`, and `fullTransitions` for each tier.
   - `AdaptiveQualityController` monitors a 60-frame sliding window; if p95 frame time exceeds `22 ms` (`HIGH`) or `28 ms` (`BALANCED`), it steps down one tier automatically with a 90-frame cooldown and never upgrades back in-session.

3. **Adding Self-Hosted `Exo 2` Font Files (`HUMAN-ONLY`):**
   - Place SIL OFL `exo2-300.woff2`, `exo2-400.woff2`, `exo2-500.woff2` into `web/public/fonts/`.
   - Add `url("/fonts/exo2-300.woff2") format("woff2")` (and `400`, `500`) to `@font-face` in `web/src/styles/tokens.css`, and add `<link rel="preload" as="font" type="font/woff2" href="/fonts/exo2-300.woff2" crossorigin />` in `web/index.html`.
