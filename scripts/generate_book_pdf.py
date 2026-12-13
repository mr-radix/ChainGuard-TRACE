#!/usr/bin/env python3
"""Generate the ChainGuard-TRACE 100+ Page Book-Style Full Project Documentation PDF in the Media Kit theme."""

from __future__ import annotations

import ast
import json
import subprocess
import textwrap
from pathlib import Path
from typing import Any

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.patches import FancyBboxPatch

from scripts.generate_media_kit_pdf import draw_emblem, draw_tool_icon

OUT_PDF = Path("web/public/downloads/chainguard-trace-book-documentation.pdf")

# Media Kit / Northline Palette
BG = "#0e0d0f"
BG_ALT = "#141316"
SURFACE = "#1f1d1f"
SURFACE_ALT = "#18161a"
BORDER = "#5d585b"
INK = "#eeeff2"
SILVER = "#d3d5db"
MUTED = "#9a9ba7"
SAND = "#d4b483"
ROSE = "#c98b8b"


def _git_head() -> str:
    try:
        return subprocess.check_output(["git", "rev-parse", "--short", "HEAD"], text=True).strip()
    except Exception:
        return "unknown"


def _load_facts() -> dict[str, Any]:
    p2 = json.loads(Path("experiments/phase2_baselines/manifest.json").read_text(encoding="utf-8"))
    p3 = json.loads(Path("experiments/phase3_graph_temporal/manifest.json").read_text(encoding="utf-8"))
    p4 = json.loads(Path("experiments/phase4_reliability/manifest.json").read_text(encoding="utf-8"))
    p5 = json.loads(Path("experiments/phase5_explain_actors/manifest.json").read_text(encoding="utf-8"))
    p6 = json.loads(Path("experiments/phase6_reporting/manifest.json").read_text(encoding="utf-8"))
    p7 = json.loads(Path("experiments/phase7_robustness/manifest.json").read_text(encoding="utf-8"))
    return {
        "head": _git_head(),
        "p2": p2,
        "p3": p3,
        "p4": p4,
        "p5": p5,
        "p6": p6,
        "p7": p7,
        "xgb_eng_ap": p2["e2_engineered"]["xgboost"]["ap_mean"],
        "xgb_nat_ap": p2["e2_native"]["xgboost"]["ap_mean"],
        "rf_eng_ap": p2["e2_engineered"]["random_forest"]["ap_mean"],
        "lr_nat_ap": p2["e2_native"]["logistic_regression"]["ap_mean"],
        "gs_ap": p3["e3_static_gnn"]["graphsage_2layer_both"]["ap_mean"],
        "gs_std": p3["e3_static_gnn"]["graphsage_2layer_both"]["ap_std"],
        "hyb_ap": p3["e6_hybrid_ablations"]["hybrid_full"]["ap_mean"],
        "hyb_std": p3["e6_hybrid_ablations"]["hybrid_full"]["ap_std"],
        "pre_ap": p2["e5_shift_analysis"]["xgboost"]["pre_shift_40_42"]["average_precision"],
        "post_ap": p2["e5_shift_analysis"]["xgboost"]["post_shift_43_49"]["average_precision"],
        "raw_ece": p4["e7_calibration"]["uncalibrated"]["pooled_ece"],
        "platt_ece": p4["e7_calibration"]["platt"]["pooled_ece"],
        "iso_ece": p4["e7_calibration"]["isotonic"]["pooled_ece"],
        "fus_f1": p4["e9_fusion"]["fused"]["f1"],
        "fus_ece": p4["e9_fusion"]["fused"]["ece"],
        "e10_rand": p5["e10_explanations"]["by_model"]["xgboost"]["mean_deletion_gap_vs_random"],
        "e10_glob": p5["e10_explanations"]["by_model"]["xgboost"]["mean_deletion_gap_vs_global"],
        "e11_prec": p5["e11_heuristics"]["fanout_ge_10"]["precision"],
        "e11_rec": p5["e11_heuristics"]["fanout_ge_10"]["recall"],
        "e13_ap": p5["e13_actors"]["models"]["xgboost"]["ap_mean"],
        "s1_unsup": p6["settings"]["S1_unconstrained"]["unsupported_claim_rate"],
        "s2_unsup": p6["settings"]["S2_retrieved_no_verifier"]["unsupported_claim_rate"],
        "s3_unsup": p6["settings"]["S3_retrieved_plus_verifier"]["unsupported_claim_rate"],
        "e15_clean": p7["robustness"]["clean"]["average_precision"],
        "e15_50": p7["robustness"]["missing_attrs_50pct"]["average_precision"],
    }


def _inspect_python_module(path: Path) -> dict[str, Any]:
    src = path.read_text(encoding="utf-8")
    tree = ast.parse(src)
    doc = ast.get_docstring(tree) or "No module docstring."
    classes: list[tuple[str, str, list[str]]] = []
    funcs: list[tuple[str, str]] = []
    for node in tree.body:
        if isinstance(node, ast.ClassDef):
            cdoc = (ast.get_docstring(node) or "").splitlines()[0] if ast.get_docstring(node) else ""
            methods = [m.name for m in node.body if isinstance(m, ast.FunctionDef) and not m.name.startswith("_")]
            classes.append((node.name, cdoc, methods[:10]))
        elif isinstance(node, ast.FunctionDef) and not node.name.startswith("_"):
            fdoc = (ast.get_docstring(node) or "").splitlines()[0] if ast.get_docstring(node) else ""
            args = [a.arg for a in node.args.args]
            sig = f"{node.name}({', '.join(args[:5])}{'...' if len(args) > 5 else ''})"
            funcs.append((sig, fdoc))
    return {
        "path": str(path),
        "lines": len(src.splitlines()),
        "doc": doc.strip(),
        "classes": classes,
        "funcs": funcs,
    }


