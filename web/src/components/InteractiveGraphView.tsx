import { useMemo, useState } from "react";

export interface GraphNodeItem {
  id: string;
  label?: string;
  score?: number | null;
  status?: string;
  isCenter?: boolean;
}

export interface GraphEdgeItem {
  source: string;
  target: string;
  amount?: number;
}

interface Props {
  title: string;
  nodes: GraphNodeItem[];
  edges: GraphEdgeItem[];
  onSelectNode?: (id: string) => void;
}

function nodeColor(n: GraphNodeItem): string {
  if (n.isCenter) return "var(--accent-strong)";
  if (n.status === "flag_for_review") return "var(--danger)";
  if (n.status === "low_risk_no_flag") return "var(--ok)";
  if (n.status === "insufficient_evidence" || n.status === "unreliable_period") return "var(--warn)";
  return "var(--forest-sage)";
}

export function InteractiveGraphView({ title, nodes, edges, onSelectNode }: Props) {
  const [selectedId, setSelectedId] = useState<string | null>(nodes[0]?.id ?? null);
  const [showTable, setShowTable] = useState(false);

  const w = 680;
  const h = 320;
  const cx = w / 2;
  const cy = h / 2;

  const layout = useMemo(() => {
    const capped = nodes.slice(0, 32);
    const center = capped.find((n) => n.isCenter);
    const others = capped.filter((n) => n !== center);
    const pos = new Map<string, { x: number; y: number; node: GraphNodeItem }>();

    if (center) {
      pos.set(center.id, { x: cx, y: cy, node: center });
    }
    const rX = Math.min(240, 95 + others.length * 10);
    const rY = Math.min(125, 65 + others.length * 5);
    others.forEach((n, idx) => {
      const ang = (idx / Math.max(others.length, 1)) * Math.PI * 2 - Math.PI / 2;
      const ringFactor = idx % 2 === 0 ? 1 : 0.72;
      pos.set(n.id, {
        x: cx + Math.cos(ang) * rX * (center ? 1 : ringFactor),
        y: cy + Math.sin(ang) * rY * (center ? 1 : ringFactor),
        node: n,
      });
    });
    return pos;
  }, [nodes, cx, cy]);

  const activeNode = nodes.find((n) => n.id === selectedId) ?? nodes[0];

  return (
    <div className="card">
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 8 }}>
        <div>
          <h3 style={{ margin: 0, fontSize: "1rem" }}>{title}</h3>
          <p className="muted" style={{ margin: "2px 0 0", fontSize: "0.8rem" }}>
            {nodes.length} nodes · {edges.length} directed edges · Click or hover any node to inspect
          </p>
        </div>
        <button type="button" className="btn btn-sm" onClick={() => setShowTable((v) => !v)} aria-expanded={showTable}>
          {showTable ? "Show Visual Graph" : "Show Edge Table"}
        </button>
      </div>

      {activeNode && !showTable && (
        <div className="banner banner-info" style={{ marginTop: 10, display: "flex", flexWrap: "wrap", gap: 14, fontSize: "0.82rem" }}>
          <span><strong>Node:</strong> <span className="mono">{activeNode.id}</span></span>
          {activeNode.status && <span><strong>Status:</strong> <span className="mono">{activeNode.status}</span></span>}
          {activeNode.score != null && <span><strong>Score:</strong> <span className="mono">{activeNode.score.toFixed(4)}</span></span>}
        </div>
      )}

      {!showTable ? (
        <div style={{ marginTop: 12, overflowX: "auto" }}>
          <svg
            viewBox={`0 0 ${w} ${h}`}
            role="img"
            aria-label={`${title} interactive node-link graph`}
            style={{ width: "100%", maxWidth: 680, height: "auto", display: "block", borderRadius: 10, background: "var(--glass-alt)" }}
          >
            <defs>
              <marker id="cg-arrow" viewBox="0 0 10 10" refX="18" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
                <path d="M 0 1 L 10 5 L 0 9 z" fill="var(--fg-muted)" opacity="0.7" />
              </marker>
            </defs>

            {edges.slice(0, 60).map((e, idx) => {
              const a = layout.get(e.source);
              const b = layout.get(e.target);
              if (!a || !b) return null;
              const isHighlighted = selectedId === e.source || selectedId === e.target;
              return (
                <line
                  key={`${e.source}-${e.target}-${idx}`}
                  x1={a.x}
                  y1={a.y}
                  x2={b.x}
                  y2={b.y}
                  stroke={isHighlighted ? "var(--accent-strong)" : "var(--fg-muted)"}
                  strokeWidth={isHighlighted ? 2.2 : 1.2}
                  strokeOpacity={isHighlighted ? 0.9 : 0.4}
                  markerEnd="url(#cg-arrow)"
                />
              );
            })}

            {Array.from(layout.values()).map(({ x, y, node }) => {
              const isSel = node.id === selectedId;
              const fill = nodeColor(node);
              const shortLabel = node.label ?? (node.id.length > 10 ? `${node.id.slice(0, 6)}…` : node.id);
              return (
                <g
                  key={node.id}
                  style={{ cursor: "pointer" }}
                  onMouseEnter={() => setSelectedId(node.id)}
                  onClick={() => {
                    setSelectedId(node.id);
                    onSelectNode?.(node.id);
                  }}
                >
                  {isSel && (
                    <circle cx={x} cy={y} r={node.isCenter ? 20 : 16} fill="none" stroke={fill} strokeWidth="2.5" opacity="0.5" />
                  )}
                  <circle cx={x} cy={y} r={node.isCenter ? 13 : 10} fill={fill} stroke="var(--bg)" strokeWidth="2" />
                  <text x={x} y={y + 22} textAnchor="middle" fontSize="10.5" fontWeight={isSel ? 700 : 500} fill="var(--fg)">
                    {shortLabel}
                  </text>
                </g>
              );
            })}
          </svg>
        </div>
      ) : (
        <div style={{ marginTop: 12, overflowX: "auto" }}>
          <table>
            <thead>
              <tr>
                <th>Source</th>
                <th>Target</th>
                {edges.some((e) => e.amount !== undefined) && <th>Amount (BTC)</th>}
              </tr>
            </thead>
            <tbody>
              {edges.slice(0, 40).map((e, i) => (
                <tr key={`${e.source}-${e.target}-${i}`}>
                  <td className="mono">{e.source}</td>
                  <td className="mono">{e.target}</td>
                  {edges.some((ed) => ed.amount !== undefined) && <td className="mono">{e.amount ?? "—"}</td>}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
