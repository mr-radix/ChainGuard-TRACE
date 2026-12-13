# Design Assets & Licence Gate (`DESIGN_ASSETS.md`)

All external third-party textures, 3D models, CDNs, and uncached packages from the original Northline spec are **blocked** under the Asset Licence Gate until a redistribution-permitting licence is verified. Everything shipped in ChainGuard-TRACE is either locally bundled from the verified package cache or generated procedurally in-memory / at build time.

| Asset / Dependency | Spec Source | Status | Licence & Provenance | Redistribution / Modification | SHA-256 / Notes |
|---|---|---|---|---|---|
| `sky` texture (`images.higgs.ai` / CloudFront) | Northline spec | **REPLACED (Procedural)** | `UNKNOWN` (blocked) | Not permitted without proof | Replaced by GLSL FBM overcast winter sky shader (`web/src/northline/shaders.ts`) |
| `moon` texture (`images.higgs.ai` / CloudFront) | Northline spec | **REPLACED (Procedural)** | `UNKNOWN` (blocked) | Not permitted without proof | Replaced by GLSL procedural cratered silver moon shader (`web/src/northline/shaders.ts`) |
| `dawn-matte` texture (`images.higgs.ai` / CloudFront) | Northline spec | **REPLACED (Procedural)** | `UNKNOWN` (blocked) | Not permitted without proof | Replaced by GLSL frozen-lake noise + horizon specular shader (`web/src/northline/shaders.ts`) |
| `crystal` sprites (`images.higgs.ai` / CloudFront) | Northline spec | **REPLACED (Procedural)** | `UNKNOWN` (blocked) | Not permitted without proof | Replaced by procedural SDF crystal point-sprite shader (`web/src/northline/shaders.ts`) |
| 4 bird models (`MahumSamar/sky-creatures-models`) | Northline spec | **REPLACED (Procedural)** | `UNKNOWN` (blocked) | Not permitted without proof | Replaced by procedural 6-triangle wing-flap bird silhouette geometry + GPU vertex-shader path following (`web/src/northline/geometry.ts`) |
| `three.js` | Northline spec (jsDelivr CDN) | **REPLACED (First-Party WebGL2)** | N/A (not in offline npm cache; hotlinking forbidden) | First-party project licence | Replaced by zero-dependency tree-shaken WebGL2 engine (`web/src/northline/`) |
| `GSAP` & `CustomEase` | Northline spec (jsDelivr CDN) | **REPLACED (First-Party Timeline)** | GSAP Standard License restricts certain commercial/SaaS uses; not in offline cache | First-party project licence | Replaced by deterministic pure-TS easing & scroll-progress engine (`web/src/northline/scrollMap.ts`) |
| `Lenis` | Northline spec (jsDelivr CDN) | **REPLACED (First-Party Smooth Scroll)** | N/A (not in offline npm cache) | First-party project licence | Replaced by lightweight non-touch, reduced-motion-safe RAF smooth scroll (`web/src/northline/smoothScroll.ts`) |
| `Exo 2` font (`300`, `400`, `500`) | Google Fonts CDN | **PENDING HUMAN-ONLY WOFF2** | SIL Open Font License 1.1 (OFL) when self-hosted | Permitted under SIL OFL 1.1 | Not in offline cache; CSS declares `@font-face` for `/fonts/exo2-{300,400,500}.woff2` with `font-display: swap` and system geometric sans fallback (zero 404s / zero external requests) |
| `react` / `react-dom` (`19.0.0`) | `web/package.json` | **BUNDLED (Local)** | MIT License (Facebook / Meta) | Permitted | Verified in `web/node_modules/react/LICENSE` |
| Static landing poster (`public/poster-northline.svg`) | Progressive enhancement | **GENERATED (First-Party)** | First-party SVG | Permitted | Recorded in build output; zero external refs |
