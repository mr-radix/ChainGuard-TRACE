#!/usr/bin/env python3
"""Generate the ChainGuard-TRACE Media & Brand Kit PDF (vector graphics via matplotlib PdfPages)."""

from pathlib import Path
import numpy as np
from matplotlib.backends.backend_pdf import PdfPages
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, Ellipse, FancyBboxPatch, PathPatch, Polygon
from matplotlib.path import Path as MplPath

OUT_PDF = Path("web/public/downloads/chainguard-trace-media-kit.pdf")


def draw_emblem(ax, cx: float, cy: float, size: float, theme: str = "dark", stamp: bool = False) -> None:
    """Draw the Black Hole + Spiral Galaxy + Network emblem in vector coordinates."""
    s = size / 64.0
    x0 = cx - size / 2.0
    y0 = cy - size / 2.0

    def tx(x):
        return x0 + x * s

    def ty(y):
        # Flip SVG Y (0 top -> 64 bottom) to matplotlib Y
        return y0 + (64.0 - y) * s

    if theme == "dark":
        bg = "#0e0d0f"
        border = "#5d585b"
        arm1 = "#d3d5db"
        arm2 = "#9a9ba7"
        ring = "#d4b483"
        net = "#eeeff2"
        core_fill = "#050507"
        core_edge = "#eeeff2"
    else:
        bg = "#ffffff"
        border = "#c7cad4"
        arm1 = "#25272e"
        arm2 = "#4a4d57"
        ring = "#855e1a"
        net = "#111216"
        core_fill = "#111216"
        core_edge = "#ffffff"

    if stamp:
        ax.add_patch(Circle((cx, cy), 30 * s, facecolor=bg, edgecolor=net, linewidth=1.4, linestyle=(0, (3, 2))))
        ax.add_patch(Circle((cx, cy), 26 * s, facecolor="none", edgecolor=border, linewidth=0.8))
    else:
        ax.add_patch(
            FancyBboxPatch(
                (x0, y0),
                size,
                size,
                boxstyle=f"round,pad=0,rounding_size={14 * s}",
                facecolor=bg,
                edgecolor=border,
                linewidth=1.2,
            )
        )

    # Spiral arms (cubic Beziers)
    p1 = MplPath(
        [(tx(16), ty(42)), (tx(12), ty(26)), (tx(24), ty(12)), (tx(42), ty(14)), (tx(50), ty(15)), (tx(54), ty(22)), (tx(50), ty(30))],
        [MplPath.MOVETO, MplPath.CURVE4, MplPath.CURVE4, MplPath.CURVE4, MplPath.CURVE4, MplPath.CURVE4, MplPath.CURVE4],
    )
    ax.add_patch(PathPatch(p1, facecolor="none", edgecolor=arm1, linewidth=1.8, capstyle="round"))

    p2 = MplPath(
        [(tx(48), ty(22)), (tx(52), ty(38)), (tx(40), ty(52)), (tx(22), ty(50)), (tx(14), ty(49)), (tx(10), ty(42)), (tx(14), ty(34))],
        [MplPath.MOVETO, MplPath.CURVE4, MplPath.CURVE4, MplPath.CURVE4, MplPath.CURVE4, MplPath.CURVE4, MplPath.CURVE4],
    )
    ax.add_patch(PathPatch(p2, facecolor="none", edgecolor=arm2, linewidth=1.8, capstyle="round"))

    # Tilted accretion ring
    ax.add_patch(Ellipse((cx, cy), width=44 * s, height=16 * s, angle=22, facecolor="none", edgecolor=ring, linewidth=1.8))

    # Network links
    ax.plot([tx(16), tx(22), tx(42)], [ty(42), ty(18), ty(14)], color=net, linewidth=1.1, linestyle="--", alpha=0.75)
    ax.plot([tx(48), tx(42), tx(22)], [ty(22), ty(46), ty(50)], color=net, linewidth=1.1, linestyle="--", alpha=0.75)

    for nx, ny, r, col in [
        (16, 42, 2.7, net),
        (22, 18, 2.3, ring),
        (42, 14, 2.7, net),
        (48, 22, 2.5, net),
        (42, 46, 2.3, ring),
        (22, 50, 2.5, net),
    ]:
        ax.add_patch(Circle((tx(nx), ty(ny)), r * s, facecolor=col, edgecolor="none"))

    ax.add_patch(Circle((cx, cy), 8.2 * s, facecolor=core_fill, edgecolor=core_edge, linewidth=1.5))


