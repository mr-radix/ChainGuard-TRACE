# ChainGuard-TRACE Northline Design Plan (`DESIGN_PLAN.md`)

## 1. Phase 0 Baseline (Measured on `feature/northline-design` before edits)
- **Branch:** `feature/northline-design` (branched from `feature/docs-paper-playground` @ `a1804bf`)
- **Reference Machine:** 12th Gen Intel Core i5-12450H (12 threads), NVIDIA GeForce RTX 2050, Linux.
- **Python Test Suite (`.venv/bin/pytest -q`):** `105 passed, 21 warnings in 40.29s` (PASS)
- **Contract Tests (`.venv/bin/pytest tests/contract/test_web_copy_and_claims.py -v`):** `2 passed in 0.06s` (PASS)
- **Web Build (`cd web && npm run build`):** `tsc --noEmit && vite build` succeeded in `727ms`.
  - `dist/index.html`: `1.08 kB` (gzip `0.53 kB`)
  - `dist/assets/index-*.css`: `11.88 kB` (gzip `3.38 kB`)
  - `dist/assets/index-*.js`: `407.75 kB` (gzip `118.92 kB`)
- **Offline Browser / Lighthouse:** `playwright` and `lighthouse` are not installed in the local offline environment (`UNVERIFIED` for automated Lighthouse CLI; lab metrics and visual baselines will be documented honestly with `UNVERIFIED` where headless browser binaries are absent).

## 2. Architecture
- **Landing Page (`/`):**
  - Semantic HTML (`LandingPage.tsx`) renders immediately with full text, headings, links, and a CSS/SVG static winter-flow poster for instant first paint / LCP.
  - Lazy-loaded WebGL2 3D chunk (`NorthlineCanvas.tsx` + `engine/`) mounts behind the text layer only when:
    1. User has not selected `Simple` view,
    2. `prefers-reduced-motion: reduce` is false,
    3. `navigator.connection?.saveData` is false,
    4. WebGL2 is supported.
  - Zero-dependency custom WebGL2 engine (`web/src/northline/`) replaces `three.js` + `gsap` + `lenis` because those packages are absent from the local offline npm cache and a custom instanced WebGL2 + GLSL engine keeps the 3D chunk under ~25 kB gzip (well below the 700 kB budget) with zero third-party licence risk.
- **Non-Landing Pages (`/docs`, `/playground`, `/evidence`, `/paper`, `/legal`):**
  - 100% 2D implementation (no WebGL) sharing the exact Northline design tokens (`tokens.css` + `global.css`), with `prefers-color-scheme` / manual light-mode toggle (stored in memory only by default to respect DPDP zero-storage-by-default).

## 3. Quality Tiers & Adaptive Scaling
| Tier | Trigger / Target | DPR Cap | Render Scale | Birds (Instanced) | Particles | Fluid Sim | Post-Processing |
|---|---|---|---|---|---|---|---|
| `HIGH` | Discrete desktop GPU | `2.0` | `1.0` | `2000` | `400` | `256px` | Full grain + 3-tap CA |
| `BALANCED` | Laptop / integrated GPU / tablet | `1.25` | `0.75` | `1200` | `220` | `128px` | Simplified grain + 2-tap CA |
| `LOW` | Phone / weak GPU | `1.0` | `0.65` | `600` | `100` | Off | Single-tap CA, cross-fade + circle only, parallax off |
| `SIMPLE` | Reduced motion / Save-Data / no WebGL2 / manual | N/A | N/A | `0` (CSS/SVG) | `0` | Off | None (static stacked sections) |

- **Adaptive Quality:** Sliding window of 60 frame times; if p95 > `22 ms` (HIGH) or `28 ms` (BALANCED), steps down one tier or reduces render scale; never auto-upgrades back in the same session to prevent thrashing.

## 4. Asset Plan (Offline & Licence-Safe)
- All CloudFront/higgs textures and GitHub `sky-creatures-models` are **excluded** (licences `UNKNOWN`).
- Replaced 100% with procedural GLSL shaders and procedural geometry/DataTextures generated in-memory at init time (overcast sky shader, cratered moon FBM shader, frozen-lake noise shader, crystal sprite shader, procedural bird wing-flap instanced geometry).
- `Exo 2` WOFF2 font files are not in the local offline cache; CSS includes `@font-face` for `/fonts/exo2-*.woff2` (`font-display: swap`) with a geometric sans-serif fallback stack, without preloading missing files (zero 404s). Flagged as `HUMAN-ONLY` to supply SIL OFL WOFF2 files if desired.

## 5. Risks & Mitigations
- **Contrast over 3D canvas:** Mitigated via radial/linear dark graphite scrims (`rgba(14, 13, 15, 0.72)`) behind all text blocks + subtle text-shadow, guaranteeing `>= 4.5:1` contrast even over bright silver highlights.
- **Scroll trapping / mobile bar jitter:** Native scrolling on touch devices, `100dvh` viewport units, no scroll lock (`0 ms` trap), full keyboard/anchor/find-in-page support.
- **DPDP zero-storage:** Remove default `localStorage.setItem` on mount; all preferences (quality tier, theme, audio) live in React state only unless explicitly opted in.
