# Northline 3D Scroll Design — Scene Specification (`SCENE_SPEC.md`)

> **Provenance Note:** No external `docs/design/SCENE_SPEC.md` file was present in the repository when Phase 0 began. This specification is reconstructed from the Northline design brief in the project prompt and serves as the visual and interaction source of truth for ChainGuard-TRACE, subject to the precedence rules in `DESIGN_PLAN.md` and `DEVIATIONS.md`.

## 1. Visual Identity & Tokens
- **Theme:** Graphite and silver winter atmosphere.
- **Palette:**
  - Ink (primary text): `#eeeff2`
  - Silver (secondary text / accents): `#d3d5db`
  - Cool Grey (muted labels / metadata): `#9a9ba7`
  - Dark Surface: `#1f1d1f`
  - Vignette / Deep Graphite Background: `#0e0d0f`
  - Warm Grey `#5d585b` is reserved strictly for non-text decorative hairlines/strokes (never for text).
  - Data visualizations avoid blue, green, and teal; use silver monochrome luminance, line style, shape, and labels, with two permitted warm accents: **Sand** (`#d4b483`) and **Muted Rose** (`#c98b8b`) for status, always paired with text and icons.
- **Typography:**
  - Primary family: `Exo 2` (weights `300` Light, `400` Regular, `500` Medium).
  - Uppercase kickers with wide letter-spacing (`0.14em`–`0.18em`), hairline horizontal rules (`linear-gradient` fade), pill buttons (`border-radius: 9999px`), subtle vignette and film grain.

## 2. Scroll Choreography (`2600vh` in 3D mode)
- **Scene 1 — Landing & Vortex (`0% – 25%`):**
  - Overcast winter sky shader, atmospheric depth fog, and a GPU-driven instanced flock (up to 2,000 procedural silhouettes) sweeping in a 3D vortex / figure-eight flow path (visual metaphor for Bitcoin transaction flows over time).
  - Title (`h1`), kicker, and intro line anchored over a contrast-safe scrim.
  - Optional fluid pointer ripple (HIGH/BALANCED tiers).
- **Transition 1 → 2 — Circle Reveal (`20% – 30%`):**
  - Expanding radial circle wipe shader revealing Scene 2.
- **Scene 2 — Moon & Core Principles (`25% – 52%`):**
  - Procedural cratered silver moon sphere with rim lighting and subtle parallax, drifting snow/ash particles, and curved flow-path silhouettes.
  - Introduces ChainGuard-TRACE, subtitle, Playground CTA, and the three core ideas (Calibration, Abstention, Evidence Trail).
- **Transition 2 → 3 — Tilted Wipe (`48% – 58%`):**
  - Diagonal tilted plane wipe shader transitioning from lunar graphite into the frozen dawn horizon.
- **Scene 3 — Frozen Dawn & Magnifier (`52% – 78%`):**
  - Procedural frozen-lake noise plane with specular silver horizon reflection and atmospheric mist.
  - Interactive/scroll-driven magnifier lens element ("Evidence record / traceable to source") and narrative on temporal shift after time step 43, linking to Evaluation Cards.
- **Transition 3 → 4 — Magnifier Lens Burst (`74% – 82%`):**
  - Radial lens-refraction expansion bursting from the magnifier into the final scene.
- **Scene 4 — Creature Pass & Closing (`78% – 100%`):**
  - Close-range instanced flow pass gliding past the camera with crystal sprite accents, staggered reveals for the four tools (`Benchmark Explorer`, `Model Lab`, `Pattern Lab`, `Live Check`), and closing CTA (`Try it, question it` with `Playground`, `Docs`, `Paper` pill buttons).

## 3. Post-Processing & Audio
- Chromatic aberration (subtle edge dispersion, tier-scaled), film grain (skipped in `prefers-reduced-motion` / `prefers-contrast`), soft vignette.
- Audio: off by default, optional user-gesture-gated Web Audio synthesizer (no auto-play, no loader gate).