def draw_tool_icon(ax, cx: float, cy: float, size: float, tool_id: str) -> None:
    """Draw a vector tool icon inspired by the Black Hole + Galaxy + Network emblem."""
    s = size / 48.0
    x0 = cx - size / 2.0
    y0 = cy - size / 2.0

    def tx(x):
        return x0 + x * s

    def ty(y):
        return y0 + (48.0 - y) * s

    fg = "#eeeff2"
    silver = "#d3d5db"
    muted = "#9a9ba7"
    warn = "#d4b483"
    danger = "#c98b8b"
    bg = "#0e0d0f"
    surf = "#1f1d1f"

    ax.add_patch(
        FancyBboxPatch(
            (x0, y0),
            size,
            size,
            boxstyle=f"round,pad=0,rounding_size={11 * s}",
            facecolor=surf,
            edgecolor="#5d585b",
            linewidth=1.1,
        )
    )
    # Shared subtle spiral orbit
    orbit = MplPath([(tx(10), ty(32)), (tx(8), ty(20)), (tx(17), ty(9)), (tx(30), ty(10))], [MplPath.MOVETO, MplPath.CURVE4, MplPath.CURVE4, MplPath.CURVE4])
    ax.add_patch(PathPatch(orbit, facecolor="none", edgecolor=muted, linewidth=1.0, alpha=0.45))

    if tool_id == "benchmark":
        ax.add_patch(Ellipse((cx, cy), 28 * s, 11 * s, angle=22, facecolor="none", edgecolor=warn, linewidth=1.4))
        ax.add_patch(Circle((cx, cy), 5.5 * s, facecolor=bg, edgecolor=fg, linewidth=1.4))
        ax.add_patch(Circle((tx(13), ty(30)), 2.2 * s, facecolor=fg))
        ax.add_patch(Circle((tx(35), ty(18)), 2.2 * s, facecolor=warn))
    elif tool_id == "model-lab":
        ax.plot([tx(11), tx(19), tx(27), tx(36)], [ty(32), ty(20), ty(23), ty(13)], color=fg, linewidth=1.6)
        ax.plot([tx(11), tx(21), tx(28), tx(37)], [ty(28), ty(26), ty(33), ty(31)], color=warn, linewidth=1.4, linestyle="--")
        ax.add_patch(Circle((tx(19), ty(20)), 2.3 * s, facecolor=fg))
        ax.add_patch(Circle((tx(28), ty(33)), 2.3 * s, facecolor=warn))
    elif tool_id == "break-it":
        th1 = np.linspace(np.deg2rad(25), np.deg2rad(180), 40)
        th2 = np.linspace(np.deg2rad(205), np.deg2rad(355), 40)
        ax.plot(cx + 11 * s * np.cos(th1), cy + 11 * s * np.sin(th1), color=fg, linewidth=1.6)
        ax.plot(cx + 11 * s * np.cos(th2), cy + 11 * s * np.sin(th2), color=danger, linewidth=1.6)
        ax.plot([tx(24), tx(22), tx(27), tx(23)], [ty(14), ty(23), ty(25), ty(35)], color=warn, linewidth=1.6)
    elif tool_id == "rows":
        for ry, w, col, ls in [(14, 24, fg, "-"), (22, 24, warn, "--"), (30, 16, muted, "-")]:
            ax.add_patch(FancyBboxPatch((tx(12), ty(ry + 5)), w * s, 5 * s, boxstyle=f"round,pad=0,rounding_size={1.5*s}", facecolor="none", edgecolor=col, linewidth=1.3, linestyle=ls))
        ax.add_patch(Circle((tx(34), ty(32.5)), 2.4 * s, facecolor=warn))
    elif tool_id == "graph":
        for x1, y1, x2, y2 in [(15, 17, 24, 24), (24, 24, 33, 16), (24, 24, 18, 34), (24, 24, 34, 33)]:
            ax.plot([tx(x1), tx(x2)], [ty(y1), ty(y2)], color=muted, linewidth=1.3)
        for nx, ny, col in [(15, 17, fg), (33, 16, fg), (18, 34, muted), (34, 33, muted)]:
            ax.add_patch(Circle((tx(nx), ty(ny)), 2.4 * s, facecolor=col))
        ax.add_patch(Circle((cx, cy), 3.6 * s, facecolor=bg, edgecolor=warn, linewidth=1.5))
    elif tool_id == "heuristics":
        ax.plot([tx(12), tx(21), tx(31)], [ty(24), ty(24), ty(15)], color=fg, linewidth=1.5)
        ax.plot([tx(21), tx(34)], [ty(24), ty(24)], color=fg, linewidth=1.5)
        ax.plot([tx(21), tx(31)], [ty(24), ty(33)], color=fg, linewidth=1.5)
        ax.add_patch(Circle((tx(12), ty(24)), 2.3 * s, facecolor=fg))
        ax.add_patch(Circle((tx(21), ty(24)), 3.0 * s, facecolor=warn))
        for nx, ny in [(31, 15), (34, 24), (31, 33)]:
            ax.add_patch(Circle((tx(nx), ty(ny)), 2.2 * s, facecolor=silver))
    elif tool_id == "live":
        ax.add_patch(Circle((cx, cy), 12 * s, facecolor="none", edgecolor=muted, linewidth=1.3, linestyle="--"))
        ax.add_patch(Circle((cx, cy), 7 * s, facecolor="none", edgecolor=warn, linewidth=1.5))
        ax.add_patch(Circle((cx, cy), 2.8 * s, facecolor=fg))
    elif tool_id == "api-sandbox":
        ax.plot([tx(18), tx(12), tx(18)], [ty(16), ty(24), ty(32)], color=fg, linewidth=1.6)
        ax.plot([tx(30), tx(36), tx(30)], [ty(16), ty(24), ty(32)], color=fg, linewidth=1.6)
        ax.add_patch(Circle((cx, cy), 3.2 * s, facecolor=warn))
    elif tool_id == "methodology":
        ax.add_patch(Circle((cx, cy), 12.5 * s, facecolor="none", edgecolor=fg, linewidth=1.4, linestyle=(0, (2.5, 2))))
        ax.plot([tx(18), tx(22), tx(31)], [ty(24), ty(28), ty(19)], color=warn, linewidth=1.9)


