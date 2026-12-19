import { useEffect, useState } from "react";
import { ToolIcon } from "../components/ToolIcon";
import { useBackendStatus } from "../lib/backendStatus";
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

const TABS: { id: TabId; label: string; group: string }[] = [
  { id: "home", label: "All Tools", group: "Explore" },
  { id: "tour", label: "5-Min Tour", group: "Explore" },
  { id: "benchmark", label: "Benchmark Explorer", group: "Explore" },
  { id: "model-lab", label: "Model Lab", group: "Models" },
  { id: "break-it", label: "Break It Labs", group: "Models" },
  { id: "rows", label: "Your Data (Rows)", group: "Models" },
  { id: "graph", label: "GraphSAGE", group: "Models" },
  { id: "heuristics", label: "Heuristics Lab", group: "Forensics" },
  { id: "live", label: "Live On-Chain Check", group: "Forensics" },
  { id: "api-sandbox", label: "API Sandbox", group: "Developer" },
  { id: "methodology", label: "Methodology", group: "Developer" },
  { id: "account", label: "Account", group: "Developer" },
];

const SHAREABLE_TABS = new Set<TabId>(["home", "tour", "benchmark", "model-lab", "break-it", "heuristics", "api-sandbox", "methodology"]);
const API_DEPENDENT_TABS = new Set<TabId>(["benchmark", "rows", "graph", "heuristics", "live", "api-sandbox", "account"]);

const PLAYGROUND_GROUPS: {
  group: string;
  items: { id: TabId; title: string; desc: string; tag: string }[];
}[] = [
  {
    group: "Benchmarks & Models",
    items: [
      { id: "benchmark", title: "Benchmark Explorer", desc: "Inspect Elliptic transactions, calibrated risk, abstention reasons, drift status, and feature attribution.", tag: "Elliptic" },
      { id: "model-lab", title: "Model Lab", desc: "Side-by-side Evaluation Cards, step-43 shift chart, rolling windows, and interactive risk-coverage.", tag: "H1–H4" },
      { id: "break-it", title: "\"Break it\" Labs", desc: "Time Machine (step-43 collapse), Missing-Data Lab (E15), and Calibration Lab (E7).", tag: "Interactive" },
      { id: "rows", title: "Try Your Own Data (Rows)", desc: "Score CSV/pasted rows in the benchmark feature schema with OOD abstention. Ephemeral, never stored.", tag: "Ephemeral" },
      { id: "graph", title: "GraphSAGE (Comparison)", desc: "Lower-performing comparison model (H1 negative); graph upload deferred until audited inductive GNN exists.", tag: "Comparison" },
    ],
  },
  {
    group: "Forensics, Live Facts & Developer",
    items: [
      { id: "heuristics", title: "Pattern Lab (Heuristics)", desc: "Test peel-chain, fan-in/out, and taint policies on synthetic or small graphs. Pattern status only.", tag: "Pattern status" },
      { id: "live", title: "Live On-Chain Check", desc: "Validate Bitcoin tx/address, view Esplora facts, pattern status, and public-list matches. Live model disabled.", tag: "Facts only" },
      { id: "api-sandbox", title: "API Sandbox", desc: "Run anonymous REST requests (/health, /v1/models, /v1/public/claims, /v1/heuristics) directly.", tag: "REST API" },
      { id: "methodology", title: "Methodology & Governance", desc: "Protocol splits, known limitations, manifest reconciliation, and privacy/takedown summary.", tag: "Protocol" },
    ],
  },
];

function resolveInitialTab(fallback: TabId): TabId {
  if (typeof window === "undefined") return fallback;
  const param = new URLSearchParams(window.location.search).get("tab") as TabId | null;
  if (param && SHAREABLE_TABS.has(param)) return param;
  return fallback;
}

