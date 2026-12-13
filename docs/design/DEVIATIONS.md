# Spec Deviations Log (`DEVIATIONS.md`)

Every deviation from the Northline 3D scroll specification is recorded here per the **Precedence Rule** (honesty, accessibility, privacy, licensing, and performance budgets override the visual spec).

| # | Spec Item | Deviation | Reason |
|---|---|---|---|
| 1 | `docs/design/SCENE_SPEC.md` input file | Reconstructed `SCENE_SPEC.md` from prompt brief | No external `SCENE_SPEC.md` existed in the repo at Phase 0. |
| 2 | `three.js`, `GSAP`, `Lenis` via jsDelivr CDN | Replaced with zero-dependency first-party WebGL2 engine, easing timeline, and smooth-scroll controller | Privacy (DPDP: zero third-party requests), strict CSP (`script-src 'self'`), offline build (packages absent from local npm cache), and GSAP licence avoidance. |
| 3 | `Exo 2` via Google Fonts CDN | Self-hosted `@font-face` declarations for `/fonts/exo2-*.woff2` with geometric sans-serif fallback | Privacy (zero third-party requests). WOFF2 files flagged `HUMAN-ONLY` as they are absent from the offline cache. |
| 4 | CloudFront/higgs textures (`sky`, `moon`, `dawn-matte`, `crystal`) & GitHub `sky-creatures-models` | Replaced with procedural GLSL shaders and procedural instanced wing-flap geometry | Asset Licence Gate: external URLs have `UNKNOWN` licence and hotlinking is forbidden. |
| 5 | Snow-goose migration narrative & "Northline Migration" branding | Replaced with ChainGuard-TRACE Bitcoin risk-lead copy (`CONTENT_MAP.md`) | Honesty rule: snow-goose study is fiction for this project; birds remain a pure visual metaphor for transaction flows. |
| 6 | Mandatory audio loader ("Click anywhere to enable audio") | Audio is off by default, non-blocking, optional toggle in controls | Accessibility & UX: never gate content behind an audio prompt. |
| 7 | `2600vh` scroll lock & unconditional smooth-scroll hijack | Intro lock removed (`0 ms` trap); smooth scroll disabled on touch and `prefers-reduced-motion`; Simple view stacked fallback | Accessibility (WCAG 2.2 AA), keyboard/anchor/find-in-page support, and mobile usability. |
| 8 | CPU per-frame matrices for 2,000 birds | Moved vortex & shoal path-following math into GLSL vertex shader using a procedural DataTexture + per-instance phase attributes | Performance budget: avoids 2,000 matrix allocations/uploads per frame on CPU. |
| 9 | Unconditional full post-processing & fluid sim | Scaled by capability tier (`HIGH`, `BALANCED`, `LOW`, `SIMPLE`) with adaptive p95 frame-time downscaling | Performance budget: ensures >= 30 fps on integrated/mobile GPUs and <= 22 ms p95 on HIGH. |
