#!/usr/bin/env python3
"""Generate the ChainGuard-TRACE Book-Style Full Documentation PDF in the Media Kit theme."""

from __future__ import annotations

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
    """Two-pass dark-graphite Media-Kit-themed PDF book builder using matplotlib PdfPages."""

    def __init__(self, facts: dict[str, Any]) -> None:
        self.facts = facts
        self.toc_entries: list[tuple[int, str, int]] = []
        self.page_num = 0
        self.fig: Any = None
        self.ax: Any = None
        self.y = 0.0
        self.pdf: PdfPages | None = None
        self.collect_only = True

    def _new_page(self, is_cover: bool = False) -> None:
        if self.fig is not None and not self.collect_only and self.pdf is not None:
            self.pdf.savefig(self.fig, facecolor=self.fig.get_facecolor())
        if self.fig is not None:
            plt.close(self.fig)

        self.page_num += 1
        self.fig = plt.figure(figsize=(8.27, 11.69), facecolor=BG)  # A4 portrait
        self.ax = self.fig.add_axes([0, 0, 1, 1], facecolor=BG)
        self.ax.set_xlim(0, 100)
        self.ax.set_ylim(0, 140)
        self.ax.axis("off")

        if not is_cover:
            # Header rule + running title
            self.ax.text(8, 134.8, "CHAINGUARD-TRACE  //  PROJECT DOCUMENTATION", color=MUTED, fontsize=7.5, family="monospace", fontweight="bold")
            self.ax.text(92, 134.8, f"v0.1.1-trace  ({self.facts['head']})", color=SAND, fontsize=7.5, family="monospace", ha="right")
            self.ax.plot([8, 92], [133.2, 133.2], color=BORDER, linewidth=0.7)
            # Footer rule + page number
            self.ax.plot([8, 92], [7.2, 7.2], color=BORDER, linewidth=0.7)
            self.ax.text(8, 4.8, "Free Non-Commercial Research Demo  |  Bitcoin Only  |  Author: Mr Radix", color=MUTED, fontsize=7.2, family="sans-serif")
            self.ax.text(92, 4.8, f"Page {self.page_num}", color=SILVER, fontsize=7.5, family="monospace", ha="right")
            self.y = 128.5
        else:
            self.y = 125.0

    def _ensure_space(self, needed: float) -> None:
        if self.y - needed < 10.0:
            self._new_page()

    def add_cover(self) -> None:
        self._new_page(is_cover=True)
        # Decorative frame
        self.ax.add_patch(FancyBboxPatch((5, 5), 90, 130, boxstyle="round,pad=0,rounding_size=1.8", fc=BG_ALT, ec=BORDER, lw=1.2))
        self.ax.plot([10, 90], [108, 108], color=SAND, linewidth=1.1, alpha=0.8)

        draw_emblem(self.ax, 50, 119, 16, theme="dark", stamp=False)
        self.ax.text(50, 101.5, "CHAINGUARD-TRACE", color=INK, fontsize=24, fontweight="bold", ha="center", family="sans-serif")
        self.ax.text(50, 95.5, "Complete Technical & Research Project Documentation", color=SAND, fontsize=12.5, ha="center", family="sans-serif")
        self.ax.text(50, 89.5, "Leakage-Aware Temporal Evaluation, Probability Calibration, Abstention,\nStructural Heuristics, and Evidence-Linked Bitcoin Risk Leads", color=SILVER, fontsize=9.8, ha="center", va="top", family="sans-serif", linespacing=1.45)

        # Metadata card
        self.ax.add_patch(FancyBboxPatch((11, 52), 78, 26, boxstyle="round,pad=0.3,rounding_size=1.2", fc=SURFACE, ec=BORDER, lw=1.0))
        meta_rows = [
            ("Author", "Mr Radix"),
            ("Version / Commit", f"v0.1.1-trace  ({self.facts['head']})"),
            ("Date", "2026-12-13"),
            ("Scope", "Bitcoin Benchmark Research Demo (Elliptic, Elliptic++, BitcoinHeist)"),
            ("Licence", "Non-Commercial Personal & Educational Use License (Source-Available)"),
            ("Status", "Free Non-Commercial Demo — Live ML Disabled (D-25)"),
        ]
        yy = 74.0
        for k, v in meta_rows:
            self.ax.text(14, yy, k.upper(), color=SAND, fontsize=7.6, family="monospace", fontweight="bold")
            self.ax.text(36, yy, v, color=INK, fontsize=8.2, family="sans-serif")
            yy -= 3.8

        # Tool icons strip
        self.ax.text(50, 44.5, "SYSTEM CAPABILITIES & TOOLS", color=MUTED, fontsize=8.0, family="monospace", ha="center", fontweight="bold")
        tool_ids = ["benchmark", "model-lab", "break-it", "rows", "heuristics", "live", "api-sandbox", "methodology"]
        xs = [15 + i * 10 for i in range(len(tool_ids))]
        for x_pos, tid in zip(xs, tool_ids):
            draw_tool_icon(self.ax, x_pos, 37.5, 6.2, tid)

        # Non-claim box at bottom
        self.ax.add_patch(FancyBboxPatch((12, 12), 76, 17, boxstyle="round,pad=0.3,rounding_size=1.0", fc="#1a1518", ec=ROSE, lw=1.0))
        self.ax.text(15, 25.2, "STANDING NON-CLAIMS", color=ROSE, fontsize=8.2, family="monospace", fontweight="bold")
        nonclaims = (
            "1. Outputs are probabilistic investigative leads for human review, never findings of fact.\n"
            "2. Dataset labels are provider annotations, not ground truth about legal guilt or identity.\n"
            "3. Only Bitcoin on listed historical benchmarks is validated; live ML scoring is disabled."
        )
        self.ax.text(15, 22.0, nonclaims, color=SILVER, fontsize=7.9, va="top", linespacing=1.4, family="sans-serif")

    def add_toc_page(self, entries: list[tuple[int, str, int]]) -> None:
        self._new_page()
        self.ax.text(8, self.y, "TABLE OF CONTENTS", color=SAND, fontsize=13, fontweight="bold", family="sans-serif")
        self.y -= 2.2
        self.ax.plot([8, 92], [self.y, self.y], color=SAND, linewidth=1.0)
        self.y -= 3.8
        for level, title, pnum in entries:
            self._ensure_space(3.4)
            indent = 8 if level == 0 else 13
            col = INK if level == 0 else SILVER
            weight = "bold" if level == 0 else "normal"
            sz = 9.0 if level == 0 else 8.2
            self.ax.text(indent, self.y, title, color=col, fontsize=sz, fontweight=weight, family="sans-serif")
            self.ax.text(92, self.y, str(pnum), color=SAND if level == 0 else MUTED, fontsize=sz, family="monospace", ha="right")
            self.ax.plot([indent, 89], [self.y - 0.9, self.y - 0.9], color=BORDER, linewidth=0.3, linestyle=":")
            self.y -= 3.0 if level == 0 else 2.5
        # Ensure Executive Summary always starts on page 3 in both passes
        self.y = min(self.y, 80.0)

    def h1(self, title: str, kicker: str = "") -> None:
        if self.y < 118.0:
            self._new_page()
        if self.collect_only:
            self.toc_entries.append((0, title, self.page_num))
        if kicker:
            self.ax.text(8, self.y, kicker.upper(), color=SAND, fontsize=7.6, family="monospace", fontweight="bold")
            self.y -= 3.0
        self.ax.text(8, self.y, title, color=INK, fontsize=15.5, fontweight="bold", family="sans-serif")
        self.y -= 2.0
        self.ax.plot([8, 92], [self.y, self.y], color=SAND, linewidth=1.1)
        self.y -= 4.2

    def h2(self, title: str) -> None:
        self._ensure_space(10.0)
        if self.collect_only:
            self.toc_entries.append((1, title, self.page_num))
        self.y -= 1.2
        self.ax.text(8, self.y, title, color=SAND, fontsize=11.0, fontweight="bold", family="sans-serif")
        self.y -= 3.2

    def para(self, text: str, color: str = SILVER, size: float = 8.6) -> None:
        lines = textwrap.wrap(text, width=96)
        for line in lines:
            self._ensure_space(3.0)
            self.ax.text(8, self.y, line, color=color, fontsize=size, family="sans-serif")
            self.y -= 2.6
        self.y -= 1.6

    def bullets(self, items: list[str]) -> None:
        for item in items:
            wrapped = textwrap.wrap(item, width=91)
            for idx, line in enumerate(wrapped):
                self._ensure_space(3.0)
                if idx == 0:
                    self.ax.text(9.2, self.y, "•", color=SAND, fontsize=9.0, fontweight="bold")
                self.ax.text(12.0, self.y, line, color=SILVER, fontsize=8.4, family="sans-serif")
                self.y -= 2.55
            self.y -= 0.7
        self.y -= 1.2

    def callout(self, title: str, text: str, accent: str = SAND) -> None:
        lines = textwrap.wrap(text, width=88)
        h = 4.5 + len(lines) * 2.5
        self._ensure_space(h + 2.5)
        y_bot = self.y - h
        self.ax.add_patch(FancyBboxPatch((8, y_bot), 84, h, boxstyle="round,pad=0.2,rounding_size=0.8", fc=SURFACE, ec=accent, lw=0.9))
        self.ax.text(10.5, self.y - 2.6, title, color=accent, fontsize=8.2, family="monospace", fontweight="bold")
        yy = self.y - 5.4
        for line in lines:
            self.ax.text(10.5, yy, line, color=INK, fontsize=8.2, family="sans-serif")
            yy -= 2.5
        self.y = y_bot - 3.2

    def table(self, caption: str, headers: list[str], rows: list[list[str]], col_widths: list[float]) -> None:
        row_h = 3.5
        total_h = 5.5 + (len(rows) + 1) * row_h
        self._ensure_space(min(total_h, 30.0))
        self.ax.text(8, self.y, caption, color=SAND, fontsize=8.2, family="sans-serif", fontweight="bold")
        self.y -= 2.4

        def draw_header() -> None:
            self.ax.add_patch(FancyBboxPatch((8, self.y - row_h), 84, row_h, boxstyle="square,pad=0", fc=SURFACE, ec=BORDER, lw=0.7))
            xx = 9.0
            for hdr, cw in zip(headers, col_widths):
                self.ax.text(xx, self.y - 2.3, hdr, color=INK, fontsize=7.6, fontweight="bold", family="sans-serif")
                xx += cw
            self.y -= row_h

        draw_header()
        for r_idx, row in enumerate(rows):
            if self.y - row_h < 10.5:
                self._new_page()
                draw_header()
            bg_c = BG_ALT if r_idx % 2 == 0 else SURFACE_ALT
            self.ax.add_patch(FancyBboxPatch((8, self.y - row_h), 84, row_h, boxstyle="square,pad=0", fc=bg_c, ec=BORDER, lw=0.4))
            xx = 9.0
            for cell, cw in zip(row, col_widths):
                c_txt = str(cell)
                max_chars = max(8, int(cw * 1.95))
                if len(c_txt) > max_chars:
                    c_txt = c_txt[: max_chars - 1] + "…"
                self.ax.text(xx, self.y - 2.3, c_txt, color=SILVER, fontsize=7.4, family="sans-serif")
                xx += cw
            self.y -= row_h
        self.y -= 3.0

    def figure(self, img_path: Path, caption: str, height_units: float = 34.0) -> None:
        if not img_path.exists():
            return
        self._ensure_space(height_units + 6.0)
        img = plt.imread(str(img_path))
        y_bot = self.y - height_units
        self.ax.add_patch(FancyBboxPatch((8, y_bot), 84, height_units, boxstyle="round,pad=0.2,rounding_size=0.8", fc=SURFACE, ec=BORDER, lw=0.7))
        # Add inset axes in figure coordinates [left, bottom, width, height]
        ax_img = self.fig.add_axes([0.10, (y_bot + 1.0) / 140.0, 0.80, (height_units - 2.0) / 140.0])
        ax_img.imshow(img)
        ax_img.axis("off")
        self.y = y_bot - 2.4
        self.ax.text(50, self.y, caption, color=MUTED, fontsize=7.6, style="italic", ha="center", family="sans-serif")
        self.y -= 3.8

    def build_content(self, saved_toc: list[tuple[int, str, int]]) -> None:
        f = self.facts
        self.add_cover()
        self.add_toc_page(saved_toc)

        # Executive Summary
        self.h1("Executive Summary", "Front Matter")
        self.para(
            "ChainGuard-TRACE is a free, non-commercial research project for Bitcoin transaction-graph risk assessment. "
            "It tests when risk models generalize across time, how probabilities can be calibrated, when a model must abstain, "
            "and how every investigative lead can be tied to a verifiable evidence record."
        )
        self.callout(
            "KEY EMPIRICAL TAKEAWAY",
            f"On Elliptic test steps 40-49, tuned tabular XGBoost (AP {f['xgb_eng_ap']:.4f}) outperformed static GraphSAGE "
            f"(AP {f['gs_ap']:.4f} +/- {f['gs_std']:.4f}) and temporal hybrid gating (AP {f['hyb_ap']:.4f} +/- {f['hyb_std']:.4f}). "
            f"All models collapsed after time step 43 (AP {f['pre_ap']:.4f} to {f['post_ap']:.4f}) without early feature-mean drift warnings.",
            SAND,
        )

        # Chapter 1
        self.h1("1. Introduction, Purpose, and Scope", "Chapter 1")
        self.para(
            "Automated blockchain analytics tools frequently report high cross-validation accuracy on historical benchmarks without "
            "testing temporal shift, probability calibration, or abstention. In investigative settings, presenting an uncalibrated "
            "score without provenance creates false confidence."
        )
        self.h2("1.1 Goals and Non-Goals")
        self.bullets([
            "Goal: Evaluate tabular, graph, and hybrid Bitcoin risk models under strict chronological splits with validation-only calibration.",
            "Goal: Enforce abstention states (insufficient_evidence, unreliable_period, ood_abstain) when inputs fall outside reliable bounds.",
            "Goal: Ground every output in a schema-validated EvidenceObject v1.1 carrying model version, data source, and limitations.",
            "Non-Goal: Never assert real-world identity, ownership, control, or legal guilt; never perform automated enforcement.",
            "Non-Goal: No multi-chain ML scoring (only Bitcoin on benchmark schemas is validated; non-BTC chains return HTTP 422).",
        ])

        # Chapter 2
        self.h1("2. Datasets, Provenance, and Leakage Audit", "Chapter 2")
        self.para(
            "Raw datasets are excluded from the repository and verified locally via SHA-256 checksums in configs/data/dataset_manifest.json. "
            "Unknown labels (-1) account for 77.15% of Elliptic nodes and are never treated as licit during training or evaluation."
        )
        self.table(
            "Table 2.1: Dataset Scale, Time Span, Licence, and Serving Status",
            ["Dataset", "Scale", "Span", "Licence", "Serving Status"],
            [
                ["Elliptic", "203,769 txs / 234,355 edges", "2016-2017", "CC BY-NC-ND 4.0", "Indexed txIds only (D-28)"],
                ["Elliptic++ (Txs)", "203,769 txs / 182 features", "2016-2017", "Unverified", "Private research only (D-27)"],
                ["Elliptic++ (Actors)", "1,268,260 rows / 822,942 addrs", "2016-2017", "Unverified", "Private research only (D-27)"],
                ["BitcoinHeist", "2,916,697 rows", "2011-2018", "CC BY 4.0", "Retired Engine W (D-1)"],
            ],
            [16, 22, 11, 15, 20],
        )
        self.callout(
            "DECISION D-26: FEATURE-LEVEL LEAKAGE CAVEAT",
            "Per Safar et al. (DFRWS USA 2026), Elliptic local features include address-level aggregates computed at future block 575,059, "
            "and train/test splits share addresses. All Elliptic metrics are reported as chronological splits with feature-level leakage caveats.",
            ROSE,
        )
        self.figure(Path("paper/figures/fig0_data_audit.png"), "Figure 2.1: Dataset class/unknown distribution and before/after leakage-fix reconciliation.", 33.0)

        # Chapter 3
        self.h1("3. System Architecture and Data Flow", "Chapter 3")
        self.para(
            "ChainGuard-TRACE separates the React 19 frontend (web/), the typed HTTP server (api/server.py), strict allowlist input validation "
            "(api/validation.py), SHA-256 artifact verification (api/artifact_loader.py), and the core ML/reliability package (src/chainguard_trace/)."
        )
        arch_path = Path("docs/book/fig_architecture_dark.png")
        if self.collect_only:
            _generate_arch_diagram(arch_path)
        self.figure(arch_path, "Figure 3.1: System architecture, validation boundaries, and offline vs. Esplora data flows.", 35.0)
        self.bullets([
            "Anonymous /v1/public/* routes run ephemerally in memory with 0s post-response query retention and zero query logging.",
            "api/validation.py rejects unknown keys, prototype-pollution keys, score-like keys (score, risk_score, probability), and non-BTC chains (HTTP 422).",
            "api/artifact_loader.py checks SHA-256 digests against an allowlist before loading champion_xgb.json; tampered artifacts block startup.",
        ])

        # Chapter 4
        self.h1("4. Models, Evaluation Protocol, and Results", "Chapter 4")
        self.para(
            "All Elliptic models used steps 1-34 for training, 35-39 for validation, and 40-49 for testing (n=11,184 labeled test transactions, "
            "636 illicit, base rate 0.0569), plus four rolling-origin windows (w1..w4) and 5 seeds [42..46] with 500 time-block bootstraps."
        )
        self.table(
            "Table 4.1: Clean-HEAD Model Comparison on Elliptic Test Steps 40-49",
            ["Model / Experiment", "AP (Mean +/- Std)", "F1", "Verdict / Notes"],
            [
                ["XGBoost (Engineered, E2)", f"{f['xgb_eng_ap']:.4f}", "0.7078", "Top tabular baseline"],
                ["XGBoost (Native 165, E2)", f"{f['xgb_nat_ap']:.4f}", "0.7165", "Served artifact (Platt ECE 0.0242)"],
                ["Random Forest (Eng., E2)", f"{f['rf_eng_ap']:.4f}", "0.7177", "5 seeds [42..46]"],
                ["Hybrid Gated (E6, H2)", f"{f['hyb_ap']:.4f} +/- {f['hyb_std']:.4f}", "0.5191", "H2 Not Supported (0/4 windows)"],
                ["GraphSAGE (E3, H1)", f"{f['gs_ap']:.4f} +/- {f['gs_std']:.4f}", "0.4441", "H1 Negative (below tabular)"],
                ["Logistic Regression (E2)", f"{f['lr_nat_ap']:.4f}", "0.3604", "Linear baseline"],
                ["Fan-Out >= 10 (E11)", "0.0569 (base)", "0.0000", "Prec 0.0000 / Rec 0.0000 on Elliptic++"],
            ],
            [25, 19, 10, 30],
        )
        self.figure(Path("paper/figures/fig1_model_ladder.png"), "Figure 4.1: Model ladder Average Precision on Elliptic test steps 40-49.", 33.0)
        self.figure(Path("paper/figures/fig2_step43_shift.png"), "Figure 4.2: Per-step XGBoost collapse after step 43 (0.8870 pre-shift to 0.0387 post-shift).", 32.0)

        # Chapter 5
        self.h1("5. Reliability Layer: Calibration, Abstention, and Drift", "Chapter 5")
        self.para(
            "Validation-fitted Platt scaling reduced pooled ECE from "
            f"{f['raw_ece']:.4f} to {f['platt_ece']:.4f} (Isotonic {f['iso_ece']:.4f}). StateAwareFusion reached F1 {f['fus_f1']:.4f} and ECE {f['fus_ece']:.4f}. "
            "Selective abstention lowered selective risk at 0.50 coverage to 0.0073 [0.0024, 0.0154] versus 0.0281 [0.0182, 0.0422] when always predicting."
        )
        self.figure(Path("paper/figures/fig3_drift_psi.png"), "Figure 5.1: Feature-mean drift (first_alert_step=None) vs. Score PSI (alert at step 43; H3 Negative).", 31.0)
        self.figure(Path("paper/figures/fig4_calibration_abstention.png"), "Figure 5.2: Calibration error (E7) and selective risk with 95% bootstrap CIs (H4).", 32.0)

        # Chapter 6
        self.h1("6. Explainability, Heuristics, Robustness, and Reporting", "Chapter 6")
        self.para(
            f"Local perturbation explanations (E10, n=100) beat random-10 deletion by +{f['e10_rand']:.4f} and global ranking by +{f['e10_glob']:.4f}. "
            f"Under 50% missing attributes (E15), XGBoost AP fell from {f['e15_clean']:.4f} to {f['e15_50']:.4f}. In grounded reporting (E14, n=30 across "
            f"gemma3:4b and qwen3.5:4b), deterministic verify_report cut unsupported claims from {f['s1_unsup']:.4f} (S1) and {f['s2_unsup']:.4f} (S2) to {f['s3_unsup']:.4f} (S3)."
        )
        self.figure(Path("paper/figures/fig5_missingness_e15.png"), "Figure 6.1: Missing-attribute robustness (E15) and grounded reporting unsupported-claim rates (E14).", 32.0)

        # Chapter 7
        self.h1("7. API, Web Design System, and Security Controls", "Chapter 7")
        self.table(
            "Table 7.1: Key Public & Account HTTP Routes",
            ["Route", "Method", "Purpose & Safeguard"],
            [
                ["/health", "GET", "Service status, artifact hashes, standing non-claims"],
                ["/v1/public/benchmark/browse", "GET", "Capped Elliptic txIds (no raw features, no bulk export)"],
                ["/v1/public/score", "POST", "Ephemeral EvidenceObject v1.1 for Elliptic txId"],
                ["/v1/public/score/rows", "POST", "Strict 165-feature row scoring with OOD abstention"],
                ["/v1/public/heuristics", "POST", "Peel-chain, fan-in/out, bounded taint (pattern status only)"],
                ["/v1/public/live/check", "POST", "SSRF-safe Esplora facts + public lists (Live ML disabled)"],
                ["/v1/account/export & delete", "GET/POST", "DPDP Data Principal export and cascade deletion"],
            ],
            [28, 10, 46],
        )
        self.bullets([
            "Frontend (web/): Self-hosted React 19 + TypeScript bundle with strict CSP (no inline scripts, no eval, zero third-party requests).",
            "Landing Experience: Northline WebGL2 3D scenes with automatic Simple view fallback, quality tiers (High/Balanced/Low/Simple), and WCAG 2.2 AA compliance.",
            "Security: PBKDF2-HMAC-SHA256 (200,000 iterations) passwords, hashed revocable API keys, CSV formula-prefix escaping, and per-IP rate limits.",
        ])

        # Chapter 8
        self.h1("8. Privacy (DPDP Draft), Operations, and Testing", "Chapter 8")
        self.para(
            "Anonymous queries are processed in memory and discarded immediately (0s retention). Optional accounts require explicit 18+ confirmation "
            "and support full export and cascade deletion. Privacy and Terms remain marked DRAFT pending legal counsel review."
        )
        self.bullets([
            "Automated Verification: 114 pytest tests (unit, leakage, contract, regression, integration), mypy (53 files, 0 issues), Vite production build, and web budget gate.",
            "Clean-Clone Mode: Data-dependent tests skip with explicit reasons when Dataset/ is absent while synthetic fixture tests keep API/schema guards covered.",
            "Deployment: Multi-stage non-root Docker container (UID 10001) + Caddy TLS + scripts/launch_preflight.py blocking placeholder contacts.",
        ])

        # Chapter 9
        self.h1("9. Limitations, Open Items, and Glossary", "Chapter 9")
        self.bullets([
            "Limitations: 2016-2017 pre-SegWit data span, block-575,059 leakage caveat, 77.15% unlabeled nodes, step-43 collapse, and disabled live ML scoring.",
            "Open Author Items: Real monitored takedown/security email address, legal review of DRAFT privacy/terms, author affiliation/ORCID, and real-device mobile QA.",
        ])
        self.table(
            "Table 9.1: Glossary of Key Terms",
            ["Term", "Definition"],
            [
                ["Abstention", "Withholding a risk flag via insufficient_evidence, unreliable_period, or ood_abstain."],
                ["AP (PR-AUC)", "Average Precision across precision-recall thresholds (sensitive to rare-class base rate)."],
                ["ECE", "Expected Calibration Error measuring gap between predicted probability and empirical frequency."],
                ["EvidenceObject", "Versioned JSON record binding a score to model ID, data source, limitations, and non-claims."],
                ["PSI", "Population Stability Index measuring shift between baseline and current score distributions."],
                ["Pattern Status", "Structural heuristic label (e.g. peel chain) that never constitutes a risk or guilt verdict."],
            ],
            [22, 62],
        )

    def build(self) -> None:
        # Pass 1: collect exact TOC page numbers
        self.collect_only = True
        self.toc_entries = []
        self.page_num = 0
        self.fig = None
        self.build_content([])
        if self.fig is not None:
            plt.close(self.fig)
        saved_toc = list(self.toc_entries)

        # Pass 2: render final PDF
        OUT_PDF.parent.mkdir(parents=True, exist_ok=True)
        self.collect_only = False
        self.page_num = 0
        self.fig = None
        with PdfPages(OUT_PDF) as pdf:
            self.pdf = pdf
            self.build_content(saved_toc)
            if self.fig is not None:
                pdf.savefig(self.fig, facecolor=self.fig.get_facecolor())
                plt.close(self.fig)
            info = pdf.infodict()
            info["Title"] = "ChainGuard-TRACE: Complete Technical & Research Project Documentation"
            info["Author"] = "Mr Radix"
            info["Subject"] = "Book-style full project documentation in Media Kit theme"
        print(f"[generate_book_pdf] Wrote {OUT_PDF} ({self.page_num} pages)")


def main() -> None:
    facts = _load_facts()
    BookPDFBuilder(facts).build()


if __name__ == "__main__":
    main()
