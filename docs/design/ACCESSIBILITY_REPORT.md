# Northline Accessibility Report (`ACCESSIBILITY_REPORT.md`)

**Target Standard:** WCAG 2.2 AA

## 1. Automated & Code-Level Controls Implemented
- **Semantic DOM & Progressive Enhancement:** Full landing copy (`one <h1>`, ordered `<h2>`/`<h3>`, real links and buttons) lives in `LandingPage.tsx` and `<noscript>` in `web/index.html`. WebGL `<canvas>` has `aria-hidden="true"` and is paired with descriptive `alt` text on `/poster-northline.svg`.
- **Skip Link & Focus Management:** `.skip-link` jumps directly to `#main-content`; `:focus-visible` uses a high-contrast `2px solid #eeeff2` outline with `3px` offset.
- **ARIA Live Announcements:** A polite `aria-live="polite"` region announces scene transitions (`Scene 1`..`Scene 4`) only when `activeScene` changes, never per frame.
- **Contrast Scrims:** All text over the WebGL canvas sits inside `.nl-scrim` (`rgba(14, 13, 15, 0.72)` + text-shadow), and `@media (prefers-contrast: more)` raises scrim opacity to `0.94` and disables film grain.
- **Reduced Motion & Simple View:** `prefers-reduced-motion: reduce`, `Save-Data`, missing WebGL2, or manual `Simple view` toggle automatically switch the landing page to stacked 2D sections with zero scroll hijacking.
- **No Scroll Trap / Keyboard Access:** Zero intro scroll lock (`0 ms`). Scene anchor links (`Overview`, `Principles`, `Shift & Evidence`, `Tools`) allow direct keyboard jumping across the `2600vh` stage.
- **Touch Targets:** Primary `.btn` controls enforce `min-height: 44px`.
- **Non-Color-Only Status & Charts:** Status badges pair shape/icon (`◇`) + text + permitted warm accents (`#d4b483` sand, `#c98b8b` muted rose). Data visualizations avoid blue, green, and teal.
- **Light Theme for Docs/Paper/Print:** Non-landing views respect `prefers-color-scheme: light` and provide a manual Light/Dark toggle plus `@media print` rules.

## 2. Verification Status
| Check | Result | Notes |
|---|---|---|
| Static semantic structure, skip link, aria-hidden canvas, reduced-motion & contrast CSS | **PASS** | Verified in `LandingPage.tsx`, `App.tsx`, `tokens.css`, `global.css`, `index.html`. |
| Automated browser axe-core / contrast pixel capture across scroll positions | **UNVERIFIED** | Headless browser (`playwright` / `chromium`) not installed in offline environment. |
| Screen-reader & physical mobile keyboard/touch walkthrough | **HUMAN-ONLY** | Operator verification required on target devices. |
