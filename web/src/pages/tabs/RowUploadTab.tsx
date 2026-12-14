import { useState } from "react";
import { buildDemoRows } from "../../content/demoFixtures";
import { apiUrl } from "../../lib/api";

interface RowResult {
  row_index: number;
  decision_status: string;
  abstention_reason: string;
  calibrated_risk: number;
  ood_distance: number | null;
  missing_fraction: number;
  model_id: string;
  version: string;
  banner: string;
}

function csvSafeCell(val: unknown): string {
  const s = String(val ?? "");
  const escaped = /^[=+\-@\t\r]/.test(s) ? `'${s}` : s;
  return `"${escaped.replaceAll('"', '""')}"`;
}

export function RowUploadTab() {
  const [jsonText, setJsonText] = useState<string>(() => JSON.stringify(buildDemoRows("normal"), null, 2));
  const [results, setResults] = useState<RowResult[] | null>(null);
  const [demoNotice, setDemoNotice] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  async function downloadTemplate() {
    setError(null);
    try {
      const res = await fetch(apiUrl("/v1/public/score/rows/template"));
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const data = await res.json();
      const blob = new Blob([`${data.csv_header}\n`], { type: "text/csv;charset=utf-8" });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = "chainguard_feature_template.csv";
      a.click();
      URL.revokeObjectURL(url);
    } catch (err) {
      setError(`Could not fetch row template: ${String(err)}`);
    }
  }

  async function loadSyntheticExample() {
    setError(null);
    try {
      const res = await fetch(apiUrl("/v1/public/score/rows/template"));
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const data = await res.json();
      const cols = data.feature_cols as string[];
      const row: Record<string, number> = {};
      cols.forEach((c, idx) => {
        row[c] = Number((Math.sin(idx + 1) * 0.25).toFixed(4));
      });
      setJsonText(JSON.stringify([row], null, 2));
    } catch (err) {
      setError(`Could not load synthetic example row: ${String(err)}`);
    }
  }

  function loadPreset(variant: "normal" | "ood" | "missing") {
    setError(null);
    setDemoNotice(null);
    setJsonText(JSON.stringify(buildDemoRows(variant), null, 2));
  }

  async function submitRows() {
    setLoading(true);
    setError(null);
    setDemoNotice(null);
    let parsed: unknown;
    try {
      parsed = JSON.parse(jsonText);
    } catch (err) {
      setError(`Invalid JSON rows: ${String(err)}`);
      setLoading(false);
      return;
    }

    try {
      const rows = (Array.isArray(parsed) ? parsed : [parsed]) as Record<string, number | null>[];
      const res = await fetch(apiUrl("/v1/public/score/rows"), {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ rows }),
      });
      const data = await res.json();
      if (!res.ok) {
        if (res.status === 503 && data.error_code === "no_runtime") {
          const demoResults: RowResult[] = rows.map((row, idx) => {
            const vals = Object.values(row);
            const missingCount = vals.filter((v) => v === null || v === undefined || Number.isNaN(Number(v))).length;
            const missingFrac = vals.length > 0 ? missingCount / vals.length : 1;
            const numVals = vals.filter((v): v is number => typeof v === "number" && Number.isFinite(v));
            const maxAbs = numVals.length > 0 ? Math.max(...numVals.map((v) => Math.abs(v))) : 0;
            const isOod = maxAbs > 2.5;
            const isMissing = missingFrac > 0.2;
            const status = isOod || isMissing ? "insufficient_evidence" : "low_risk_no_flag";
            const reason = isMissing ? "missing_features" : isOod ? "ood_abstain" : "none";
            return {
              row_index: idx,
              decision_status: status,
              abstention_reason: reason,
              calibrated_risk: isOod ? 0.512 : isMissing ? 0.388 : 0.084,
              ood_distance: Number((maxAbs * 1.4).toFixed(3)),
              missing_fraction: Number(missingFrac.toFixed(3)),
              model_id: "synthetic_demo_xgb_platt",
              version: "demo-fixture",
              banner: "Synthetic demo preview — backend model artifact not loaded (no_runtime).",
            };
          });
          setDemoNotice("Backend tabular artifact is not loaded on this host (no_runtime). Showing synthetic demo preview.");
          setResults(demoResults);
        } else {
          setError(data.message ?? data.error_code ?? "Row scoring failed");
          setResults(null);
        }
      } else {
        setResults(data.results as RowResult[]);
      }
    } catch (err) {
      setError(`API request failed: ${String(err)}`);
    } finally {
      setLoading(false);
    }
  }

  function exportCsv() {
    if (!results) return;
    const header = ["row_index", "decision_status", "abstention_reason", "calibrated_risk", "ood_distance", "missing_fraction", "banner"];
    const lines = [
      header.join(","),
      ...results.map((r) =>
        [r.row_index, r.decision_status, r.abstention_reason, r.calibrated_risk, r.ood_distance, r.missing_fraction, r.banner]
          .map(csvSafeCell)
          .join(",")
      ),
    ];
    const blob = new Blob([lines.join("\n")], { type: "text/csv;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "chainguard_row_scores.csv";
    a.click();
    URL.revokeObjectURL(url);
  }

  return (
    <div style={{ display: "grid", gap: 16 }}>
      <div className="banner banner-info">
        <strong>Scored in the benchmark feature space; not a statement about any real-world entity.</strong>{" "}
        Max 50 rows per request. Rows far from the training distribution receive <span className="mono">insufficient_evidence (ood_abstain)</span>. Uploaded rows are processed ephemerally and never stored or used for training.
      </div>

      <div className="card" style={{ display: "grid", gap: 12 }}>
        <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
          <button type="button" className="btn btn-sm" onClick={downloadTemplate}>
            Download CSV Template (165 cols)
          </button>
          <button type="button" className="btn btn-sm" onClick={loadSyntheticExample}>
            Load Synthetic Example Row
          </button>
          <button type="button" className="btn btn-sm" onClick={() => loadPreset("ood")}>
            Preset: High-Variance OOD Row
          </button>
          <button type="button" className="btn btn-sm" onClick={() => loadPreset("missing")}>
            Preset: 50% Missing Features
          </button>
        </div>

        <label htmlFor="row-json-input" style={{ fontSize: "0.85rem", fontWeight: 600 }}>
          Paste JSON Array of Feature Rows
        </label>
        <textarea
          id="row-json-input"
          rows={8}
          value={jsonText}
          onChange={(e) => setJsonText(e.target.value)}
          placeholder='[{"Local_feature_1": 0.0, ...}]'
          className="mono"
          style={{ width: "100%", padding: 10, borderRadius: 8, border: "1px solid var(--border)", background: "var(--surface-alt)", color: "var(--fg)" }}
        />

        <div style={{ display: "flex", gap: 8 }}>
          <button type="button" className="btn btn-primary" disabled={loading || !jsonText.trim()} onClick={submitRows}>
            {loading ? "Scoring..." : "Score Rows"}
          </button>
          {results && (
            <button type="button" className="btn" onClick={exportCsv}>
              Export CSV (Injection-Safe)
            </button>
          )}
        </div>
      </div>

      {demoNotice && <div className="banner banner-info" role="status">{demoNotice}</div>}
      {error && <div className="banner banner-warn" role="alert">{error}</div>}

      {results && (
        <div className="card" style={{ overflowX: "auto" }}>
          <table>
            <thead>
              <tr>
                <th>Row</th>
                <th>Decision Status</th>
                <th>Reason</th>
                <th>Calibrated Risk</th>
                <th>OOD Distance</th>
                <th>Missing</th>
              </tr>
            </thead>
            <tbody>
              {results.map((r) => (
                <tr key={r.row_index}>
                  <td className="mono">{r.row_index}</td>
                  <td className="mono">{r.decision_status}</td>
                  <td className="mono">{r.abstention_reason}</td>
                  <td className="mono">{r.calibrated_risk.toFixed(4)}</td>
                  <td className="mono">{r.ood_distance ?? "inf"}</td>
                  <td className="mono">{r.missing_fraction}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
