# ChainGuard-TRACE Design System (`DESIGN_SYSTEM.md`)

## 1. Color Tokens (`web/src/styles/tokens.css`)
- **Primary Dark Canvas (Northline Graphite):**
  - `--bg`: `#0e0d0f` (Vignette / Deep Graphite)
  - `--surface`: `#1f1d1f` (Dark Graphite Card)
  - `--surface-alt`: `#282528` (Elevated / Subtle Input Surface)
  - `--fg`: `#eeeff2` (Ink — primary text)
  - `--fg-silver`: `#d3d5db` (Silver — secondary headings / highlights)
  - `--fg-muted`: `#9a9ba7` (Cool Grey — metadata / labels, >= 4.5:1 on `#0e0d0f`)
  - `--hairline`: `#5d585b` (Warm Grey — **decorative hairlines/borders only; never used for text**)
- **Permitted Warm Status Accents (never blue, green, or teal in charts/status):**
  - `--accent-sand`: `#d4b483` (Sand — caution / abstention / highlight)
  - `--accent-rose`: `#c98b8b` (Muted Rose — negative result / shift alert / error)
  - `--accent-silver`: `#d3d5db` (Silver — evaluated / neutral active)
- **Light Theme (Non-landing Docs / Paper / Print via `prefers-color-scheme: light` or manual toggle):**
  - `--bg`: `#f4f4f6`, `--surface`: `#ffffff`, `--fg`: `#161518`, `--fg-muted`: `#4c4d57`, `--hairline`: `#d3d5db`.

## 2. Typography
- **Font Family:** `"Exo 2", system-ui, -apple-system, "Segoe UI", Roboto, sans-serif` (weights `300`, `400`, `500`).
- **Monospace:** `ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace`.
- **Root Scale:** Responsive `rem` scale (`16px` base; `clamp(2rem, 5vw, 4.25rem)` for Hero `h1` at weight `300`, tight `-0.02em` tracking).
- **Kickers:** `0.75rem`, uppercase, `0.16em` letter-spacing, `--fg-muted`.

## 3. Components & Patterns
- **Pill Buttons (`.btn`, `.btn-pill`):** `border-radius: 9999px`, `1px solid rgba(211, 213, 219, 0.28)`, `min-height: 44px` touch target, subtle hover luminance shift.
- **Hairline Dividers (`.hairline`):** `1px` height, `linear-gradient(90deg, transparent, #5d585b, transparent)`.
- **Cards (`.card`):** Flat graphite `#1f1d1f` (or translucent `rgba(31, 29, 31, 0.84)`), `1px solid rgba(211, 213, 219, 0.14)`, no heavy drop shadows.
- **Evaluation Cards (`.eval-card`):** Displays metric name, value, 95% CI / std, base rate, seed count, evaluation period, split caveats, and `what_it_does_not_mean`.
- **Status Chips (`.chip`):** Always paired with shape/icon + text label + warm accent (`sand` or `rose` or `silver`) — never color alone.
- **Data Visualizations:** Silver monochrome (`#eeeff2`, `#d3d5db`, `#9a9ba7`) with solid vs dashed line styles and distinct point markers (`circle`, `square`, `diamond`), plus `sand` / `rose` for threshold/shift markers. Zero blue, green, or teal.
- **Banners:** Slim `DEMO, NOT LAUNCHED` banner under header; `AttributionBanner` (Elliptic CC BY-NC-ND 4.0) on dataset-derived pages; `ReliabilityBanner` (Live Model disabled per D-25).
