import { useState } from "react";
import { fetchWithRetry, formatApiError } from "../../lib/api";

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

type RowPresetId = "nominal" | "ood" | "sparse" | "batch";

const ROW_PRESETS: { id: RowPresetId; label: string }[] = [
  { id: "nominal", label: "Sample 1: Nominal Row" },
  { id: "ood", label: "Sample 2: High-Magnitude OOD" },
  { id: "sparse", label: "Sample 3: Sparse (~40% Missing)" },
  { id: "batch", label: "Sample 4: 3-Row Mixed Batch" },
];

function buildPresetRows(cols: string[], preset: RowPresetId): Record<string, number>[] {
  const makeRow = (fn: (idx: number) => number | null): Record<string, number> => {
    const row: Record<string, number> = {};
    cols.forEach((c, idx) => {
      const val = fn(idx);
      if (val !== null) row[c] = Number(val.toFixed(4));
    });
    return row;
  };
  if (preset === "ood") {
    return [makeRow((idx) => Math.cos(idx + 1) * 6.5)];
  }
  if (preset === "sparse") {
    return [makeRow((idx) => (idx % 5 === 0 || idx % 5 === 2 ? null : Math.sin(idx + 1) * 0.3))];
  }
  if (preset === "batch") {
    return [
      makeRow((idx) => Math.sin(idx + 1) * 0.25),
      makeRow((idx) => Math.sin(idx + 2) * 1.15),
      makeRow((idx) => Math.cos(idx + 1) * 6.5),
    ];
  }
  return [makeRow((idx) => Math.sin(idx + 1) * 0.25)];
}

export function RowUploadTab() {
  const [jsonText, setJsonText] = useState<string>("");
  const [results, setResults] = useState<RowResult[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  async function downloadTemplate() {
    setError(null);
    try {
      const res = await fetchWithRetry("/v1/public/score/rows/template");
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
      setError(formatApiError(err, "Row template fetch"));
    }
  }

  async function loadSyntheticExample(preset: RowPresetId = "nominal") {
    setError(null);
    try {
      const res = await fetchWithRetry("/v1/public/score/rows/template");
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const data = await res.json();
      const cols = data.feature_cols as string[];
      setJsonText(JSON.stringify(buildPresetRows(cols, preset), null, 2));
    } catch (err) {
      setError(formatApiError(err, "Synthetic example load"));
    }
  }

  async function submitRows() {
    setLoading(true);
    setError(null);
    let parsed: unknown;
    try {
      parsed = JSON.parse(jsonText);
    } catch (err) {
      setError(`Invalid JSON rows: ${String(err)}`);
      setLoading(false);
      return;
    }

    try {
      const rows = Array.isArray(parsed) ? parsed : [parsed];
      const res = await fetchWithRetry("/v1/public/score/rows", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ rows }),
      });
      const data = await res.json();
      if (!res.ok) {
        setError(data.message ?? data.error_code ?? "Row scoring failed");
        setResults(null);
      } else {
        setResults(data.results as RowResult[]);
      }
    } catch (err) {
      setError(formatApiError(err, "Row scoring"));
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
        <div style={{ display: "flex", gap: 8, flexWrap: "wrap", alignItems: "center" }}>
          <button type="button" className="btn btn-sm" onClick={downloadTemplate}>
            Download CSV Template (165 cols)
          </button>
          {ROW_PRESETS.map((p) => (
            <button key={p.id} type="button" className="btn btn-sm" onClick={() => void loadSyntheticExample(p.id)}>
              {p.label}
            </button>
          ))}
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