def new_page():
    fig = plt.figure(figsize=(8.27, 11.69))  # A4
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 141.4)
    ax.axis("off")
    fig.patch.set_facecolor("#0e0d0f")
    ax.set_facecolor("#0e0d0f")
    return fig, ax


def main() -> None:
    OUT_PDF.parent.mkdir(parents=True, exist_ok=True)
    with PdfPages(OUT_PDF) as pdf:
        # ---------------- PAGE 1: BRAND & LOGOS ----------------
        fig, ax = new_page()
        ax.text(6, 134, "CHAINGUARD-TRACE · BRAND, ICON & DESIGN KIT", color="#9a9ba7", fontsize=8.5, fontweight="bold")
        ax.text(6, 128.5, "Visual Identity & Media Kit", color="#eeeff2", fontsize=22, fontweight="light")
        ax.text(6, 124.2, "v0.1.1-trace · Author: Mr Radix · Non-Commercial Bitcoin Risk Research Demo", color="#d4b483", fontsize=9.5)
        ax.plot([6, 94], [121.5, 121.5], color="#5d585b", linewidth=0.8)

        ax.text(6, 116.5, "1. PRIMARY EMBLEM & THEME VARIANTS", color="#d3d5db", fontsize=11, fontweight="bold")
        ax.text(6, 112.5, "The emblem combines a Black Hole core (risk gravity), Spiral Galaxy arms (temporal flow), and Network nodes (Bitcoin graph).", color="#9a9ba7", fontsize=9)

        cards = [
            (21, 90, "dark", False, "Dark Mode Badge", "logo-icon.svg · #0e0d0f"),
            (50, 90, "light", False, "Light & Print Badge", "logo-icon-light.svg · #ffffff"),
            (79, 90, "dark", True, "Verification Stamp", "Paper / PDF / Docs Seal"),
        ]
        for x, y, th, st, title, sub in cards:
            ax.add_patch(FancyBboxPatch((x - 13, y - 16), 26, 30, boxstyle="round,pad=0,rounding_size=2", facecolor="#1f1d1f", edgecolor="#5d585b", linewidth=0.9))
            draw_emblem(ax, x, y + 2, 16, theme=th, stamp=st)
            ax.text(x, y - 10, title, color="#eeeff2", fontsize=9.5, fontweight="bold", ha="center")
            ax.text(x, y - 13.5, sub, color="#9a9ba7", fontsize=7.8, ha="center")

        ax.text(6, 67, "2. WORDMARK & USAGE RULES", color="#d3d5db", fontsize=11, fontweight="bold")
        ax.add_patch(FancyBboxPatch((6, 48), 88, 16, boxstyle="round,pad=0,rounding_size=2", facecolor="#1f1d1f", edgecolor="#5d585b", linewidth=0.9))
        draw_emblem(ax, 15, 56, 9, theme="dark", stamp=False)
        ax.text(22, 55.2, "CHAINGUARD", color="#eeeff2", fontsize=14, fontweight="bold")
        ax.add_patch(FancyBboxPatch((47, 53.6), 13, 4.8, boxstyle="round,pad=0,rounding_size=2.2", facecolor="#2c241b", edgecolor="#d4b483", linewidth=0.9))
        ax.text(53.5, 55.3, "TRACE", color="#d4b483", fontsize=9, fontweight="bold", ha="center")

        rules = [
            "• Minimum Sizes: 16x16px (favicon), 28px (header navigation), 40px (Paper / PDF stamp).",
            "• Clear Space: Keep >= 25% of emblem width clear on all sides; never stretch or recolor with blue/green/teal.",
            "• Standing Non-Claims: Outputs are calibrated leads for human review, never findings of fact, identity, or guilt.",
            "• Zero External Assets: All SVGs and WebGL2 shaders are first-party and self-hosted (DPDP-by-design).",
        ]
        for idx, line in enumerate(rules):
            ax.text(6, 40 - idx * 5.2, line, color="#d3d5db", fontsize=9)

        ax.text(6, 8, "ChainGuard-TRACE Media Kit · Page 1 of 3 · Author: Mr Radix", color="#9a9ba7", fontsize=8)
        pdf.savefig(fig)
        plt.close(fig)

        # ---------------- PAGE 2: ALL 9 TOOL ICONS ----------------
        fig, ax = new_page()
        ax.text(6, 134, "CHAINGUARD-TRACE · TOOL ICON SUITE", color="#9a9ba7", fontsize=8.5, fontweight="bold")
        ax.text(6, 128.5, "Playground & Forensics Tool Icons", color="#eeeff2", fontsize=20, fontweight="light")
        ax.plot([6, 94], [124.5, 124.5], color="#5d585b", linewidth=0.8)

        tools = [
            ("benchmark", "Benchmark Explorer", "Elliptic", "Inspect Elliptic transactions, calibrated risk, abstention reasons, drift status, and feature attribution."),
            ("model-lab", "Model Lab", "H1-H4", "Side-by-side Evaluation Cards, step-43 shift chart, rolling windows, and risk-coverage."),
            ("break-it", "\"Break it\" Labs", "Interactive", "Time Machine (step-43 collapse), Missing-Data Lab (E15), and Calibration Lab (E7)."),
            ("rows", "Try Your Own Data (Rows)", "Ephemeral", "Score CSV/pasted rows in the benchmark feature schema with OOD abstention."),
            ("graph", "GraphSAGE (Comparison)", "Comparison", "Lower-performing comparison model (H1 negative); graph upload deferred."),
            ("heuristics", "Pattern Lab (Heuristics)", "Pattern status", "Test peel-chain, fan-in/out, and taint policies on synthetic or small graphs."),
            ("live", "Live On-Chain Check", "Facts only", "Validate Bitcoin tx/address, Esplora facts, pattern status, and public-list matches."),
            ("api-sandbox", "API Sandbox", "REST API", "Run anonymous REST requests (/health, /v1/models, /v1/heuristics) directly."),
            ("methodology", "Methodology & Governance", "Protocol", "Protocol splits, known limitations, manifest reconciliation, and privacy summary."),
        ]

        for idx, (tid, title, tag, desc) in enumerate(tools):
            col = idx % 3
            row = idx // 3
            cx = 20 + col * 30
            cy = 104 - row * 34
            ax.add_patch(FancyBboxPatch((cx - 13.5, cy - 14), 27, 29, boxstyle="round,pad=0,rounding_size=2", facecolor="#1f1d1f", edgecolor="#5d585b", linewidth=0.8))
            draw_tool_icon(ax, cx - 7, cy + 7.5, 9.5, tid)
            ax.text(cx + 0.5, cy + 9, tag, color="#d4b483", fontsize=7.5, fontweight="bold")
            ax.text(cx - 11.5, cy - 1.5, title, color="#eeeff2", fontsize=8.8, fontweight="bold")
            # Wrap description cleanly
            words = desc.split()
            lines, cur = [], ""
            for w in words:
                if len(cur) + len(w) + 1 <= 29:
                    cur = f"{cur} {w}".strip()
                else:
                    lines.append(cur)
                    cur = w
            if cur:
                lines.append(cur)
            for li, ltxt in enumerate(lines[:3]):
                ax.text(cx - 11.5, cy - 5.5 - li * 3.4, ltxt, color="#9a9ba7", fontsize=7.2)

        ax.text(6, 8, "ChainGuard-TRACE Media Kit · Page 2 of 3 · Author: Mr Radix", color="#9a9ba7", fontsize=8)
        pdf.savefig(fig)
        plt.close(fig)

        # ---------------- PAGE 3: FULL DESIGN SYSTEM ----------------
        fig, ax = new_page()
        ax.text(6, 134, "CHAINGUARD-TRACE · DESIGN SYSTEM", color="#9a9ba7", fontsize=8.5, fontweight="bold")
        ax.text(6, 128.5, "Tokens, Typography & Accessibility", color="#eeeff2", fontsize=20, fontweight="light")
        ax.plot([6, 94], [124.5, 124.5], color="#5d585b", linewidth=0.8)

        ax.text(6, 119, "1. COLOR TOKENS (GRAPHITE, SILVER & WARM ACCENTS — ZERO BLUE/GREEN/TEAL)", color="#d3d5db", fontsize=10, fontweight="bold")
        swatches = [
            ("#0e0d0f", "Vignette BG", "#0e0d0f"),
            ("#1f1d1f", "Dark Surface", "#1f1d1f"),
            ("#eeeff2", "Ink (Text)", "#eeeff2"),
            ("#d3d5db", "Silver", "#d3d5db"),
            ("#9a9ba7", "Cool Grey", "#9a9ba7"),
            ("#5d585b", "Hairline Only", "#5d585b"),
            ("#d4b483", "Sand (Warn)", "#d4b483"),
            ("#c98b8b", "Rose (Alert)", "#c98b8b"),
            ("#f6f7fa", "Light Canvas", "#f6f7fa"),
            ("#111216", "Light Ink", "#111216"),
        ]
        for idx, (hx, name, code) in enumerate(swatches):
            col = idx % 5
            row = idx // 5
            sx = 7 + col * 18
            sy = 104 - row * 18
            ax.add_patch(FancyBboxPatch((sx, sy), 15.5, 8.5, boxstyle="round,pad=0,rounding_size=1.2", facecolor=hx, edgecolor="#9a9ba7", linewidth=0.7))
            ax.text(sx, sy - 3.2, name, color="#eeeff2", fontsize=8, fontweight="bold")
            ax.text(sx, sy - 6.2, code, color="#9a9ba7", fontsize=7.5)

        ax.text(6, 73, "2. TYPOGRAPHY & COMPONENT SPECIFICATIONS", color="#d3d5db", fontsize=10, fontweight="bold")
        specs = [
            "• Primary Typeface: Exo 2 (Weights 300 Light, 400 Regular, 500 Medium) + system geometric sans fallback.",
            "• Monospace: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas (used for hashes, IDs, metrics).",
            "• Hero Display (H1): clamp(2.1rem, 5vw, 4rem), weight 300, line-height 1.06, tracking -0.025em.",
            "• Kickers: 0.75rem uppercase, weight 500, letter-spacing 0.16em, color #9a9ba7.",
            "• Pill Buttons: border-radius 9999px, min-height 44px touch target, 1px hairline border.",
            "• Charts & Status: Silver monochrome with solid/dashed lines and distinct point markers; never color alone.",
            "• Privacy & Security (DPDP): Zero third-party requests, zero cookies/localStorage by default, strict CSP.",
            "• Performance Budgets: Initial JS <= 150 kB gzip, CSS <= 60 kB gzip, 3D WebGL2 chunk <= 700 kB gzip.",
        ]
        for idx, line in enumerate(specs):
            ax.text(6, 66.5 - idx * 5.6, line, color="#d3d5db", fontsize=8.8)

        ax.text(6, 8, "ChainGuard-TRACE Media Kit · Page 3 of 3 · Author: Mr Radix", color="#9a9ba7", fontsize=8)
        pdf.savefig(fig)
        plt.close(fig)

    print(f"Generated {OUT_PDF} ({OUT_PDF.stat().st_size / 1024:.1f} kB)")


if __name__ == "__main__":
    main()