export function CheckCenter({ initialTab = "home" }: { initialTab?: TabId }) {
  const { status: apiStatus, retry: retryApi } = useBackendStatus();
  const [activeTab, setActiveTab] = useState<TabId>(() => resolveInitialTab(initialTab));
  const [authToken, setAuthToken] = useState<string | null>(null);
  const [username, setUsername] = useState<string | null>(null);
  const [copiedLink, setCopiedLink] = useState(false);

  useEffect(() => {
    setActiveTab(resolveInitialTab(initialTab));
  }, [initialTab]);

  useEffect(() => {
    if (typeof window === "undefined") return;
    if (!window.location.pathname.startsWith("/playground")) return;
    const nextUrl = SHAREABLE_TABS.has(activeTab)
      ? `/playground?tab=${encodeURIComponent(activeTab)}`
      : "/playground";
    if (window.location.pathname + window.location.search !== nextUrl) {
      window.history.replaceState({}, "", nextUrl);
    }
  }, [activeTab]);

  const currentTabMeta = TABS.find((t) => t.id === activeTab) ?? TABS[0];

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
          <div className="muted mono" style={{ fontSize: "0.74rem", letterSpacing: "0.04em" }}>
            PLAYGROUND / {currentTabMeta.group.toUpperCase()} / {currentTabMeta.label.toUpperCase()}
          </div>
          <h1 style={{ margin: "2px 0 0", fontSize: "1.5rem" }}>Public Playground &amp; Check Center</h1>
          <p className="muted" style={{ margin: "2px 0 0", fontSize: "0.85rem" }}>
            Anonymous rate-limited testing · Ephemeral by default (nothing stored or logged)
          </p>
        </div>
        <div style={{ display: "flex", gap: 8, flexWrap: "wrap", alignItems: "center" }}>
          {activeTab !== "home" && (
            <button type="button" className="btn btn-sm" onClick={() => setActiveTab("home")}>
              ← All Tools
            </button>
          )}
          {SHAREABLE_TABS.has(activeTab) && (
            <button type="button" className="btn btn-sm" onClick={copyShareLink}>
              {copiedLink ? "Link Copied ✓" : "Share View Link"}
            </button>
          )}
          {username && <span className="badge badge-ok">Signed in: {username}</span>}
        </div>
      </div>

      {/* Compact Segmented Workbench Toolbar */}
      <div role="tablist" aria-label="Check Center tools" className="pg-toolbar">
        {TABS.map((t) => (
          <button
            key={t.id}
            type="button"
            role="tab"
            aria-selected={activeTab === t.id}
            className={`btn btn-sm ${activeTab === t.id ? "btn-primary" : ""}`}
            style={activeTab === t.id ? undefined : { background: "transparent", borderColor: "transparent" }}
            onClick={() => setActiveTab(t.id)}
          >
            {t.label}
          </button>
        ))}
      </div>

      {apiStatus === "offline" && (
        <div className="banner banner-warn" role="status" style={{ marginBottom: 14, display: "flex", justifyContent: "space-between", alignItems: "center", gap: 12, flexWrap: "wrap" }}>
          <div>
            <strong>Backend API Offline:</strong>{" "}
            {API_DEPENDENT_TABS.has(activeTab)
              ? "This tool requires the backend API, which is currently unreachable. Client-side tabs (5-Min Tour, Model Lab, Break It Labs, Methodology) still work offline."
              : "Live API tools (Benchmark Explorer, Row/Graph Scoring, Heuristics, Live Check, API Sandbox) are unavailable, while bundled offline tools remain active."}
          </div>
          <button type="button" className="btn btn-sm" onClick={retryApi}>
            Retry Connection
          </button>
        </div>
      )}

      {(apiStatus === "checking" || apiStatus === "waking") && API_DEPENDENT_TABS.has(activeTab) && (
        <div className="banner banner-info" role="status" aria-live="polite" style={{ marginBottom: 14 }}>
          <div className="cg-loading-row">
            <span className="cg-spinner" aria-hidden="true" />
            <span>
              {apiStatus === "waking"
                ? "Backend API is waking from idle (Render free tier may take ~20s)…"
                : "Connecting to backend API…"}
            </span>
          </div>
        </div>
      )}

      <div key={activeTab} role="tabpanel" className="tab-panel-enter">
        {activeTab === "home" && (
          <div style={{ display: "grid", gap: 18 }}>
            {/* Featured Guided Tour Banner */}
            <div className="pg-featured">
              <div style={{ maxWidth: 680 }}>
                <span className="badge badge-ok" style={{ marginBottom: 8 }}>Start Here · 5-Minute Tour</span>
                <h2 style={{ margin: "0 0 6px", fontSize: "1.22rem" }}>New to ChainGuard-TRACE? Take the interactive tour</h2>
                <p className="muted" style={{ margin: 0, fontSize: "0.88rem", lineHeight: 1.5 }}>
                  Walk through synthetic examples of calibrated risk, abstention, step-43 temporal collapse, heuristic pattern status, and why live ML scoring stays disabled.
                </p>
              </div>
              <button type="button" className="btn btn-primary" onClick={() => setActiveTab("tour")}>
                Start 5-Min Tour →
              </button>
            </div>

            {PLAYGROUND_GROUPS.map((grp) => (
              <div key={grp.group} style={{ display: "grid", gap: 10 }}>
                <h2 className="muted" style={{ margin: 0, fontSize: "0.8rem", fontWeight: 700, letterSpacing: "0.05em", textTransform: "uppercase" }}>
                  {grp.group}
                </h2>
                <div className="pg-grid">
                  {grp.items.map((p) => (
                    <button
                      key={p.id}
                      type="button"
                      className="panel"
                      onClick={() => setActiveTab(p.id)}
                      style={{ textAlign: "left", cursor: "pointer", display: "grid", gap: 8, alignContent: "start" }}
                    >
                      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 10 }}>
                        <div style={{ display: "flex", alignItems: "center", gap: 10, minWidth: 0 }}>
                          <ToolIcon id={p.id} size={34} />
                          <strong style={{ fontSize: "0.98rem" }}>{p.title}</strong>
                        </div>
                        <span className="badge" style={{ whiteSpace: "nowrap", flexShrink: 0 }}>{p.tag}</span>
                      </div>
                      <span className="muted" style={{ fontSize: "0.84rem", lineHeight: 1.48 }}>{p.desc}</span>
                    </button>
                  ))}
                </div>
              </div>
            ))}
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
