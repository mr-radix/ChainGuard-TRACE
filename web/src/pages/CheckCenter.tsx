import { useEffect, useState } from "react";
import { AccountTab } from "./tabs/AccountTab";
import { ApiSandboxTab } from "./tabs/ApiSandboxTab";
import { BenchmarkExplorerTab } from "./tabs/BenchmarkExplorerTab";
import { BreakItLabsTab } from "./tabs/BreakItLabsTab";
import { GraphUploadTab } from "./tabs/GraphUploadTab";
import { GuidedTourTab } from "./tabs/GuidedTourTab";
import { HeuristicsLabTab } from "./tabs/HeuristicsLabTab";
import { LiveCheckTab } from "./tabs/LiveCheckTab";
import { MethodologyTab } from "./tabs/MethodologyTab";
import { ModelLabTab } from "./tabs/ModelLabTab";
import { RowUploadTab } from "./tabs/RowUploadTab";

export type TabId =
  | "home"
  | "tour"
  | "benchmark"
  | "model-lab"
  | "break-it"
  | "rows"
  | "graph"
  | "heuristics"
  | "live"
  | "api-sandbox"
  | "methodology"
  | "account";

const TABS: { id: TabId; label: string }[] = [
  { id: "home", label: "Playground Home" },
  { id: "tour", label: "5-Min Tour" },
  { id: "benchmark", label: "Benchmark Explorer" },
  { id: "model-lab", label: "Model Lab" },
  { id: "break-it", label: "Break It Labs" },
  { id: "rows", label: "Try Your Own Data (Rows)" },
  { id: "graph", label: "GraphSAGE (Comparison)" },
  { id: "heuristics", label: "Heuristics Lab" },
  { id: "live", label: "Live On-Chain Check" },
  { id: "api-sandbox", label: "API Sandbox" },
  { id: "methodology", label: "Methodology" },
  { id: "account", label: "Account" },
];

const SHAREABLE_TABS = new Set<TabId>(["home", "tour", "benchmark", "model-lab", "break-it", "heuristics", "api-sandbox", "methodology"]);

const PLAYGROUND_PATHS: { id: TabId; title: string; desc: string; tag: string }[] = [
  { id: "tour", title: "Take the 5-minute tour", desc: "Interactive walkthrough with synthetic examples: scores, abstention, drift, and why heuristics are not verdicts.", tag: "Start here" },
  { id: "benchmark", title: "Explore the benchmark", desc: "Inspect Elliptic transactions, calibrated risk, abstention reasons, drift status, and feature attribution.", tag: "Elliptic" },
  { id: "model-lab", title: "Compare models", desc: "Side-by-side Evaluation Cards, step-43 shift chart, rolling windows, and interactive risk-coverage.", tag: "H1-H4" },
  { id: "break-it", title: "\"Break it\" labs", desc: "Precomputed experiments: Time Machine (step-43 collapse), Missing-Data Lab (E15), Calibration Lab (E7).", tag: "Interactive" },
  { id: "rows", title: "Try your own data (Rows)", desc: "Score CSV/pasted rows in the benchmark feature schema with OOD abstention. Ephemeral, never stored.", tag: "Ephemeral" },
  { id: "heuristics", title: "Pattern lab (Heuristics)", desc: "Test peel-chain, fan-in/out, and taint policies on synthetic or small graphs. Pattern status only.", tag: "Pattern status" },
  { id: "live", title: "Check an on-chain item (Facts only)", desc: "Validate Bitcoin tx/address, view Esplora facts, pattern status, and public-list matches. Live model disabled.", tag: "Facts only" },
  { id: "api-sandbox", title: "API sandbox", desc: "Try anonymous endpoints (/health, /v1/models, /v1/public/claims, /v1/heuristics) directly.", tag: "REST API" },
];

function resolveInitialTab(fallback: TabId): TabId {
  if (typeof window === "undefined") return fallback;
  const param = new URLSearchParams(window.location.search).get("tab") as TabId | null;
  if (param && SHAREABLE_TABS.has(param)) return param;
  return fallback;
}