def _generate_arch_diagram(out_path: Path) -> None:
    fig, ax = plt.subplots(figsize=(8.6, 3.8), facecolor=BG_ALT)
    ax.set_facecolor(BG_ALT)
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 5)
    ax.axis("off")

    def box(x: float, y: float, w: float, h: float, title: str, sub: str, ec: str = BORDER) -> None:
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.08,rounding_size=0.14", fc=SURFACE, ec=ec, lw=1.3))
        ax.text(x + w / 2, y + h * 0.63, title, color=INK, fontsize=8.5, fontweight="bold", ha="center", va="center", family="sans-serif")
        ax.text(x + w / 2, y + h * 0.30, sub, color=MUTED, fontsize=7.0, ha="center", va="center", family="sans-serif")

    def arrow(x1: float, y1: float, x2: float, y2: float, label: str = "") -> None:
        ax.annotate("", xy=(x2, y2), xytext=(x1, y1), arrowprops=dict(arrowstyle="->", lw=1.3, color=SAND))
        if label:
            ax.text((x1 + x2) / 2, (y1 + y2) / 2 + 0.14, label, color=SILVER, fontsize=6.8, ha="center", family="sans-serif")

    box(0.3, 2.8, 2.0, 1.3, "Web Frontend", "React 19 + Vite\nSelf-Hosted / CSP", SAND)
    box(3.1, 2.8, 2.3, 1.3, "API & Validation", "api/server.py\nAllowlist + Rate Limit", INK)
    box(6.2, 3.4, 3.4, 1.1, "ML & Reliability Core", "XGBoost + Platt + Abstention\nSHA-256 Artifact Allowlist", SAND)
    box(6.2, 1.8, 3.4, 1.1, "Heuristics & Evidence", "Pattern Lab + EvidenceObject v1.1\nDeterministic verify_report", SILVER)
    box(3.1, 0.5, 2.3, 1.2, "SQLite Storage", "Optional Accounts & Keys\n0s Ephemeral Queries", BORDER)
    box(6.2, 0.5, 3.4, 1.0, "Live Esplora (Optional)", "SSRF-Safe Facts Only\nLive ML Disabled (D-25)", ROSE)

    arrow(2.3, 3.45, 3.1, 3.45, "HTTPS/JSON")
    arrow(5.4, 3.7, 6.2, 3.9, "Validate")
    arrow(5.4, 3.1, 6.2, 2.35, "Patterns")
    arrow(4.25, 2.8, 4.25, 1.7, "Opt-in Auth")
    arrow(5.4, 2.9, 6.2, 1.0, "Facts Only")

    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    fig.savefig(out_path, dpi=220, facecolor=BG_ALT)
    plt.close(fig)


