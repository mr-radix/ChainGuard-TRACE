# Hyperframes Composition Brief: ChainGuard

## Objective

Create a 22-second cinematic launch-style brag video for ChainGuard, a multi-chain cryptocurrency threat-detection and forensic-tracing platform.

## Output

- Composition directory: `brag-output/composition/`
- Rendered video: `brag-output/brag.mp4`
- Format: landscape — 1920x1080
- Duration: 22 seconds

## Source Material

- Project root: `/home/mrradix/Projects/ChainGuard`
- Primary files read: `deployment/website/src/index.html`, `deployment/website/src/styles.css`, `deployment/website/src/app.js`, `README.md`
- Product name: ChainGuard
- Tagline / strongest claim: Multi-Chain Threat Detection & Forensic Tracing Platform
- Key UI or visual moment to recreate: the Address Analysis & Threat Scanner → high-risk result → UTXO Fund-Flow & Peel-Chain Obfuscation Visualizer → Evidence Fusion Report.
- Copy that must appear verbatim:
  - `Public ledger. Hidden intent.`
  - `HIGH RISK`
  - `Locky Ransomware`
  - `Trace the flow. Defend the chain.`

## Creative Direction

- Tone preset: cinematic
- Creative direction: a precise cyber-forensics trailer
- Interpretation: confident, crisp and readable—not noisy—using danger red to surface the threat and green/cyan only as supporting analytical signals.
- Angle: Follow a suspicious wallet from input to explainable outcome. The product’s differentiator is evidence-backed tracing, not an abstract AI claim.
- Hook: a lone wallet node on ChainGuard’s grid reveals `Public ledger. Hidden intent.` before the shield locks.
- Outro / punchline: a fused graph becomes the ChainGuard shield under `Trace the flow. Defend the chain.`
- Avoid:
  - Generic SaaS language
  - Abstract filler visuals
  - Unrelated visual redesign

## Visual Identity

- Background: `#03050a`
- Text: `#f8fafc`
- Accent: `#ff0055`; supporting `#00f5a0` and `#00f2fe`
- Display font: Outfit (use a clean local/system fallback if unavailable)
- Body font: JetBrains Mono (use a monospace fallback if unavailable)
- Visual references from the project: near-black moving grid, glass panels, red risk badge with halo, cyan/green signal details, white graph particles, and the shield mark.

## Storyboard

Use `brag-output/brag-plan.md` as the creative contract.

Scene summary:

1. Hidden Intent — 3.0s — lone wallet, red trace, shield, hook text.
2. Scan the Address — 4.0s — real scanner recreation: BTC sample, XGBoost selection, Analyze Address click.
3. Risk Signal — 4.5s — `94.8%`, `HIGH RISK`, and `Locky Ransomware` settle as the red progress bar completes.
4. Follow the Flow — 5.5s — actual peel-chain graph with labeled hops, white flow particles, mixing pool, and ransomware sink.
5. Evidence That Explains Itself — 3.5s — XGBoost, GraphSAGE, and behavioral cards merge into one high-risk forensic report.
6. Guard the Chain — 1.5s — final red shield and `Trace the flow. Defend the chain.`

## Audio

- Audio role: cinematic support with sparse professional accents
- Audio arc: anticipation → controlled escalation on risk → investigative pulse through graph trace → calm final lockup
- Music: `assets/music/happy-beats-business-moves-vol-11-by-ende-dot-app.mp3`
- Music treatment: volume around 0.34; start at 0, lift naturally on the scanner result, fade over final 0.7s
- Music cue guidance: bundled preset `/home/mrradix/.codex/skills/brag/assets/music/cues/happy-beats-business-moves-vol-11-by-ende-dot-app.music-cues.json`, 114.84 BPM. Major candidates: 1.60s, 5.80s, 17.91s. Graph hop accents: 10.54s, 11.06s, 11.60s; full labels must remain held afterwards.
- Audio-reactive treatment: subtle; the red hero glow and node auras may breathe with music energy. No waveform/equalizer implementation.
- Audio-coupled moments:
  - Scanner button press — `assets/sfx/interface/click_003.ogg`
  - High-risk landing — restrained reveal accent
  - Graph hops — soft drop accents
  - Final shield — `assets/sfx/impact/impactBell_heavy_000.ogg`
- SFX selection guidance: select exact timing/volume after animation. Favor lower high-frequency-risk choices for UI moments and keep the palette minimal.
- SFX analysis guidance: `/home/mrradix/.codex/skills/brag/assets/sfx/sfx-analysis.md`
- Exact SFX choice: implementation may choose filenames/timestamps/density.
- Audio files: local assets are in `brag-output/composition/assets/`.

## Hyperframes Instructions

Build with current Hyperframes conventions and run `npx hyperframes check` with zero errors before render.

Requirements:

- Recreate real ChainGuard UI and copy, especially the scanner, high-risk result, graph tracing, and evidence fusion flow.
- Keep all text readable, using fast entrances and adequate settled holds.
- Keep duration in 15–25 seconds (target 22s).
- Include the planned music/SFX layer.
- Let audio improve existing glow/depth only; do not add generic audio visualizer motifs.
- Beat-lock major moments only when it preserves readability; mark major and sequential beat locks in source comments.
