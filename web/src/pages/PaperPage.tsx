import { useState } from "react";
import { ChainGuardLogo } from "../components/ChainGuardLogo";
import {
  CalibrationChart,
  DriftAndPsiChart,
  MissingnessChart,
  ModelComparisonChart,
} from "../components/ManifestCharts";
import claimsData from "../generated/claimsData.json";
import { PerStepShiftChart } from "../components/PerStepShiftChart";

const BIBTEX = `@misc{chainguard_trace_2026,
  title={Reliable by Design? A Leakage-Aware Temporal Evaluation, Calibration and Abstention Protocol for Bitcoin Transaction Risk Models},
  author={Yadav, Rohit},
  year={2026},
  doi={10.5281/zenodo.25442788},
  url={https://doi.org/10.5281/zenodo.25442788},
  howpublished={\\url{https://github.com/mr-radix/ChainGuard-TRACE}},
  note={Research-only non-commercial benchmark; v0.1.1-trace}
}`;

export function PaperPage() {
  const [copiedBib, setCopiedBib] = useState(false);

  async function copyBibtex() {
    try {
      await navigator.clipboard.writeText(BIBTEX);
      setCopiedBib(true);
      setTimeout(() => setCopiedBib(false), 2000);
    } catch {
      setCopiedBib(false);
    }
  }

  return (
    <article className="tab-panel-enter" style={{ maxWidth: 920, margin: "0 auto" }}>
      {/* Paper Title Block */}
      <section className="section">
        <div className="hero-glass">
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 10 }}>
            <div className="muted mono" style={{ fontSize: "0.78rem", letterSpacing: "0.05em" }}>
              RESEARCH PAPER · PREPRINT (DOI: 10.5281/zenodo.25442788) · v0.1.1-trace
            </div>
            <ChainGuardLogo size={40} variant="stamp" compact />
          </div>
          <h1 style={{ margin: "10px 0 12px", fontSize: "clamp(1.6rem, 3.6vw, 2.3rem)", lineHeight: 1.18 }}>
            Reliable by Design? A Leakage-Aware Temporal Evaluation, Calibration and Abstention Protocol for Bitcoin Transaction Risk Models
          </h1>
          <p className="muted" style={{ margin: "0 0 14px", fontSize: "0.95rem" }}>
            <strong>Author:</strong> Rohit Yadav · <strong>Scope:</strong> Bitcoin-only historical benchmarks (Elliptic, Elliptic++, BitcoinHeist) · <strong>Status:</strong> Non-commercial research &amp; negative-result benchmark
          </p>

          <div style={{ display: "flex", gap: 8, flexWrap: "wrap", marginBottom: 14 }} className="no-print">
            <a
              href="https://doi.org/10.5281/zenodo.25442788"
              target="_blank"
              rel="noreferrer"
              className="btn btn-primary btn-sm"
            >
              Zenodo Preprint (DOI ↗)
            </a>
            <button type="button" className="btn btn-sm" onClick={() => window.print()}>
              Print / Save PDF
            </button>
            <button type="button" className="btn btn-sm" onClick={copyBibtex}>
              {copiedBib ? "Copied BibTeX ✓" : "Copy BibTeX"}
            </button>
            <a href="/downloads/main.tex" download="chainguard_trace_paper.tex" className="btn btn-sm">Download LaTeX</a>
            <a href="/downloads/main.md" download="chainguard_trace_paper.md" className="btn btn-sm">Download Markdown</a>
            <a href="/downloads/refs.bib" download="refs.bib" className="btn btn-sm">BibTeX (.bib)</a>
            <a href="/downloads/CITATION.cff" download="CITATION.cff" className="btn btn-sm">CITATION.cff</a>
            <a href="#sec-abstract" className="btn btn-sm">Abstract</a>
            <a href="#sec-intro" className="btn btn-sm">1. Intro</a>
            <a href="#sec-related" className="btn btn-sm">2. Related Work</a>
            <a href="#sec-protocol" className="btn btn-sm">3. Protocol</a>
            <a href="#sec-datasets" className="btn btn-sm">4. Data</a>
            <a href="#sec-results" className="btn btn-sm">5. Results</a>
            <a href="#sec-reliability" className="btn btn-sm">6. Reliability</a>
            <a href="#sec-reporting" className="btn btn-sm">7. Reporting</a>
            <a href="#sec-discussion" className="btn btn-sm">8. Discussion</a>
            <a href="#sec-conclusion" className="btn btn-sm">9. Conclusion</a>
            <a href="#sec-limitations" className="btn btn-sm">10. Limitations</a>
            <a href="#sec-references" className="btn btn-sm">11. References</a>
            <a href="#sec-appendices" className="btn btn-sm">Appendices A–C</a>
          </div>
          <div className="panel" style={{ borderLeft: "4px solid var(--warn)", marginTop: 10, fontSize: "0.86rem" }}>
            <strong>Negative Results Summary Box:</strong>
            {" "}Static GraphSAGE (AP 0.4235 ± 0.0365) and hybrid temporal gating (AP 0.5248 ± 0.0533, 0/4 rolling windows) did not outperform the tuned tabular XGBoost baseline (AP 0.6744 engineered) (H1/H2 not supported).
            {" "}Drift detection did not fire before the step-43 collapse (0.8870 → 0.0387; H3 negative).
            {" "}Heuristic baselines measured 0.0000 precision and 0.0000 recall on Elliptic++ test 40–49 (E11).
            {" "}BitcoinHeist (Engine W) decayed to near base rate (PR-AUC 0.0318 vs 0.0256 base rate).
          </div>
        </div>
      </section>

      {/* Abstract */}
      <section id="sec-abstract" className="section">
        <div className="card">
          <h2 className="section-title">Abstract</h2>
          <p style={{ margin: 0 }}>
            Bitcoin transaction-graph risk models are often evaluated with random or cross-validated splits that leak future structure into training, leaving temporal generalization, calibration, abstention, and claim grounding untested. We introduce <strong>ChainGuard-TRACE</strong>, a source-available, pre-registered Bitcoin risk-lead benchmark evaluating tabular baselines, static Graph Neural Networks (GCN, GraphSAGE, GAT), hybrid temporal models, validation-fitted calibration, abstention policies, structural heuristics, and verifier-gated reporting across Elliptic, Elliptic++, and BitcoinHeist. Using chronological splits (train steps 1–34, validation 35–39, test 40–49) and noting known feature-level leakage caveats, tuned tabular XGBoost (Average Precision <span className="mono">0.6744</span> engineered / <span className="mono">0.6719</span> native) beats static GraphSAGE (<span className="mono">0.4235 ± 0.0365</span>, <strong>H1 refuted</strong>) and hybrid temporal gating (<span className="mono">0.5248 ± 0.0533</span>, <strong>H2 not supported</strong>). After step 43, XGBoost AP drops from <span className="mono">0.8870</span> (steps 40–42) to <span className="mono">0.0387</span> (steps 43–49) without prior feature-mean drift alerts (<strong>H3 negative</strong>), and standalone degree rules score <span className="mono">0.0000</span> precision and recall (<strong>E11</strong>). Validation-fitted Platt scaling lowers ECE (<span className="mono">0.0479 → 0.0242</span>), selective abstention cuts risk at <span className="mono">0.50</span> coverage (<span className="mono">0.0073</span> vs <span className="mono">0.0281</span>), and deterministic verification drops unsupported claims in LLM-assisted drafts (<span className="mono">1.0000 → 0.0000</span>).
          </p>
        </div>
      </section>

      {/* Introduction */}
      <section id="sec-intro" className="section">
        <h2 className="section-title">Introduction</h2>
        <p className="muted" style={{ margin: "0 0 10px" }}>
          Random or optimistic splits in Bitcoin transaction-graph benchmarks leak future neighborhood structure into training. Prior work established Random Forest and GCN baselines on Elliptic (<span className="mono">203,769</span> transactions, <span className="mono">49</span> steps) and family classification on BitcoinHeist, while Safar et al. (DFRWS 2026) found that Elliptic&apos;s local features already include address-level aggregates computed at block <span className="mono">575,059</span> and that train and test splits share addresses.
        </p>
        <p className="muted" style={{ margin: 0 }}>
          Under strict chronological splits, we wanted to know whether static or temporal-gated GNNs still beat tuned tabular trees once unknown labels (<span className="mono">77.15%</span>) are excluded and scalers are fit only on training data, and whether calibration, abstention, drift monitors, and deterministic claim verification keep outputs honest when performance breaks down. Outputs are strictly <strong>investigative leads for human review</strong>, never findings of fact, identity attribution, or proof of crime.
        </p>
      </section>

      {/* Related Work */}
      <section id="sec-related" className="section">
        <h2 className="section-title">Related Work</h2>
        <p className="muted" style={{ margin: "0 0 10px" }}>
          <strong>Cryptocurrency Benchmarks &amp; Leakage:</strong> Weber et al. (2019) introduced Elliptic (<span className="mono">203,769</span> transactions), Akcora et al. (2020) introduced BitcoinHeist, Elmougy &amp; Liu (2023) added actor features in Elliptic++, and Bellei et al. (2024) introduced Elliptic2 for subgraph detection. Safar et al. (2026) showed that Elliptic&apos;s local features include address-level aggregates from future block <span className="mono">575,059</span> and that splits share addresses.
        </p>
        <p className="muted" style={{ margin: "0 0 10px" }}>
          <strong>Tabular Trees vs. Static &amp; Dynamic GNNs:</strong> XGBoost (Chen &amp; Guestrin, 2016) frequently outperforms deep models on tabular data with uninformative features and irregular boundaries (Grinsztajn et al., 2022). We benchmark GCN (Kipf &amp; Welling, 2017), GraphSAGE (Hamilton et al., 2017), GAT (Veličković et al., 2018), and temporal-gated hybrids (cf. EvolveGCN, Pareja et al., 2020) under strict rolling-origin splits.
        </p>
        <p className="muted" style={{ margin: 0 }}>
          <strong>Calibration, Drift, Abstention &amp; Grounding:</strong> Post-hoc Platt scaling (1999), Isotonic regression (Zadrozny &amp; Elkan, 2002), and temperature scaling (Guo et al., 2017) reduce ECE; drift monitors (Gama et al., 2014) and selective classification (Geifman &amp; El-Yaniv, 2017) trade coverage for risk; and SHAP-style attribution (Lundberg &amp; Lee, 2017) plus deterministic <span className="mono">verify_report</span> anchor investigative narratives.
        </p>
      </section>

      {/* 1. Protocol & Hypotheses */}
      <section id="sec-protocol" className="section">
        <h2 className="section-title">1. Pre-Registered Protocol &amp; Hypotheses</h2>
        <p className="muted">
          All experiments follow the Evaluation Protocol (v1.0 + Amendments A1–A8): scalers, calibrators, and operating thresholds are fit strictly on training/validation steps; unknown (<span className="mono">-1</span>) labels are excluded from metric computation; stochastic models run across 5 seeds (<span className="mono">[42..46]</span>) with time-block bootstrap 95% intervals.
        </p>
        <div style={{ overflowX: "auto" }}>
          <table>
            <thead>
              <tr>
                <th>ID</th>
                <th>Hypothesis</th>
                <th>Outcome</th>
                <th>Clean-HEAD Evidence</th>
              </tr>
            </thead>
            <tbody>
              <tr>
                <td className="mono">H1</td>
                <td>Static GNNs beat tuned tabular baselines</td>
                <td><span className="badge badge-danger">Negative / Refuted</span></td>
                <td>Best static GNN (<span className="mono">graphsage_2layer_both</span> AP <span className="mono">0.4235</span>) &lt; XGBoost (<span className="mono">0.6744</span>)</td>
              </tr>
              <tr>
                <td className="mono">H2</td>
                <td>Temporal hybrid beats static graph on rolling windows</td>
                <td><span className="badge badge-danger">Not Supported</span></td>
                <td>Beats static-no-temporal outside 1-std on <span className="mono">0/4</span> rolling windows (<span className="mono">w1..w4</span>)</td>
              </tr>
              <tr>
                <td className="mono">H3</td>
                <td>Unsupervised feature drift fires before step-43 collapse</td>
                <td><span className="badge badge-danger">Negative</span></td>
                <td><span className="mono">first_alert_step = None</span> prior to step 43</td>
              </tr>
              <tr>
                <td className="mono">H4</td>
                <td>Abstention lowers selective risk below always-predict</td>
                <td><span className="badge badge-warn">Mixed / Cov-Dependent</span></td>
                <td>Supported at <span className="mono">0.50</span> cov (<span className="mono">0.0073</span>); overlapping CIs at <span className="mono">0.9874</span> cov</td>
              </tr>
              <tr>
                <td className="mono">H5</td>
                <td>Local explanation deletion beats random/global</td>
                <td><span className="badge badge-ok">Supported (XGB)</span></td>
                <td>XGBoost vs random <span className="mono">0.8030</span>, vs global <span className="mono">0.0988</span> (<span className="mono">n=100</span>)</td>
              </tr>
              <tr>
                <td className="mono">H6</td>
                <td>Grounded retrieval + verifier cuts unsupported claims</td>
                <td><span className="badge badge-ok">Supported</span></td>
                <td>Unsupported rate <span className="mono">1.0000 (S1) / 0.9056 (S2) → 0.0000 (S3)</span></td>
              </tr>
            </tbody>
          </table>
        </div>
      </section>

      {/* 2. Datasets & Leakage Caveats */}
      <section id="sec-datasets" className="section">
        <h2 className="section-title">2. Datasets &amp; Feature-Level Leakage Caveats</h2>
        <div className="grid-3" style={{ marginTop: 12 }}>
          <div className="card">
            <h3 style={{ margin: "0 0 6px", fontSize: "0.98rem" }}>Elliptic (Primary)</h3>
            <p className="muted" style={{ margin: 0, fontSize: "0.85rem" }}>
              203,769 transactions, 234,355 edges, 49 steps (2016-01 to 2017-10, mostly pre-SegWit). 4,545 illicit, 42,019 licit, 157,205 unknown.
            </p>
          </div>
          <div className="card">
            <h3 style={{ margin: "0 0 6px", fontSize: "0.98rem" }}>Elliptic++ (Private Research)</h3>
            <p className="muted" style={{ margin: 0, fontSize: "0.85rem" }}>
              182 TX features + 822,942 addresses (55 features). Excluded from public web serving per <span className="mono">Decision D-27</span>.
            </p>
          </div>
          <div className="card">
            <h3 style={{ margin: "0 0 6px", fontSize: "0.98rem" }}>BitcoinHeist (Retired Engine W)</h3>
            <p className="muted" style={{ margin: 0, fontSize: "0.85rem" }}>
              2,916,697 rows (2011–2018). Held-out 2016–2017 PR-AUC <span className="mono">0.0318</span> vs <span className="mono">0.0256</span> base rate; retired from serving.
            </p>
          </div>
        </div>
        <div className="banner banner-warn" style={{ marginTop: 14 }}>
          <strong>Methodological Caveat (Decision D-26):</strong> Per DFRWS USA 2026 (<em>&ldquo;The Enemy of Reproducibility is Opacity&rdquo;</em>), Elliptic local features include address-level aggregates computed at one future reference time (block <span className="mono">575,059</span>), and train/test splits share addresses. Accordingly, we describe all Elliptic results strictly as <strong>chronological splits with feature-level leakage caveats</strong>.
        </div>
      </section>

      {/* 3. Quantitative Results */}
      <section id="sec-results" className="section">
        <h2 className="section-title">3. Quantitative Results (Clean-HEAD Manifests)</h2>
        <div style={{ overflowX: "auto", marginBottom: 18 }}>
          <table>
            <thead>
              <tr>
                <th>Experiment / Model</th>
                <th>AP (Mean ± Std)</th>
                <th>F1 (Mean ± Std)</th>
                <th>Notes</th>
              </tr>
            </thead>
            <tbody>
              <tr>
                <td>E2 XGBoost (engineered)</td>
                <td className="mono">0.6744 ± 0.0000</td>
                <td className="mono">0.7078 ± 0.0000</td>
                <td>Pre-shift <span className="mono">0.8870</span> → Post-shift <span className="mono">0.0387</span></td>
              </tr>
              <tr>
                <td>E2 XGBoost (native 165)</td>
                <td className="mono">0.6719 ± 0.0000</td>
                <td className="mono">0.7165 ± 0.0000</td>
                <td>Served artifact (<span className="mono">Platt</span> ECE <span className="mono">0.0242</span>)</td>
              </tr>
              <tr>
                <td>E2 Random Forest (engineered)</td>
                <td className="mono">0.6644 ± 0.0010</td>
                <td className="mono">0.7177 ± 0.0064</td>
                <td>5 seeds</td>
              </tr>
              <tr>
                <td>E2 Logistic Regression (native)</td>
                <td className="mono">0.2086 ± 0.0000</td>
                <td className="mono">0.3604 ± 0.0000</td>
                <td>Linear baseline</td>
              </tr>
              <tr>
                <td>E3 GCN (2-layer incoming)</td>
                <td className="mono">0.2883 ± 0.0297</td>
                <td className="mono">0.3047</td>
                <td>Static GNN baseline</td>
              </tr>
              <tr>
                <td>E3 GAT (2-layer incoming)</td>
                <td className="mono">0.2871 ± 0.0380</td>
                <td className="mono">0.3276</td>
                <td>Static GNN baseline</td>
              </tr>
              <tr>
                <td>E3 GraphSAGE (2-layer both)</td>
                <td className="mono">0.4235 ± 0.0365</td>
                <td className="mono">0.4441 ± 0.0289</td>
                <td>Lower-performing comparison (H1 negative)</td>
              </tr>
              <tr>
                <td>E6 Hybrid Gated (<span className="mono">hybrid_full</span>)</td>
                <td className="mono">0.5248 ± 0.0533</td>
                <td className="mono">0.5191 ± 0.0439</td>
                <td>H2 not supported on <span className="mono">w1..w4</span> (static: <span className="mono">0.5246</span>)</td>
              </tr>
              <tr>
                <td>E11 Heuristics (<span className="mono">fanout_ge_10</span>)</td>
                <td className="mono">0.0569</td>
                <td className="mono">0.0000</td>
                <td>Precision <span className="mono">0.0000</span>, Recall <span className="mono">0.0000</span></td>
              </tr>
              <tr>
                <td>E12 Elliptic++ TX XGBoost</td>
                <td className="mono">0.6823 ± 0.0000</td>
                <td className="mono">0.7139 ± 0.0000</td>
                <td>182 features (private research, D-27)</td>
              </tr>
              <tr>
                <td>E13 Elliptic++ Actor XGBoost</td>
                <td className="mono">0.2693 ± 0.0000</td>
                <td className="mono">0.3557 ± 0.0000</td>
                <td>Address-disjoint split (private research)</td>
              </tr>
            </tbody>
          </table>
        </div>

        <div style={{ display: "grid", gap: 16 }}>
          <ModelComparisonChart />
          <PerStepShiftChart series={claimsData.per_step_series} />
        </div>
      </section>

      {/* 4. Reliability & Explainability */}
      <section id="sec-reliability" className="section">
        <h2 className="section-title">4. Calibration, Abstention &amp; Explainability</h2>
        <div style={{ display: "grid", gap: 16, marginBottom: 16 }}>
          <DriftAndPsiChart />
          <div className="card">
            <h3 style={{ margin: "0 0 6px", fontSize: "1rem" }}>Calibration Comparison (E7)</h3>
            <CalibrationChart activeIdx={1} />
          </div>
          <div className="card">
            <h3 style={{ margin: "0 0 6px", fontSize: "1rem" }}>Missing-Attribute Robustness (E15)</h3>
            <MissingnessChart activeIdx={0} />
          </div>
          <div className="card">
            <h3 style={{ margin: "0 0 10px", fontSize: "1rem" }}>Generated Publication Figures (200 DPI, Clean-HEAD Manifests)</h3>
            <div className="grid-2">
              <figure style={{ margin: 0 }}>
                <img src="/paper-figures/fig0_data_audit.png" alt="Figure 0: Data Audit and Leakage Remediation" style={{ width: "100%", borderRadius: 8, border: "1px solid var(--glass-border)" }} />
                <figcaption className="muted" style={{ fontSize: "0.78rem", marginTop: 4 }}>Fig. 0: Dataset class/unknown composition and before/after leakage-fix reconciliation.</figcaption>
              </figure>
              <figure style={{ margin: 0 }}>
                <img src="/paper-figures/fig1_model_ladder.png" alt="Figure 1: Model Ladder Comparison" style={{ width: "100%", borderRadius: 8, border: "1px solid var(--glass-border)" }} />
                <figcaption className="muted" style={{ fontSize: "0.78rem", marginTop: 4 }}>Fig. 1: Model ladder AP on Elliptic test steps 40–49 (base rate 0.0569).</figcaption>
              </figure>
              <figure style={{ margin: 0 }}>
                <img src="/paper-figures/fig2_step43_shift.png" alt="Figure 2: Step 43 Collapse" style={{ width: "100%", borderRadius: 8, border: "1px solid var(--glass-border)" }} />
                <figcaption className="muted" style={{ fontSize: "0.78rem", marginTop: 4 }}>Fig. 2: Per-step XGBoost AP &amp; F1 showing step-43 collapse.</figcaption>
              </figure>
              <figure style={{ margin: 0 }}>
                <img src="/paper-figures/fig3_drift_psi.png" alt="Figure 3: Feature Drift vs Score PSI" style={{ width: "100%", borderRadius: 8, border: "1px solid var(--glass-border)" }} />
                <figcaption className="muted" style={{ fontSize: "0.78rem", marginTop: 4 }}>Fig. 3: Feature drift (no pre-43 alert) vs Score PSI (alert at step 43).</figcaption>
              </figure>
              <figure style={{ margin: 0 }}>
                <img src="/paper-figures/fig4_calibration_abstention.png" alt="Figure 4: Calibration and Abstention" style={{ width: "100%", borderRadius: 8, border: "1px solid var(--glass-border)" }} />
                <figcaption className="muted" style={{ fontSize: "0.78rem", marginTop: 4 }}>Fig. 4: Calibration ECE/Brier (E7) and selective risk with 95% CIs (H4).</figcaption>
              </figure>
              <figure style={{ margin: 0 }}>
                <img src="/paper-figures/fig5_missingness_e15.png" alt="Figure 5: Missingness and Reporting" style={{ width: "100%", borderRadius: 8, border: "1px solid var(--glass-border)" }} />
                <figcaption className="muted" style={{ fontSize: "0.78rem", marginTop: 4 }}>Fig. 5: Feature missingness (E15) and deterministic verification unsupported-claim rates (E14).</figcaption>
              </figure>
            </div>
          </div>
        </div>
        <div className="grid-2" style={{ marginTop: 12 }}>
          <div className="card">
            <h3 style={{ margin: "0 0 6px", fontSize: "0.98rem" }}>Calibration &amp; Fusion (E7, E9)</h3>
            <p className="muted" style={{ margin: 0, fontSize: "0.86rem" }}>
              Raw XGBoost pooled ECE (<span className="mono">0.0479</span>) drops to <span className="mono">0.0242</span> under Platt scaling and <span className="mono">0.0183</span> under Isotonic regression. <span className="mono">StateAwareFusion</span> achieves F1 <span className="mono">0.7193</span> and ECE <span className="mono">0.0174</span>.
            </p>
          </div>
          <div className="card">
            <h3 style={{ margin: "0 0 6px", fontSize: "0.98rem" }}>Deletion Fidelity (E10, H5)</h3>
            <p className="muted" style={{ margin: 0, fontSize: "0.86rem" }}>
              Across <span className="mono">n=100</span> flagged cases per model class, local perturbation explanations outperform random-10 deletion for XGBoost (<span className="mono">+0.8030</span>) and Random Forest (<span className="mono">+0.5130</span>), with synthetic planted-motif recovery of <span className="mono">1.0000</span>.
            </p>
          </div>
        </div>
      </section>

      {/* 5. Grounded Reporting */}
      <section id="sec-reporting" className="section">
        <h2 className="section-title">5. Verifier-Gated Grounded Reporting (E14, H6)</h2>
        <p className="muted" style={{ margin: 0 }}>
          Evaluated across <span className="mono">n=30</span> real Elliptic test cases and two local LLM families (<span className="mono">gemma3:4b</span> and <span className="mono">qwen3.5:4b</span>). Unconstrained generation (<span className="mono">S1</span>) produced <span className="mono">1.0000</span> unsupported-claim rate; retrieval without verification (<span className="mono">S2</span>) produced <span className="mono">0.9056</span>; pairing retrieval with deterministic <span className="mono">verify_report</span> (<span className="mono">S3</span>) reduced unsupported claims to <span className="mono">0.0000</span>.
        </p>
      </section>

      {/* 5b. Discussion */}
      <section id="sec-discussion" className="section">
        <h2 className="section-title">Discussion</h2>
        <p className="muted" style={{ margin: "0 0 10px" }}>
          On chronological Elliptic splits, tuned tabular XGBoost (<span className="mono">0.6744</span> AP) beat static GraphSAGE (<span className="mono">0.4235 ± 0.0365</span>), GCN (<span className="mono">0.2883</span>), GAT (<span className="mono">0.2871</span>), and temporal hybrid gating (<span className="mono">0.5248 ± 0.0533</span>), and every model collapsed after step 43 (<span className="mono">0.8870 → 0.0387</span>). Elliptic&apos;s 165 features already fold in local neighborhood statistics and block-575,059 address-level aggregates, leaving 1-hop message passing with <span className="mono">77.15%</span> unlabeled nodes little new structural signal; removing temporal gating (<span className="mono">hybrid_static_no_temporal</span>, <span className="mono">0.5246</span>) matched <span className="mono">hybrid_full</span> and outperformed it on rolling windows <span className="mono">w3</span> and <span className="mono">w4</span>.
        </p>
        <p className="muted" style={{ margin: 0 }}>
          Three failure modes stand out: <span className="mono">fanout_ge_10</span> scored <span className="mono">0.0000</span> precision/recall because high-fan-out batching occurs mostly in licit exchange payouts; feature-mean drift stayed silent before step 43 while Score PSI fired at step 43; and in E14 S2, <span className="mono">qwen3.5:4b</span> paraphrased feature indices into unverified prose (<span className="mono">1.0000</span> unsupported, <span className="mono">0.0000</span> survival under <span className="mono">verify_report</span>; <span className="mono">gemma3:4b</span> <span className="mono">0.8111</span> unsupported, <span className="mono">0.1889</span> survival). Point-in-time raw chain extraction without future aggregates is required before any live-scoring model can be evaluated.
        </p>
      </section>

      {/* 5c. Conclusion */}
      <section id="sec-conclusion" className="section">
        <h2 className="section-title">Conclusion</h2>
        <p className="muted" style={{ margin: 0 }}>
          Under strict chronological splits on Elliptic, Elliptic++, and BitcoinHeist, tuned tabular XGBoost (<span className="mono">0.6744</span> AP) outperforms static and temporal-gated GNNs, while all tested models collapse after step 43 (<span className="mono">0.8870 → 0.0387</span>) with zero lead time from feature-mean drift and <span className="mono">0.0000</span> precision/recall from standalone degree heuristics. Validation-fitted Platt scaling (ECE <span className="mono">0.0479 → 0.0242</span>), selective abstention at <span className="mono">0.50</span> coverage (risk <span className="mono">0.0281 → 0.0073</span>), and deterministic <span className="mono">verify_report</span> gating (<span className="mono">1.0000 → 0.0000</span>) bound overconfidence and ungrounded LLM narratives.
        </p>
      </section>

      {/* 6. Explicit Limitations */}
      <section id="sec-limitations" className="section">
        <h2 className="section-title">6. Limitations &amp; Responsible Use</h2>
        <ul style={{ margin: "10px 0 0", paddingLeft: 20 }}>
          <li>Outputs are probabilistic investigative leads for human review, never findings of fact or identity/ownership/guilt determinations.</li>
          <li>Dataset annotations are provider labels, not ground truth; <span className="mono">157,205</span> Elliptic nodes are unlabeled (<span className="mono">unknown</span>).</li>
          <li>Bitcoin only; non-Bitcoin chains are rejected as unsupported.</li>
          <li>Live model scoring on current 2026 chain data is disabled (<span className="mono">Decision D-25</span>, Track L deferred).</li>
          <li>At <span className="mono">50%</span> missing attributes (E15), XGBoost AP degrades from <span className="mono">0.6710</span> to <span className="mono">0.2237</span>.</li>
        </ul>
      </section>

      {/* 7. References & Citation */}
      <section id="sec-references" className="section" style={{ borderBottom: 0 }}>
        <h2 className="section-title">7. References &amp; Citation</h2>
        <ol style={{ margin: "10px 0 16px", paddingLeft: 20, fontSize: "0.88rem" }}>
          <li>Weber, M., et al. (2019). <em>Anti-Money Laundering in Bitcoin: Experimenting with Graph Convolutional Networks for Financial Forensics.</em> KDD Workshop (<a href="https://arxiv.org/abs/1908.02591" target="_blank" rel="noreferrer" style={{ color: "var(--accent-strong)" }}>arXiv:1908.02591</a>).</li>
          <li>Hamilton, W. L., Ying, R., &amp; Leskovec, J. (2017). <em>Inductive Representation Learning on Large Graphs.</em> NeurIPS (<a href="https://arxiv.org/abs/1706.02216" target="_blank" rel="noreferrer" style={{ color: "var(--accent-strong)" }}>arXiv:1706.02216</a>).</li>
          <li>Akcora, C. G., Gel, Y. R., &amp; Kantarcioglu, M. (2020). <em>BitcoinHeist: Topological Data Analysis for Ransomware Prediction on the Bitcoin Blockchain.</em> IEEE TKDE (<a href="https://arxiv.org/abs/1906.07852" target="_blank" rel="noreferrer" style={{ color: "var(--accent-strong)" }}>arXiv:1906.07852</a>).</li>
          <li>Meiklejohn, S., et al. (2013). <em>A Fistful of Bitcoins: Characterizing Payments Among Men with No Names.</em> ACM IMC (<a href="https://doi.org/10.1145/2504730.2504747" target="_blank" rel="noreferrer" style={{ color: "var(--accent-strong)" }}>DOI:10.1145/2504730.2504747</a>).</li>
          <li>Chen, T., &amp; Guestrin, C. (2016). <em>XGBoost: A Scalable Tree Boosting System.</em> ACM KDD (<a href="https://arxiv.org/abs/1603.02754" target="_blank" rel="noreferrer" style={{ color: "var(--accent-strong)" }}>arXiv:1603.02754</a>).</li>
          <li>Safar, M., Pluskal, J., Vesely, V., &amp; Rysavy, O. (2026). <em>The Enemy of Reproducibility is Opacity.</em> DFRWS USA 2026 (<a href="https://dfrws.org/wp-content/uploads/2026/04/DFRWS_USA_2026_Camera_Ready_Paper_65.pdf" target="_blank" rel="noreferrer" style={{ color: "var(--accent-strong)" }}>PDF</a>).</li>
        </ol>

        <div className="card">
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 8 }}>
            <strong>BibTeX Citation</strong>
            <button type="button" className="btn btn-sm no-print" onClick={copyBibtex}>
              {copiedBib ? "Copied ✓" : "Copy"}
            </button>
          </div>
          <pre className="mono" style={{ margin: 0, overflowX: "auto", fontSize: "0.78rem" }}>{BIBTEX}</pre>
        </div>
      </section>

      {/* Appendices A-C */}
      <section id="sec-appendices" className="section" style={{ borderBottom: 0 }}>
        <h2 className="section-title">Appendices A–C: Primary-Source Verification Dossier</h2>
        <div style={{ display: "grid", gap: 14, marginTop: 12 }}>
          <div className="card">
            <h3 style={{ margin: "0 0 8px", fontSize: "1rem" }}>Appendix A: Claims-to-Primary-Sources Map</h3>
            <div style={{ overflowX: "auto" }}>
              <table>
                <thead>
                  <tr><th>Experiment / Claim</th><th>Primary Manifest</th><th>Verified Value</th><th>Status</th></tr>
                </thead>
                <tbody>
                  <tr><td>E2 XGBoost (Engineered)</td><td className="mono">phase2_baselines/manifest.json</td><td className="mono">AP 0.6744 (F1 0.7078)</td><td>Verified</td></tr>
                  <tr><td>E2 XGBoost (Native 165)</td><td className="mono">phase2_baselines/manifest.json</td><td className="mono">AP 0.6719 (F1 0.7165)</td><td>Verified</td></tr>
                  <tr><td>E2 Random Forest / LogReg</td><td className="mono">phase2_baselines/manifest.json</td><td className="mono">AP 0.6644 / 0.2086</td><td>Verified</td></tr>
                  <tr><td>E3 GraphSAGE (H1 Negative)</td><td className="mono">phase3_graph_temporal/manifest.json</td><td className="mono">AP 0.4235 ± 0.0365</td><td>Verified</td></tr>
                  <tr><td>E6 Hybrid Gated (H2 Not Supported)</td><td className="mono">phase3_graph_temporal/manifest.json</td><td className="mono">AP 0.5248 ± 0.0533 (0/4 windows)</td><td>Verified</td></tr>
                  <tr><td>E5 Pre/Post Step-43 Shift</td><td className="mono">phase2_baselines/manifest.json</td><td className="mono">0.8870 → 0.0387</td><td>Verified</td></tr>
                  <tr><td>E7 Calibration / E9 Fusion</td><td className="mono">phase4_reliability/manifest.json</td><td className="mono">ECE 0.0479 → 0.0242 (Platt) / F1 0.7193</td><td>Verified</td></tr>
                  <tr><td>E8 Drift (H3) / Abstention (H4)</td><td className="mono">phase4_reliability/manifest.json</td><td className="mono">Drift None (PSI 43) / Cov 0.50: 0.0073</td><td>Verified</td></tr>
                  <tr><td>E10 Explainability / E11 Heuristics</td><td className="mono">phase5_explain_actors/manifest.json</td><td className="mono">+0.8030 gap / Prec 0.0000, Rec 0.0000</td><td>Verified</td></tr>
                  <tr><td>E13 Actor XGBoost (Private)</td><td className="mono">phase5_explain_actors/manifest.json</td><td className="mono">AP 0.2693 (base rate 0.0595)</td><td>Verified</td></tr>
                  <tr><td>E14 Grounded Reporting (n=30)</td><td className="mono">phase6_reporting/manifest.json</td><td className="mono">S1 1.0000 / S2 0.9056 → S3 0.0000</td><td>Verified</td></tr>
                  <tr><td>E15 Missing-Attribute Robustness</td><td className="mono">phase7_robustness/manifest.json</td><td className="mono">0.6710 → 0.2237 (50% missing)</td><td>Verified</td></tr>
                </tbody>
              </table>
            </div>
          </div>

          <div className="grid-2">
            <div className="card">
              <h3 style={{ margin: "0 0 8px", fontSize: "1rem" }}>Appendix B: Splits, Seeds &amp; Hyperparameters</h3>
              <ul style={{ margin: 0, paddingLeft: 18, fontSize: "0.85rem", display: "grid", gap: 6 }}>
                <li><strong>Splits:</strong> Fixed chronological (<span className="mono">1..34 / 35..39 / 40..49</span>), rolling <span className="mono">w1..w4</span>, E13 address-disjoint (<span className="mono">245,667 / 30,756 / 82,998</span>). Unknown (<span className="mono">-1</span>) excluded.</li>
                <li><strong>Seeds &amp; Bootstrap:</strong> <span className="mono">[42..46]</span> with <span className="mono">500</span> time-block bootstraps (E2, E3, E4, E6, E12, E13); seed <span className="mono">42</span> for deterministic runs (E7–E10, E14, E15).</li>
                <li><strong>Models:</strong> <span className="mono">baselines.py</span> XGBoost (<span className="mono">n_estimators=150, max_depth=6, lr=0.08, aucpr</span> + Platt); GNNs (<span className="mono">hidden=64, dropout=0.2, lr=0.005</span>); E14 LLMs (<span className="mono">gemma3:4b, qwen3.5:4b, temp=0.0</span>).</li>
              </ul>
            </div>

            <div className="card">
              <h3 style={{ margin: "0 0 8px", fontSize: "1rem" }}>Appendix C: Primary Citations &amp; Author Notes</h3>
              <ul style={{ margin: 0, paddingLeft: 18, fontSize: "0.85rem", display: "grid", gap: 6 }}>
                <li><strong>Verified in Repo Docs:</strong> <span className="mono">weber2019anti</span> (arXiv:1908.02591) and <span className="mono">safar2026opacity</span> (DFRWS USA 2026).</li>
                <li><strong>Verified Bibliographic Records:</strong> All 17 entries in <span className="mono">refs.bib</span> (including <span className="mono">bellei2024elliptic2</span> full 9-author list, <span className="mono">kipf2017gcn</span>, <span className="mono">velickovic2018gat</span>, <span className="mono">pareja2020evolvegcn</span>, <span className="mono">grinsztajn2022tree</span>, <span className="mono">guo2017calibration</span>, <span className="mono">geifman2017selectivenet</span>, <span className="mono">gama2014survey</span>, <span className="mono">lundberg2017unified</span>) are tracked in <span className="mono">LITERATURE_TO_VERIFY.md</span>.</li>
                <li><strong>Config Note:</strong> <span className="mono">tabular_baselines.json</span> lists <span className="mono">n_estimators: 100</span> while <span className="mono">baselines.py</span> runs <span className="mono">150</span> with early stopping.</li>
              </ul>
            </div>
          </div>
        </div>
      </section>
    </article>
  );
}