export function CheckCenter({
  initialTab = "home",
  onNavigate,
}: {
  initialTab?: TabId;
  onNavigate?: (view: "docs" | "paper" | "evidence") => void;
}) {
  const [activeTab, setActiveTab] = useState<TabId>(() => resolveInitialTab(initialTab));
  const [authToken, setAuthToken] = useState<string | null>(null);
  const [username, setUsername] = useState<string | null>(null);
  const [copiedLink, setCopiedLink] = useState(false);

  useEffect(() => {
    setActiveTab(resolveInitialTab(initialTab));
  }, [initialTab]);

  const copyShareLink = () => {
    if (!SHAREABLE_TABS.has(activeTab)) return;
    const url = `${window.location.origin}/playground?tab=${encodeURIComponent(activeTab)}`;
    navigator.clipboard.writeText(url).then(() => {
      setCopiedLink(true);
      setTimeout(() => setCopiedLink(false), 1800);
    });
  };

  return (
    <section className="section tab-panel-enter" style={{ borderBottom: 0 }}>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 10, marginBottom: 14 }}>
        <div>
          <h1 style={{ margin: 0, fontSize: "1.5rem" }}>Public Playground &amp; Check Center</h1>
          <p className="muted" style={{ margin: "2px 0 0", fontSize: "0.86rem" }}>
            Anonymous rate-limited testing · Ephemeral by default (nothing stored or logged) · Graph Upload deferred (Decision D-29)
          </p>
        </div>
        <div style={{ display: "flex", gap: 8, flexWrap: "wrap", alignItems: "center" }}>
          {SHAREABLE_TABS.has(activeTab) && (
            <button type="button" className="btn btn-sm" onClick={copyShareLink}>
              {copiedLink ? "Link Copied ✓" : "Share View Link"}
            </button>
          )}
          {onNavigate && (
            <>
              <button type="button" className="btn btn-sm" onClick={() => onNavigate("docs")}>Docs Portal</button>
              <button type="button" className="btn btn-sm" onClick={() => onNavigate("paper")}>Research Paper</button>
            </>
          )}
          {username && <span className="badge badge-ok">Signed in: {username}</span>}
        </div>
      </div>

      <div role="tablist" aria-label="Check Center tools" style={{ display: "flex", flexWrap: "wrap", gap: 6, marginBottom: 18 }}>
        {TABS.map((t) => (
          <button
            key={t.id}
            type="button"
            role="tab"
            aria-selected={activeTab === t.id}
            className={`btn btn-sm ${activeTab === t.id ? "btn-primary" : ""}`}
            onClick={() => setActiveTab(t.id)}
          >
            {t.label}
          </button>
        ))}
      </div>

      <div key={activeTab} role="tabpanel" className="tab-panel-enter">
        {activeTab === "home" && (
          <div style={{ display: "grid", gap: 14 }}>
            <div className="panel" style={{ borderLeft: "4px solid var(--accent)" }}>
              <strong>Zero-friction, honest research playground.</strong> Choose a path below. Live on-chain queries and uploaded rows are never stored, never logged, and never publicly shareable by link.
            </div>
            <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(240px, 1fr))", gap: 12 }}>
              {PLAYGROUND_PATHS.map((p) => (
                <button
                  key={p.id}
                  type="button"
                  className="panel"
                  onClick={() => setActiveTab(p.id)}
                  style={{ textAlign: "left", cursor: "pointer", display: "grid", gap: 6, alignContent: "start" }}
                >
                  <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 8 }}>
                    <strong style={{ fontSize: "0.98rem" }}>{p.title}</strong>
                    <span className="badge" style={{ whiteSpace: "nowrap", flexShrink: 0 }}>{p.tag}</span>
                  </div>
                  <span className="muted" style={{ fontSize: "0.84rem", lineHeight: 1.45 }}>{p.desc}</span>
                </button>
              ))}
            </div>
          </div>
        )}
        {activeTab === "tour" && <GuidedTourTab onJumpTab={(t) => setActiveTab(t)} />}
        {activeTab === "benchmark" && <BenchmarkExplorerTab authToken={authToken} />}
        {activeTab === "model-lab" && <ModelLabTab />}
        {activeTab === "break-it" && <BreakItLabsTab />}
        {activeTab === "rows" && <RowUploadTab />}
        {activeTab === "graph" && <GraphUploadTab />}
        {activeTab === "heuristics" && <HeuristicsLabTab />}
        {activeTab === "live" && <LiveCheckTab />}
        {activeTab === "api-sandbox" && <ApiSandboxTab />}
        {activeTab === "methodology" && <MethodologyTab />}
        {activeTab === "account" && (
          <AccountTab
            authToken={authToken}
            onAuthChange={(tok, uname) => {
              setAuthToken(tok);
              setUsername(uname);
            }}
          />
        )}
      </div>
    </section>
  );
}
