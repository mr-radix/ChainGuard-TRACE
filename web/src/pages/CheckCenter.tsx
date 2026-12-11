import { useEffect, useState } from "react";
import { AccountTab } from "./tabs/AccountTab";
import { BenchmarkExplorerTab } from "./tabs/BenchmarkExplorerTab";
import { GraphUploadTab } from "./tabs/GraphUploadTab";
import { HeuristicsLabTab } from "./tabs/HeuristicsLabTab";
import { LiveCheckTab } from "./tabs/LiveCheckTab";
import { MethodologyTab } from "./tabs/MethodologyTab";
import { ModelLabTab } from "./tabs/ModelLabTab";
import { RowUploadTab } from "./tabs/RowUploadTab";

export type TabId =
  | "benchmark"
  | "model-lab"
  | "rows"
  | "graph"
  | "heuristics"
  | "live"
  | "methodology"
  | "account";

const TABS: { id: TabId; label: string }[] = [
  { id: "benchmark", label: "Benchmark Explorer" },
  { id: "model-lab", label: "Model Lab" },
  { id: "rows", label: "Try Your Own Data (Rows)" },
  { id: "graph", label: "GraphSAGE (Comparison)" },
  { id: "heuristics", label: "Heuristics Lab" },
  { id: "live", label: "Live On-Chain Check" },
  { id: "methodology", label: "Methodology" },
  { id: "account", label: "Account" },
];

export function CheckCenter({ initialTab = "benchmark" }: { initialTab?: TabId }) {
  const [activeTab, setActiveTab] = useState<TabId>(initialTab);
  const [authToken, setAuthToken] = useState<string | null>(null);
  const [username, setUsername] = useState<string | null>(null);

  useEffect(() => {
    setActiveTab(initialTab);
  }, [initialTab]);

  return (
    <section className="section tab-panel-enter" style={{ borderBottom: 0 }}>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 10, marginBottom: 14 }}>
        <div>
          <h1 style={{ margin: 0, fontSize: "1.5rem" }}>Check Center</h1>
          <p className="muted" style={{ margin: "2px 0 0", fontSize: "0.86rem" }}>
            Anonymous rate-limited testing · Graph Upload deferred until audited inductive GNN exists (Decision D-29)
          </p>
        </div>
        {username && <span className="badge badge-ok">Signed in: {username}</span>}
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
        {activeTab === "benchmark" && <BenchmarkExplorerTab authToken={authToken} />}
        {activeTab === "model-lab" && <ModelLabTab />}
        {activeTab === "rows" && <RowUploadTab />}
        {activeTab === "graph" && <GraphUploadTab />}
        {activeTab === "heuristics" && <HeuristicsLabTab />}
        {activeTab === "live" && <LiveCheckTab />}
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
