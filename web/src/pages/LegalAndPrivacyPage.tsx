import { useEffect, useState } from "react";
import { SITE_COPY } from "../content/copy";

export type LegalSection = "privacy" | "dpdp" | "terms" | "takedown";

export function LegalAndPrivacyPage({
  initialSection = "privacy",
  onOpenAccount,
}: {
  initialSection?: LegalSection;
  onOpenAccount: () => void;
}) {
  const [sec, setSec] = useState<LegalSection>(initialSection);

  useEffect(() => {
    setSec(initialSection);
  }, [initialSection]);
  const [takedownId, setTakedownId] = useState("");
  const [takedownReason, setTakedownReason] = useState("");
  const [submittedNotice, setSubmittedNotice] = useState<string | null>(null);

  function handleTakedownPreview() {
    if (!takedownId.trim() || !takedownReason.trim()) return;
    setSubmittedNotice(
      `Draft takedown request prepared locally for identifier "${takedownId.trim()}". Submit this request via https://mrradix.in/#signal.`
    );
  }

  return (
    <div className="tab-panel-enter" style={{ maxWidth: 920, margin: "0 auto" }}>
      <section className="section">
        <div className="hero-glass">
          <div className="muted mono" style={{ fontSize: "0.78rem", letterSpacing: "0.05em" }}>
            GOVERNANCE · PRIVACY BY DESIGN · DRAFT LEGAL DOCUMENTS
          </div>
          <h1 style={{ margin: "10px 0 10px", fontSize: "clamp(1.55rem, 3.5vw, 2.15rem)" }}>
            Privacy Policy, DPDP Compliance &amp; Terms (DRAFT)
          </h1>
          <p className="muted" style={{ margin: "0 0 14px", maxWidth: 740 }}>
            All legal notices below are marked <strong>DRAFT</strong> and require formal legal review before public launch (tracked in the Release Checklist). Built to full DPDP Act 2023 / Rules 2025 standards now (core obligations apply from 13 May 2027, subject to Gazette verification).
          </p>
          <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
            <button type="button" className={`btn btn-sm ${sec === "privacy" ? "btn-primary" : ""}`} onClick={() => setSec("privacy")}>
              Privacy Notice (DRAFT)
            </button>
            <button type="button" className={`btn btn-sm ${sec === "dpdp" ? "btn-primary" : ""}`} onClick={() => setSec("dpdp")}>
              DPDP Compliance Map
            </button>
            <button type="button" className={`btn btn-sm ${sec === "terms" ? "btn-primary" : ""}`} onClick={() => setSec("terms")}>
              Terms &amp; Acceptable Use (DRAFT)
            </button>
            <button type="button" className={`btn btn-sm ${sec === "takedown" ? "btn-primary" : ""}`} onClick={() => setSec("takedown")}>
              Takedown &amp; Misuse
            </button>
          </div>
        </div>
      </section>

      {sec === "privacy" && (
        <section className="section tab-panel-enter" style={{ borderBottom: 0 }}>
          <div className="card" style={{ display: "grid", gap: 14 }}>
            <h2 className="section-title">Privacy Notice (DRAFT: Requires Legal Review)</h2>
            <div className="banner banner-info">
              <strong>Ephemeral by Default:</strong> Anonymous queries, uploaded CSV/JSON rows, and graph inputs are processed in memory and are <strong>never stored, never logged, and never used to train, tune, or calibrate any model</strong>.
            </div>
            <div>
              <h3 style={{ margin: "0 0 6px", fontSize: "1rem" }}>1. Age Restriction (18+ Only)</h3>
              <p className="muted" style={{ margin: 0 }}>
                This research demo is restricted to users aged 18 years or older. Optional account registration requires explicit 18+ confirmation.
              </p>
            </div>
            <div>
              <h3 style={{ margin: "0 0 6px", fontSize: "1rem" }}>2. Live On-Chain Provider Disclosure</h3>
              <p className="muted" style={{ margin: 0 }}>
                When using Live On-Chain Check, the queried Bitcoin address or transaction ID is transmitted to the configured Esplora-compatible provider (<span className="mono">CHAINGUARD_ESPLORA_URL</span>). Live results have no public shareable links.
              </p>
            </div>
            <div>
              <h3 style={{ margin: "0 0 6px", fontSize: "1rem" }}>3. Retention Schedule</h3>
              <table>
                <thead>
                  <tr>
                    <th>Data Category</th>
                    <th>Storage</th>
                    <th>Retention</th>
                  </tr>
                </thead>
                <tbody>
                  <tr>
                    <td>Anonymous queries &amp; uploaded rows/graphs</td>
                    <td>In-memory only</td>
                    <td>0 seconds post-response</td>
                  </tr>
                  <tr>
                    <td>Optional account session tokens</td>
                    <td>SQLite / DB (SHA-256 hashed)</td>
                    <td>24 hours TTL</td>
                  </tr>
                  <tr>
                    <td>Opt-in saved sessions &amp; API keys</td>
                    <td>SQLite / DB</td>
                    <td>Until deleted/revoked by user or account deletion</td>
                  </tr>
                  <tr>
                    <td>Security audit logs (no query payloads)</td>
                    <td>SQLite / DB</td>
                    <td>Action metadata only (no addresses or features)</td>
                  </tr>
                </tbody>
              </table>
            </div>
            <div>
              <h3 style={{ margin: "0 0 6px", fontSize: "1rem" }}>4. Essential Storage Only</h3>
              <p className="muted" style={{ margin: 0 }}>
                Uses only local theme preference (<span className="mono">localStorage</span>). Zero third-party analytics, zero ad trackers, and zero runtime CDNs.
              </p>
            </div>
          </div>
        </section>
      )}

      {sec === "dpdp" && (
        <section className="section tab-panel-enter" style={{ borderBottom: 0 }}>
          <div className="card" style={{ display: "grid", gap: 14 }}>
            <h2 className="section-title">DPDP Act 2023 / DPDP Rules 2025 Compliance Map (DRAFT)</h2>
            <p className="muted" style={{ margin: 0 }}>
              Built to full standard now (<code className="mono">Decision D-30</code>); core obligations apply from <strong>13 May 2027</strong> (verify exact commencement dates in the official Gazette before launch).
            </p>
            <table>
              <thead>
                <tr>
                  <th>Requirement</th>
                  <th>Implementation Status</th>
                  <th>Where Enforced</th>
                </tr>
              </thead>
              <tbody>
                <tr>
                  <td>Itemized Consent Notice</td>
                  <td><span className="badge badge-ok">Implemented</span></td>
                  <td>Registration requires explicit 18+ and consent checkboxes</td>
                </tr>
                <tr>
                  <td>Data Minimization &amp; No Query Logging</td>
                  <td><span className="badge badge-ok">Implemented</span></td>
                  <td>Ephemeral processing; <span className="mono">audit_log</span> excludes queries/features</td>
                </tr>
                <tr>
                  <td>Public Source Lists (Address Strings Only)</td>
                  <td><span className="badge badge-ok">Implemented</span></td>
                  <td><span className="mono">PublicSourceRegistry</span> rejects non-address / entity names</td>
                </tr>
                <tr>
                  <td>Data Principal Rights (Export &amp; Erasure)</td>
                  <td><span className="badge badge-ok">Implemented</span></td>
                  <td><span className="mono">/v1/account/export</span>, <span className="mono">/v1/account/sessions/delete</span>, <span className="mono">/v1/account/delete</span></td>
                </tr>
                <tr>
                  <td>Breach Notification Runbook</td>
                  <td><span className="badge badge-ok">Documented</span></td>
                  <td>Security Architecture (Section 2)</td>
                </tr>
                <tr>
                  <td>Grievance / Takedown Officer Contact</td>
                  <td><span className="badge badge-warn">Placeholder</span></td>
                  <td>Tracked in the Release Checklist</td>
                </tr>
              </tbody>
            </table>
            <div>
              <button type="button" className="btn btn-primary btn-sm" onClick={onOpenAccount}>
                Open Account Rights &amp; Deletion Controls →
              </button>
            </div>
          </div>
        </section>
      )}

      {sec === "terms" && (
        <section className="section tab-panel-enter" style={{ borderBottom: 0 }}>
          <div className="card" style={{ display: "grid", gap: 12 }}>
            <h2 className="section-title">Terms of Use &amp; Acceptable Use Policy (DRAFT)</h2>
            <p className="muted" style={{ margin: 0 }}>{SITE_COPY.legal.licenceSummary}</p>
            <h3 style={{ margin: "8px 0 4px", fontSize: "1rem" }}>Prohibited Uses</h3>
            <ul style={{ margin: 0, paddingLeft: 20 }}>
              <li>Commercial products, paid services, or automated legal/enforcement decisions.</li>
              <li>Harassment, doxxing, defamation, discrimination, or extortion.</li>
              <li>Presenting outputs as findings of fact, proof of crime, or identity/ownership attribution.</li>
              <li>Bulk scraping, rate-limit circumvention, or probing non-Bitcoin chains.</li>
            </ul>
          </div>
        </section>
      )}

      {sec === "takedown" && (
        <section className="section tab-panel-enter" style={{ borderBottom: 0 }}>
          <div className="card" style={{ display: "grid", gap: 12 }}>
            <h2 className="section-title">Takedown &amp; Misuse Reporting</h2>
            <p className="muted" style={{ margin: 0 }}>
              Live results are ephemeral and not publicly shareable by link. If you believe a result or imported public-list entry about a Bitcoin identifier you control is inaccurate or harmful, you can prepare a takedown/review request below.
            </p>
            <p className="muted mono" style={{ margin: 0, fontSize: "0.82rem" }}>
              {SITE_COPY.legal.takedownContact} ·{" "}
              <a href="https://mrradix.in/#signal" target="_blank" rel="noreferrer" style={{ color: "var(--accent-strong)" }}>
                Open Contact
              </a>
            </p>
            <input
              type="text"
              placeholder="Bitcoin address or txid"
              value={takedownId}
              onChange={(e) => setTakedownId(e.target.value)}
              style={{ padding: "8px 10px", borderRadius: 6, border: "1px solid var(--glass-border)", background: "var(--glass-alt)", color: "var(--fg)" }}
            />
            <textarea
              rows={4}
              placeholder="Reason for review / takedown or misuse report (do not include sensitive personal data)"
              value={takedownReason}
              onChange={(e) => setTakedownReason(e.target.value)}
              style={{ padding: "8px 10px", borderRadius: 6, border: "1px solid var(--glass-border)", background: "var(--glass-alt)", color: "var(--fg)" }}
            />
            <div>
              <button type="button" className="btn btn-primary btn-sm" onClick={handleTakedownPreview}>
                Prepare Takedown Notice
              </button>
            </div>
            {submittedNotice && <div className="banner banner-info">{submittedNotice}</div>}
          </div>
        </section>
      )}
    </div>
  );
}