class BookPDFBuilder:
    """Two-pass 100+ page dark-graphite Media-Kit-themed PDF book builder."""

    def __init__(self, facts: dict[str, Any]) -> None:
        self.facts = facts
        self.toc_entries: list[tuple[int, str, int]] = []
        self.fig_entries: list[tuple[str, int]] = []
        self.tbl_entries: list[tuple[str, int]] = []
        self.page_num = 0
        self.total_pages = 0
        self.fig: Any = None
        self.ax: Any = None
        self.y = 0.0
        self.pdf: PdfPages | None = None
        self.collect_only = True

    def _draw_constellation_backdrop(self, alpha_scale: float = 1.0) -> None:
        """Draw the subtle network constellation + glowing black hole accretion ring in top-right."""
        # Network constellation nodes & edges (top-center to top-right)
        nodes = [
            (36, 134), (44, 137), (52, 132), (61, 136), (70, 138), (79, 133),
            (41, 125), (50, 122), (59, 126), (68, 123), (76, 127), (86, 129),
            (48, 114), (58, 116), (67, 113), (94, 136), (92, 120),
        ]
        edges = [
            (0, 1), (1, 2), (2, 3), (3, 4), (4, 5), (0, 6), (1, 6), (2, 7),
            (2, 8), (3, 8), (4, 9), (5, 10), (5, 11), (6, 7), (7, 8), (8, 9),
            (9, 10), (10, 11), (6, 12), (7, 12), (7, 13), (8, 13), (8, 14),
            (9, 14), (4, 15), (5, 15), (11, 16), (10, 16),
        ]
        for a, b in edges:
            x1, y1 = nodes[a]
            x2, y2 = nodes[b]
            self.ax.plot([x1, x2], [y1, y2], color=BORDER, linewidth=0.55, alpha=0.42 * alpha_scale)
        for idx, (nx, ny) in enumerate(nodes):
            col = SAND if idx in (2, 8, 10, 15) else SILVER
            self.ax.scatter([nx], [ny], s=7.0 if col == SAND else 4.5, color=col, alpha=0.55 * alpha_scale, zorder=2)

        # Tilted black hole + accretion rings (right side)
        bx, by = 81.5, 114.5
        from matplotlib.patches import Circle, Ellipse
        for ew, eh, lw, col, al in [
            (36, 11.5, 1.5, SAND, 0.28 * alpha_scale),
            (31, 9.5, 1.2, INK, 0.40 * alpha_scale),
            (25, 7.6, 1.0, SILVER, 0.30 * alpha_scale),
        ]:
            self.ax.add_patch(Ellipse((bx, by), width=ew, height=eh, angle=19, facecolor="none", edgecolor=col, linewidth=lw, alpha=al))
        self.ax.add_patch(Circle((bx, by), 7.2, facecolor="#050507", edgecolor=INK, linewidth=1.2, alpha=0.85 * alpha_scale))

    def _new_page(self, is_cover: bool = False) -> None:
        if self.fig is not None and not self.collect_only and self.pdf is not None:
            self.pdf.savefig(self.fig, facecolor=self.fig.get_facecolor())
        if self.fig is not None:
            plt.close(self.fig)

        self.page_num += 1
        self.fig = plt.figure(figsize=(8.27, 11.69), facecolor=BG)  # A4
        self.ax = self.fig.add_axes([0, 0, 1, 1], facecolor=BG)
        self.ax.set_xlim(0, 100)
        self.ax.set_ylim(0, 140)
        self.ax.axis("off")

        if not is_cover:
            self._draw_constellation_backdrop(alpha_scale=0.35)
            draw_emblem(self.ax, 9.6, 134.8, 3.2, theme="dark", stamp=False)
            self.ax.text(12.2, 134.5, "CHAINGUARD", color=INK, fontsize=8.0, fontweight="bold", family="sans-serif")
            self.ax.add_patch(FancyBboxPatch((25.8, 133.4), 7.4, 2.6, boxstyle="round,pad=0.1,rounding_size=0.8", fc=SURFACE, ec=SAND, lw=0.7))
            self.ax.text(29.5, 134.6, "TRACE", color=SAND, fontsize=6.4, fontweight="bold", family="monospace", ha="center", va="center")
            self.ax.text(92, 134.6, f"DOC REF  CG-TRACE-v0.1.1 ({self.facts['head']})", color=MUTED, fontsize=7.0, family="monospace", ha="right")
            self.ax.plot([8, 92], [131.8, 131.8], color=BORDER, linewidth=0.55)
            # Footer
            self.ax.plot([8, 92], [7.2, 7.2], color=BORDER, linewidth=0.55)
            self.ax.text(8, 4.8, "ChainGuard-TRACE · Complete Technical Documentation · Author: Mr Radix", color=MUTED, fontsize=7.1, family="sans-serif")
            pg_lbl = f"Page {self.page_num} of {self.total_pages}" if self.total_pages else f"Page {self.page_num}"
            self.ax.text(92, 4.8, pg_lbl, color=SILVER, fontsize=7.2, family="monospace", ha="right")
            self.y = 127.5
        else:
            self.y = 125.0

    def _ensure_space(self, needed: float) -> None:
        if self.y - needed < 10.2:
            self._new_page()

    def add_cover(self) -> None:
        self._new_page(is_cover=True)
        self._draw_constellation_backdrop(alpha_scale=1.0)
        # Top brand bar matching reference PDF
        draw_emblem(self.ax, 11.0, 131.5, 5.6, theme="dark", stamp=False)
        self.ax.text(15.5, 130.9, "CHAINGUARD", color=INK, fontsize=13.5, fontweight="bold", family="sans-serif")
        self.ax.add_patch(FancyBboxPatch((35.5, 129.6), 9.6, 3.6, boxstyle="round,pad=0.1,rounding_size=1.2", fc=SURFACE, ec=SAND, lw=0.9))
        self.ax.text(40.3, 131.4, "TRACE", color=SAND, fontsize=8.0, fontweight="bold", family="monospace", ha="center", va="center")
        self.ax.text(92, 131.2, f"DOC REF  CG-TRACE-v0.1.1", color=MUTED, fontsize=7.8, family="monospace", ha="right")

        # Title block (left-aligned editorial style)
        self.ax.text(8, 120.5, "COMPLETE TECHNICAL DOSSIER  ·  RESEARCH & ENGINEERING", color=SAND, fontsize=8.0, family="monospace", fontweight="bold")
        self.ax.text(8, 114.0, "ChainGuard-TRACE:\nFull Project Documentation", color=INK, fontsize=23.5, fontweight="bold", va="top", linespacing=1.18, family="sans-serif")
        self.ax.text(
            8, 99.5,
            "A comprehensive book-style reference covering leakage-aware temporal evaluation,\n"
            "calibration, abstention, architecture, module walkthroughs, API, security & operations.",
            color=SILVER, fontsize=9.2, va="top", linespacing=1.45, family="sans-serif",
        )

        # 2x2 Rounded Metadata Grid matching reference PDF
        cards = [
            (8, 80, "VERSION", f"v0.1.1-trace ({self.facts['head']})"),
            (51, 80, "AUTHOR", "Mr Radix"),
            (8, 67, "CLASSIFICATION", "Non-Commercial Bitcoin Risk Research Demo"),
            (51, 67, "DATE OF ISSUE", "2026-12-13"),
        ]
        for cx, cy, lbl, val in cards:
            self.ax.add_patch(FancyBboxPatch((cx, cy), 41, 10.5, boxstyle="round,pad=0.2,rounding_size=1.2", fc=BG_ALT, ec=BORDER, lw=0.8))
            self.ax.text(cx + 2.5, cy + 7.2, lbl, color=MUTED, fontsize=7.2, family="monospace", fontweight="bold")
            self.ax.text(cx + 2.5, cy + 3.2, val, color=INK, fontsize=8.8, family="sans-serif")

        # 1. Purpose
        self.ax.text(8, 60.0, "1. PURPOSE", color=INK, fontsize=8.6, family="monospace", fontweight="bold")
        self.ax.text(
            8, 56.5,
            "ChainGuard-TRACE is a research demonstration for Bitcoin transaction risk. Its emblem joins a black hole\n"
            "core (risk gravity), spiral arms (temporal flow) and network nodes (the Bitcoin graph). This book documents\n"
            "the full system end-to-end across 14 technical chapters and 4 appendices.",
            color=SILVER, fontsize=8.6, va="top", linespacing=1.45, family="sans-serif",
        )

        # 2. Standing Non-Claims (I, II, III rounded cards)
        self.ax.text(8, 44.5, "2. STANDING NON-CLAIMS", color=INK, fontsize=8.6, family="monospace", fontweight="bold")
        for idx, (num, txt) in enumerate([
            ("I", "Outputs are calibrated investigative leads for human review."),
            ("II", "Outputs are never findings of fact."),
            ("III", "Outputs are never findings of identity, ownership, or legal guilt."),
        ]):
            ry = 36.0 - idx * 8.2
            self.ax.add_patch(FancyBboxPatch((8, ry), 84, 6.4, boxstyle="round,pad=0.1,rounding_size=1.0", fc=BG_ALT, ec=BORDER, lw=0.75))
            self.ax.text(10.8, ry + 3.2, num, color=SAND, fontsize=10.5, family="serif", fontweight="bold", va="center")
            self.ax.text(16.0, ry + 3.2, txt, color=INK, fontsize=8.8, family="sans-serif", va="center")

        # Footer & Stamp
        self.ax.plot([8, 92], [7.2, 7.2], color=BORDER, linewidth=0.55)
        self.ax.text(8, 4.8, "ChainGuard-TRACE · Complete Technical Documentation · Author: Mr Radix", color=MUTED, fontsize=7.2, family="sans-serif")
        pg_lbl = f"Page 1 of {self.total_pages}" if self.total_pages else "Page 1"
        self.ax.text(92, 4.8, pg_lbl, color=SILVER, fontsize=7.2, family="monospace", ha="right")

    def add_toc_and_lists(self, toc: list[tuple[int, str, int]], figs: list[tuple[str, int]], tbls: list[tuple[str, int]]) -> None:
        self._new_page()
        self.ax.text(8, self.y, "TABLE OF CONTENTS", color=SAND, fontsize=13, fontweight="bold", family="sans-serif")
        self.y -= 2.2
        self.ax.plot([8, 92], [self.y, self.y], color=SAND, linewidth=1.0)
        self.y -= 3.6
        for level, title, pnum in toc:
            self._ensure_space(3.4)
            indent = 8 if level == 0 else 13
            col = INK if level == 0 else SILVER
            weight = "bold" if level == 0 else "normal"
            sz = 8.6 if level == 0 else 7.8
            t_show = title if len(title) <= 78 else title[:77] + "…"
            self.ax.text(indent, self.y, t_show, color=col, fontsize=sz, fontweight=weight, family="sans-serif")
            self.ax.text(92, self.y, str(pnum), color=SAND if level == 0 else MUTED, fontsize=sz, family="monospace", ha="right")
            self.ax.plot([indent, 89], [self.y - 0.8, self.y - 0.8], color=BORDER, linewidth=0.25, linestyle=":")
            self.y -= 2.75 if level == 0 else 2.3

        self._new_page()
        self.ax.text(8, self.y, "LIST OF FIGURES & TABLES", color=SAND, fontsize=13, fontweight="bold", family="sans-serif")
        self.y -= 2.2
        self.ax.plot([8, 92], [self.y, self.y], color=SAND, linewidth=1.0)
        self.y -= 3.6
        self.ax.text(8, self.y, "FIGURES", color=INK, fontsize=9.5, fontweight="bold", family="sans-serif")
        self.y -= 2.8
        for ftitle, pnum in figs:
            self._ensure_space(3.0)
            self.ax.text(10, self.y, ftitle[:78], color=SILVER, fontsize=7.9, family="sans-serif")
            self.ax.text(92, self.y, str(pnum), color=SAND, fontsize=7.9, family="monospace", ha="right")
            self.y -= 2.4
        self.y -= 2.5
        self.ax.text(8, self.y, "TABLES", color=INK, fontsize=9.5, fontweight="bold", family="sans-serif")
        self.y -= 2.8
        for ttitle, pnum in tbls:
            self._ensure_space(3.0)
            self.ax.text(10, self.y, ttitle[:78], color=SILVER, fontsize=7.9, family="sans-serif")
            self.ax.text(92, self.y, str(pnum), color=SAND, fontsize=7.9, family="monospace", ha="right")
            self.y -= 2.4
        # Force next chapter onto a fresh page identically in both passes
        self.y = 5.0

    def h1(self, title: str, kicker: str = "") -> None:
        if self.y < 120.0:
            self._new_page()
        if self.collect_only:
            self.toc_entries.append((0, title, self.page_num))
        if kicker:
            self.ax.text(8, self.y, kicker.upper(), color=SAND, fontsize=7.6, family="monospace", fontweight="bold")
            self.y -= 3.0
        self.ax.text(8, self.y, title, color=INK, fontsize=15.0, fontweight="bold", family="sans-serif")
        self.y -= 2.0
        self.ax.plot([8, 92], [self.y, self.y], color=SAND, linewidth=1.1)
        self.y -= 4.0

    def h2(self, title: str) -> None:
        self._ensure_space(10.0)
        if self.collect_only:
            self.toc_entries.append((1, title, self.page_num))
        self.y -= 1.0
        self.ax.text(8, self.y, title, color=SAND, fontsize=10.6, fontweight="bold", family="sans-serif")
        self.y -= 3.0

    def h3(self, title: str) -> None:
        self._ensure_space(7.5)
        self.y -= 0.6
        self.ax.text(8, self.y, title, color=INK, fontsize=9.2, fontweight="bold", family="sans-serif")
        self.y -= 2.5

    def para(self, text: str, color: str = SILVER, size: float = 8.4) -> None:
        for para_part in text.split("\n"):
            p = para_part.strip()
            if not p:
                self.y -= 1.2
                continue
            lines = textwrap.wrap(p, width=96)
            for line in lines:
                self._ensure_space(2.8)
                self.ax.text(8, self.y, line, color=color, fontsize=size, family="sans-serif")
                self.y -= 2.45
            self.y -= 1.1

    def bullets(self, items: list[str]) -> None:
        for item in items:
            wrapped = textwrap.wrap(item, width=91)
            for idx, line in enumerate(wrapped):
                self._ensure_space(2.8)
                if idx == 0:
                    self.ax.text(9.2, self.y, "•", color=SAND, fontsize=8.8, fontweight="bold")
                self.ax.text(12.0, self.y, line, color=SILVER, fontsize=8.2, family="sans-serif")
                self.y -= 2.4
            self.y -= 0.6
        self.y -= 1.0

    def code_block(self, label: str, code_text: str) -> None:
        raw_lines = code_text.rstrip().splitlines()
        wrapped_lines: list[str] = []
        for rl in raw_lines:
            if len(rl) <= 86:
                wrapped_lines.append(rl)
            else:
                wrapped_lines.extend(textwrap.wrap(rl, width=86, subsequent_indent="    "))
        # Chunk into blocks of max 26 lines so code splits cleanly across pages
        for start in range(0, len(wrapped_lines), 26):
            chunk = wrapped_lines[start : start + 26]
            h = 4.2 + len(chunk) * 2.15
            self._ensure_space(h + 2.0)
            y_bot = self.y - h
            self.ax.add_patch(FancyBboxPatch((8, y_bot), 84, h, boxstyle="round,pad=0.2,rounding_size=0.6", fc=BG_ALT, ec=BORDER, lw=0.7))
            hdr = label if start == 0 else f"{label} (cont.)"
            self.ax.text(10.0, self.y - 2.1, hdr, color=SAND, fontsize=7.2, family="monospace", fontweight="bold")
            yy = self.y - 4.4
            for ln in chunk:
                self.ax.text(10.0, yy, ln, color=SILVER, fontsize=7.0, family="monospace")
                yy -= 2.15
            self.y = y_bot - 2.2

    def callout(self, title: str, text: str, accent: str = SAND) -> None:
        lines = textwrap.wrap(text, width=88)
        h = 4.5 + len(lines) * 2.4
        self._ensure_space(h + 2.2)
        y_bot = self.y - h
        self.ax.add_patch(FancyBboxPatch((8, y_bot), 84, h, boxstyle="round,pad=0.2,rounding_size=0.8", fc=SURFACE, ec=accent, lw=0.9))
        self.ax.text(10.5, self.y - 2.5, title, color=accent, fontsize=8.0, family="monospace", fontweight="bold")
        yy = self.y - 5.2
        for line in lines:
            self.ax.text(10.5, yy, line, color=INK, fontsize=8.0, family="sans-serif")
            yy -= 2.4
        self.y = y_bot - 2.8

    def table(self, caption: str, headers: list[str], rows: list[list[str]], col_widths: list[float]) -> None:
        row_h = 3.35
        self._ensure_space(min(5.5 + (len(rows) + 1) * row_h, 24.0))
        if self.collect_only:
            self.tbl_entries.append((caption, self.page_num))
        self.ax.text(8, self.y, caption, color=SAND, fontsize=8.1, family="sans-serif", fontweight="bold")
        self.y -= 2.3

        def draw_header() -> None:
            self.ax.add_patch(FancyBboxPatch((8, self.y - row_h), 84, row_h, boxstyle="square,pad=0", fc=SURFACE, ec=BORDER, lw=0.7))
            xx = 9.0
            for hdr, cw in zip(headers, col_widths):
                self.ax.text(xx, self.y - 2.2, hdr, color=INK, fontsize=7.4, fontweight="bold", family="sans-serif")
                xx += cw
            self.y -= row_h

        draw_header()
        for r_idx, row in enumerate(rows):
            if self.y - row_h < 10.5:
                self._new_page()
                draw_header()
            bg_c = BG_ALT if r_idx % 2 == 0 else SURFACE_ALT
            self.ax.add_patch(FancyBboxPatch((8, self.y - row_h), 84, row_h, boxstyle="square,pad=0", fc=bg_c, ec=BORDER, lw=0.35))
            xx = 9.0
            for cell, cw in zip(row, col_widths):
                c_txt = str(cell).replace("\n", " ")
                max_chars = max(8, int(cw * 1.32))
                if len(c_txt) > max_chars:
                    c_txt = c_txt[: max_chars - 1] + "…"
                self.ax.text(xx, self.y - 2.2, c_txt, color=SILVER, fontsize=7.2, family="sans-serif")
                xx += cw
            self.y -= row_h
        self.y -= 2.8

    def figure(self, img_path: Path, caption: str, height_units: float = 33.0) -> None:
        if not img_path.exists():
            return
        self._ensure_space(height_units + 6.0)
        if self.collect_only:
            self.fig_entries.append((caption, self.page_num))
        img = plt.imread(str(img_path))
        y_bot = self.y - height_units
        self.ax.add_patch(FancyBboxPatch((8, y_bot), 84, height_units, boxstyle="round,pad=0.2,rounding_size=0.8", fc=SURFACE, ec=BORDER, lw=0.7))
        ax_img = self.fig.add_axes([0.10, (y_bot + 1.0) / 140.0, 0.80, (height_units - 2.0) / 140.0])
        ax_img.imshow(img)
        ax_img.axis("off")
        self.y = y_bot - 2.3
        self.ax.text(50, self.y, caption, color=MUTED, fontsize=7.5, style="italic", ha="center", family="sans-serif")
        self.y -= 3.6

    @staticmethod
    def _clean_md(text: str) -> str:
        return text.replace("**", "").replace("`", "")

    def render_markdown_chapter(self, md_path: Path) -> None:
        if not md_path.exists():
            return
        lines = md_path.read_text(encoding="utf-8").splitlines()
        i = 0
        while i < len(lines):
            s = lines[i].strip()
            if not s or s == "---":
                self.y -= 0.9
                i += 1
                continue
            if s.startswith("# "):
                i += 1
                continue
            if s.startswith("## "):
                self.h2(self._clean_md(s[3:].strip()))
            elif s.startswith("### "):
                self.h3(self._clean_md(s[4:].strip()))
            elif s.startswith("- ") or s.startswith("* "):
                self.bullets([self._clean_md(s[2:].strip())])
            elif s.startswith("|"):
                tbl_lines: list[str] = []
                while i < len(lines) and lines[i].strip().startswith("|"):
                    tbl_lines.append(lines[i].strip())
                    i += 1
                parsed: list[list[str]] = []
                for tl in tbl_lines:
                    cells = [self._clean_md(c.strip()) for c in tl.strip("|").split("|")]
                    if cells and all(set(c) <= set("-: ") for c in cells):
                        continue
                    parsed.append(cells)
                if len(parsed) >= 2:
                    ncols = len(parsed[0])
                    cw = [84.0 / ncols] * ncols
                    norm_rows = [r[:ncols] + [""] * max(0, ncols - len(r)) for r in parsed[1:]]
                    self.table(f"Table ({md_path.name})", parsed[0], norm_rows, cw)
                continue
            elif s.startswith("```"):
                lang = s[3:].strip() or "text"
                code_lines: list[str] = []
                i += 1
                while i < len(lines) and not lines[i].strip().startswith("```"):
                    code_lines.append(lines[i])
                    i += 1
                if code_lines:
                    self.code_block(f"Snippet ({lang})", "\n".join(code_lines))
            else:
                self.para(self._clean_md(s))
            i += 1

    def build_content(self, saved_toc: list[tuple[int, str, int]], saved_figs: list[tuple[str, int]], saved_tbls: list[tuple[str, int]]) -> None:
        f = self.facts
        self.add_cover()
        self.add_toc_and_lists(saved_toc, saved_figs, saved_tbls)

        # Front Matter: Document Control & Reader Paths
        self.h1("Document Control & Audience Guide", "Front Matter")
        self.para(
            "This book-style technical dossier documents ChainGuard-TRACE from end to end so an engineer, researcher, "
            "investigator, or compliance reviewer can understand why it exists, how every module works, what the experiments "
            "actually showed (including negative results), and how to run, test, and operate the system."
        )
        self.table(
            "Table 0.1: Reader Paths by Role",
            ["Role", "Recommended Chapters", "Primary Focus"],
            [
                ["Investigator / Analyst", "Ch. 1, 3, 8, 9, 14", "Standing non-claims, abstention, evidence records, limitations"],
                ["ML Researcher", "Ch. 3, 4, 6, 7, 8, App. A", "Leakage audit, chronological splits, H1-H6 results, manifests"],
                ["Backend / Web Engineer", "Ch. 5, 6, 10, 12, 13", "Module walkthroughs, validation allowlists, WebGL2 tiers, tests"],
                ["Security / Legal Reviewer", "Ch. 10, 11, 12, App. B", "DPDP draft notice, CSP, SSRF/CSV guards, licences, takedown"],
            ],
            [20, 22, 42],
        )

        # Executive Summary
        self.h1("Executive Summary", "Front Matter")
        self.para(
            "ChainGuard-TRACE is a free, non-commercial research project built to study Bitcoin transaction-graph risk models "
            "under honest temporal evaluation. Unlike benchmarks that report random-split accuracy without testing regime shifts, "
            "probability calibration, or abstention, ChainGuard-TRACE measures when models fail and requires every output to carry "
            "a verifiable EvidenceObject record."
        )
        self.callout(
            "HEADLINE EMPIRICAL FINDINGS (ELLIPTIC TEST STEPS 40-49)",
            f"Tuned tabular XGBoost (AP {f['xgb_eng_ap']:.4f} engineered / {f['xgb_nat_ap']:.4f} native) outperformed static GraphSAGE "
            f"(AP {f['gs_ap']:.4f} +/- {f['gs_std']:.4f}, H1 Negative) and temporal hybrid gating (AP {f['hyb_ap']:.4f} +/- {f['hyb_std']:.4f}, "
            f"H2 Not Supported on 0/4 rolling windows). All models collapsed after step 43 (AP {f['pre_ap']:.4f} to {f['post_ap']:.4f}) "
            f"without early feature-mean drift warnings (H3 Negative). Platt scaling lowered ECE from {f['raw_ece']:.4f} to {f['platt_ece']:.4f}, "
            f"selective abstention at 0.50 coverage cut risk from 0.0281 to 0.0073, and deterministic verify_report eliminated unsupported "
            f"LLM claims ({f['s1_unsup']:.4f} S1 -> {f['s3_unsup']:.4f} S3).",
            SAND,
        )

        # Chapter 1: Introduction & Book Chapters 01-02
        self.h1("1. Introduction, Purpose, and Scope", "Chapter 1")
        self.render_markdown_chapter(Path("docs/book/01_purpose_and_scope.md"))
        self.h2("1.3 Background & Domain Context")
        self.render_markdown_chapter(Path("docs/book/02_background.md"))

        # Chapter 2: Datasets, Provenance & Leakage Audit
        self.h1("2. Datasets, Provenance, and Leakage Audit", "Chapter 2")
        self.render_markdown_chapter(Path("docs/data.md"))
        self.table(
            "Table 2.1: Dataset Scale, Span, Licence, and Serving Status",
            ["Dataset", "Scale", "Span", "Licence", "Repository / Web Status"],
            [
                ["Elliptic", "203,769 txs / 234,355 edges", "2016-01..2017-10", "CC BY-NC-ND 4.0", "Indexed txIds only (D-28)"],
                ["Elliptic++ (Txs)", "203,769 txs / 182 features", "2016-2017", "Unverified", "Private research only (D-27)"],
                ["Elliptic++ (Actors)", "1,268,260 rows / 822,942 addrs", "2016-2017", "Unverified", "Private research only (D-27)"],
                ["BitcoinHeist", "2,916,697 rows", "2011-2018", "CC BY 4.0", "Retired Engine W (D-1)"],
            ],
            [16, 22, 13, 14, 19],
        )
        self.figure(Path("paper/figures/fig0_data_audit.png"), "Figure 2.1: Dataset label/unknown composition and before/after leakage-fix reconciliation.", 33.0)

        # Chapter 3: Evaluation Protocol
        self.h1("3. Pre-Registered Evaluation Protocol & Hypotheses", "Chapter 3")
        self.render_markdown_chapter(Path("docs/evaluation.md"))
        self.table(
            "Table 3.1: Pre-Registered Hypotheses (H1-H6) and Verdicts",
            ["ID", "Hypothesis", "Verdict", "Clean-HEAD Evidence"],
            [
                ["H1", "Static GNNs beat tuned tabular baselines", "Negative", f"GraphSAGE {f['gs_ap']:.4f} < XGBoost {f['xgb_eng_ap']:.4f}"],
                ["H2", "Temporal hybrid beats static on rolling windows", "Not Supported", "Beats static outside 1-std on 0/4 windows"],
                ["H3", "Unsupervised feature drift fires pre-step-43", "Negative", "first_alert_step=None; Score PSI fires at 43"],
                ["H4", "Abstention lowers selective risk", "Cov-Dependent", "Supported at 0.50 cov (0.0073 vs 0.0281)"],
                ["H5", "Local explanations beat random/global deletion", "Supported (XGB)", f"+{f['e10_rand']:.4f} vs rand / +{f['e10_glob']:.4f} vs global"],
                ["H6", "Verifier cuts unsupported LLM claims", "Supported", f"S1 {f['s1_unsup']:.4f} / S2 {f['s2_unsup']:.4f} -> S3 {f['s3_unsup']:.4f}"],
            ],
            [7, 29, 14, 34],
        )

        # Chapter 4: System Architecture & Frontend Design System
        self.h1("4. System Architecture & Web Design System", "Chapter 4")
        self.render_markdown_chapter(Path("docs/architecture.md"))
        arch_path = Path("docs/book/fig_architecture_dark.png")
        if self.collect_only:
            _generate_arch_diagram(arch_path)
        self.figure(arch_path, "Figure 4.1: System architecture, strict validation boundary, and offline vs. Esplora flows.", 34.0)
        self.h2("4.3 Frontend Northline WebGL2 & Design System")
        self.render_markdown_chapter(Path("docs/design/DESIGN_SYSTEM.md"))
        self.render_markdown_chapter(Path("docs/design/QUALITY_TUNING_GUIDE.md"))

        # Chapter 5: Core Package Module-by-Module Walkthrough
        self.h1("5. Core Package Walkthrough (src/chainguard_trace, src/training & api)", "Chapter 5")
        self.para(
            "This chapter documents every production Python module in api/, src/chainguard_trace/, src/training/, and src/models/ "
            "directly from its source AST: module purpose, public classes, public function signatures, and architectural invariants."
        )
        py_files = sorted(
            list(Path("api").glob("*.py"))
            + list(Path("src/chainguard_trace").rglob("*.py"))
            + list(Path("src/training").glob("*.py"))
            + list(Path("src/models").glob("*.py"))
            + [Path("src/data_loading.py"), Path("src/features.py"), Path("src/graph_analysis.py"), Path("src/risk_scoring.py"), Path("src/multichain_pipeline.py")]
        )
        for pf in py_files:
            if not pf.exists() or pf.name == "__init__.py":
                continue
            info = _inspect_python_module(pf)
            self.h2(f"Module: {info['path']} ({info['lines']} lines)")
            self.para(info["doc"])
            if info["classes"]:
                c_rows = [[cname, cdoc or "—", ", ".join(methods) or "—"] for cname, cdoc, methods in info["classes"]]
                self.table(f"Classes in {pf.name}", ["Class", "Purpose", "Public Methods"], c_rows, [22, 34, 28])
            if info["funcs"]:
                f_rows = [[sig, fdoc or "—"] for sig, fdoc in info["funcs"][:14]]
                self.table(f"Functions in {pf.name}", ["Signature", "Summary"], f_rows, [38, 46])

        self.h2("5.99 Frontend Web Modules (web/src)")
        web_files = sorted(list(Path("web/src").rglob("*.ts")) + list(Path("web/src").rglob("*.tsx")))
        w_rows = [[str(wf), str(len(wf.read_text(encoding="utf-8").splitlines()))] for wf in web_files if "generated" not in str(wf)]
        self.table("Table 5.1: TypeScript & React Frontend Modules", ["File", "Lines"], w_rows, [68, 16])

        # Chapter 6: Quantitative Results & Per-Step Shift Analysis
        self.h1("6. Quantitative Results & Step-43 Shift Analysis", "Chapter 6")
        self.render_markdown_chapter(Path("docs/results.md"))
        self.figure(Path("paper/figures/fig1_model_ladder.png"), "Figure 6.1: Model ladder Average Precision on Elliptic test steps 40-49.", 32.0)

        per_step = f["p2"]["e5_shift_analysis"]["xgboost"]["per_step"]
        drift_steps = f["p4"].get("e8_drift_abstention", {}).get("per_step_drift", {})
        step_rows = []
        for s in sorted(int(k) for k in per_step):
            ps = per_step[str(s)]
            ds = drift_steps.get(str(s), {})
            step_rows.append([
                str(s),
                f"{ps.get('average_precision', 0.0):.4f}",
                f"{ps.get('f1', 0.0):.4f}",
                f"{ds.get('feature_drift', 0.0):.4f}",
                f"{ds.get('score_psi', 0.0):.4f}",
                "Post-shift" if s >= 43 else "Pre-shift",
            ])
        self.table(
            "Table 6.1: Per-Step XGBoost Performance & Drift Statistics (Steps 40-49)",
            ["Step", "AP", "F1", "Feature Drift", "Score PSI", "Regime"],
            step_rows,
            [10, 14, 14, 16, 15, 15],
        )
        self.figure(Path("paper/figures/fig2_step43_shift.png"), "Figure 6.2: Per-step XGBoost AP and F1 collapse after time step 43.", 31.0)
        self.figure(Path("paper/figures/fig3_drift_psi.png"), "Figure 6.3: Feature-mean drift vs. Score PSI across steps 40-49 (H3 Negative).", 31.0)

        # Chapter 7: Reliability Layer
        self.h1("7. Reliability Layer: Calibration, Abstention & Fusion", "Chapter 7")
        self.render_markdown_chapter(Path("docs/book/06_reliability_layer.md"))
        self.figure(Path("paper/figures/fig4_calibration_abstention.png"), "Figure 7.1: Calibration ECE/Brier (E7) and selective risk with 95% bootstrap CIs (H4).", 32.0)

        # Chapter 8: Explainability, Heuristics, Robustness & Reporting
        self.h1("8. Explainability, Heuristics, Robustness & Reporting", "Chapter 8")
        self.render_markdown_chapter(Path("docs/book/07_explainability_and_evidence.md"))
        self.render_markdown_chapter(Path("docs/book/08_forensic_heuristics.md"))
        self.render_markdown_chapter(Path("docs/book/09_grounded_reporting.md"))
        self.figure(Path("paper/figures/fig5_missingness_e15.png"), "Figure 8.1: Missing-attribute robustness (E15) and deterministic reporting verification (E14).", 32.0)

        # Chapter 9: REST API & Strict Validation
        self.h1("9. REST API Reference & Strict Validation", "Chapter 9")
        self.render_markdown_chapter(Path("docs/api.md"))

        # Chapter 10: Security, Privacy (DPDP Draft), Ethics & Licences
        self.h1("10. Security, Privacy (DPDP Draft), Ethics & Licences", "Chapter 10")
        self.render_markdown_chapter(Path("SECURITY.md"))
        self.render_markdown_chapter(Path("docs/privacy.md"))
        self.render_markdown_chapter(Path("docs/ethics.md"))
        self.h2("10.4 Repository & Dataset Licences")
        self.para(Path("NOTICE").read_text(encoding="utf-8"))

        # Chapter 11: Deployment, Operations & Reproducibility
        self.h1("11. Deployment, Operations & Reproducibility", "Chapter 11")
        self.render_markdown_chapter(Path("docs/deployment.md"))
        self.render_markdown_chapter(Path("docs/reproducing.md"))
        self.h2("11.3 Experiment & Automation Scripts Catalog")
        script_files = sorted(Path("scripts").glob("*.py"))
        s_rows = []
        for sf in script_files:
            s_info = _inspect_python_module(sf)
            s_rows.append([str(sf), str(s_info["lines"]), s_info["doc"].splitlines()[0]])
        self.table("Table 11.1: Repository Scripts (scripts/*.py)", ["Script", "Lines", "Purpose"], s_rows, [32, 9, 43])
        self.h2("11.4 Data Licences & Third-Party Notices")
        self.render_markdown_chapter(Path("DATA_LICENSES.md"))

        # Chapter 12: Testing & Quality Assurance Catalog
        self.h1("12. Testing & Quality Assurance Catalog", "Chapter 12")
        self.para(
            "ChainGuard-TRACE enforces automated gates in .github/workflows/test.yml covering unit behavior, temporal leakage, "
            "strict unknown-key rejection, evidence schema contracts, claims synchronization, and web asset budgets."
        )
        test_files = sorted(Path("tests").rglob("test_*.py"))
        t_rows = []
        for tf in test_files:
            info = _inspect_python_module(tf)
            t_rows.append([str(tf), str(info["lines"]), info["doc"].splitlines()[0]])
        self.table("Table 12.1: Automated Python Test Suites", ["Test File", "Lines", "Scope / Purpose"], t_rows, [34, 9, 41])

        # Chapter 13: Limitations, Model Card & Roadmap
        self.h1("13. Limitations, Model Cards & Roadmap", "Chapter 13")
        self.render_markdown_chapter(Path("docs/limitations.md"))
        self.render_markdown_chapter(Path("docs/model-cards/elliptic_trace.md"))
        self.render_markdown_chapter(Path("research/engine_w/MODEL_CARD_engine_w.md"))
        self.render_markdown_chapter(Path("docs/book/10_live_model_track.md"))
        self.render_markdown_chapter(Path("docs/book/12_using_the_app.md"))
        self.render_markdown_chapter(Path("docs/book/20_roadmap.md"))

        # Chapter 14: Phase Evaluation Reports
        self.h1("14. Detailed Phase Evaluation Reports", "Chapter 14")
        for er in sorted(Path("docs").glob("EVAL_REPORT_phase*.md")):
            self.h2(er.stem)
            self.render_markdown_chapter(er)

        # Appendices
        self.h1("Appendix A: Configuration, Protocol & Deployment Files", "Appendix A")
        for cfg in sorted(Path("configs").rglob("*.json")):
            self.code_block(str(cfg), cfg.read_text(encoding="utf-8"))
        for dep in [Path("docker-compose.yml"), Path("deployment/Caddyfile"), Path("deployment/Dockerfile.web"), Path(".github/workflows/test.yml")]:
            if dep.exists():
                self.code_block(str(dep), dep.read_text(encoding="utf-8"))
        self.h2("Evaluation Protocol (PROTOCOL.md)")
        self.render_markdown_chapter(Path("PROTOCOL.md"))

        self.h1("Appendix B: Key Validation & Guard Code Listings", "Appendix B")
        for code_p in [Path("api/validation.py"), Path("api/artifact_loader.py"), Path("src/chainguard_trace/ops/launch_guards.py")]:
            if code_p.exists():
                self.code_block(str(code_p), code_p.read_text(encoding="utf-8"))

        self.h1("Appendix C: Decision Log & Claims Register", "Appendix C")
        self.render_markdown_chapter(Path("docs/DECISIONS.md"))
        self.h2("Claims Register")
        self.render_markdown_chapter(Path("docs/CLAIMS.md"))

        self.h1("Appendix D: Glossary of Terms & Acronyms", "Appendix D")
        self.table(
            "Table D.1: Complete Technical & Research Glossary",
            ["Term / Acronym", "Definition"],
            [
                ["AbstentionPolicy", "Module withholding predictions via insufficient_evidence, unreliable_period, or ood_abstain."],
                ["AP (PR-AUC)", "Average Precision across precision-recall thresholds; preferred over ROC-AUC under class imbalance."],
                ["CoinJoin", "Collaborative Bitcoin transaction pattern; triggers confidence downgrade rather than risk inflation."],
                ["CSP", "Content-Security-Policy HTTP header blocking inline scripts, eval, and external hosts."],
                ["D-25 / D-26 / D-27", "Decisions disabling live ML scoring, documenting Elliptic block-575,059 leakage, and keeping Elliptic++ private."],
                ["DPDP Act 2023", "India's Digital Personal Data Protection Act; aligned as a draft engineering baseline."],
                ["ECE", "Expected Calibration Error measuring alignment between predicted probability and empirical frequency."],
                ["Esplora", "REST API specification for Bitcoin block/transaction lookup; used for facts-only live checks."],
                ["EvidenceObject", "Versioned JSON schema binding outputs to model version, data source, calibration, and non-claims."],
                ["GraphSAGE", "Inductive 2-layer neighborhood-aggregating GNN baseline (underperformed XGBoost in H1)."],
                ["OOD", "Out-of-distribution input detected via feature bounds or missingness thresholds."],
                ["Pattern Status", "Structural heuristic indicator (peel chain, fan-in/out, taint); never a risk or guilt verdict."],
                ["Platt Scaling", "Validation-fitted logistic calibration reducing XGBoost ECE from 0.0479 to 0.0242."],
                ["PSI", "Population Stability Index measuring shift between baseline and current score distributions."],
                ["UTXO", "Unspent Transaction Output model used by Bitcoin."],
            ],
            [24, 60],
        )

    def build(self) -> None:
        # Pass 1 & 2: converge exact TOC / Figure / Table page numbers
        saved_toc: list[tuple[int, str, int]] = []
        saved_figs: list[tuple[str, int]] = []
        saved_tbls: list[tuple[str, int]] = []
        for _ in range(2):
            self.collect_only = True
            self.toc_entries, self.fig_entries, self.tbl_entries = [], [], []
            self.page_num = 0
            self.fig = None
            self.build_content(saved_toc, saved_figs, saved_tbls)
            if self.fig is not None:
                plt.close(self.fig)
            saved_toc = list(self.toc_entries)
            saved_figs = list(self.fig_entries)
            saved_tbls = list(self.tbl_entries)
            self.total_pages = self.page_num

        # Pass 3: render final PDF with exact page numbers
        OUT_PDF.parent.mkdir(parents=True, exist_ok=True)
        self.collect_only = False
        self.page_num = 0
        self.fig = None
        with PdfPages(OUT_PDF) as pdf:
            self.pdf = pdf
            self.build_content(saved_toc, saved_figs, saved_tbls)
            if self.fig is not None:
                pdf.savefig(self.fig, facecolor=self.fig.get_facecolor())
                plt.close(self.fig)
            info = pdf.infodict()
            info["Title"] = "ChainGuard-TRACE: Complete Book-Style Technical & Research Documentation"
            info["Author"] = "Mr Radix"
            info["Subject"] = "100+ page comprehensive project documentation in Media Kit theme"
        print(f"[generate_book_pdf] Wrote {OUT_PDF} ({self.page_num} pages)")


def main() -> None:
    facts = _load_facts()
    BookPDFBuilder(facts).build()


if __name__ == "__main__":
    main()
