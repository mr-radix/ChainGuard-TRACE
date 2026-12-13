# Northline Performance Report (`PERFORMANCE_REPORT.md`)

**Reference Machine:** 12th Gen Intel Core i5-12450H (12 threads), NVIDIA GeForce RTX 2050, Linux (`v26.15.0` Node, `Vite 6.0.11`).

## 1. Bundle & Asset Budgets (Measured via `scripts/check_web_budgets.py`)
| Metric | Budget | Measured | Result |
|---|---|---|---|
| Initial Landing JS (gzip) | `<= 150.0 kB` | `70.12 kB` | **PASS** |
| Initial Landing CSS (gzip) | `<= 60.0 kB` | `3.47 kB` | **PASS** |
| Lazy 3D Chunk (`NorthlineCanvas-*.js`, gzip) | `<= 700.0 kB` | `5.06 kB` | **PASS** |
| Static Poster (`poster-northline.svg`) | `<= 120.0 kB` | `2.16 kB` | **PASS** |
| External 3D Textures / Models | `<= 2.5 MB` (Low) / `<= 6 MB` (High) | `0 B` (100% procedural GLSL + geometry) | **PASS** |
| Critical Font (`Exo 2` WOFF2) | `<= 40.0 kB` | `0 B` (absent in offline cache; `HUMAN-ONLY` optional drop-in) | **HUMAN-ONLY** |

## 2. Draw Calls & Geometry Complexity (Static Analysis)
- **Fullscreen Composite Pass:** `1` draw call (`3` vertices, `gl.TRIANGLES`, `FULLSCREEN_VERT` + `COMPOSITE_FRAG`).
- **GPU-Driven Instanced Flow Silhouettes (`BIRD_INSTANCED_VERT`):** `1` instanced draw call (`2` triangles = `6` vertices per instance):
  - `HIGH`: `2,000` instances (`4,000` triangles, `2` total draw calls/frame)
  - `BALANCED`: `1,200` instances (`2,400` triangles, `2` total draw calls/frame)
  - `LOW`: `600` instances (`1,200` triangles, `2` total draw calls/frame)
  - `SIMPLE`: `0` WebGL draw calls (CSS/SVG stacked sections).
- **Per-frame CPU allocations:** `0` (uniforms and instance VBOs are pre-allocated at init).

## 3. Lab / Runtime / Mobile Metrics
| Check | Target | Status | Notes |
|---|---|---|---|
| Lighthouse Mobile (LCP, CLS, TBT, Perf, A11y, BP, SEO) | LCP <= 2.5s, Perf >= 80 / >= 90 | **UNVERIFIED** | `lighthouse` and headless `playwright`/`chromium` binaries are not installed in this offline environment. |
| Runtime FPS & p95 Frame Time (`HIGH`, `BALANCED`, `LOW`) | HIGH >= 55 fps / p95 <= 22 ms; BALANCED >= 45; LOW >= 30 | **UNVERIFIED** | Requires live GPU browser session; adaptive p95 controller unit-tested in `web/tests/northline.test.ts`. |
| 5-minute Heap Growth (< 5%) | < 5% | **UNVERIFIED** | Requires live browser memory profiler; zero per-frame allocations in `NorthlineCanvas.tsx` and full `gl.delete*` cleanup on unmount. |
| Real Mobile Device Testing | Phone & low-end laptop | **UNVERIFIED / HUMAN-ONLY** | Must be verified on physical devices by operator. |
