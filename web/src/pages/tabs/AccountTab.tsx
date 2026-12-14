import { useEffect, useState } from "react";
import { apiUrl } from "../../lib/api";

interface Props {
  authToken: string | null;
  onAuthChange: (token: string | null, username: string | null) => void;
}

export function AccountTab({ authToken, onAuthChange }: Props) {
  const [mode, setMode] = useState<"login" | "register">("login");
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [age18, setAge18] = useState(false);
  const [consent, setConsent] = useState(false);
  const [message, setMessage] = useState<string | null>(null);
  const [sessions, setSessions] = useState<{ id: number; title: string; tool: string; created_at: number }[]>([]);
  const [apiKeys, setApiKeys] = useState<{ id: number; key_prefix: string; scope: string; revoked: number }[]>([]);
  const [newKey, setNewKey] = useState<string | null>(null);

  async function refreshAccount(tok: string) {
    const [sRes, kRes] = await Promise.all([
      fetch(apiUrl("/v1/account/sessions"), { headers: { Authorization: `Bearer ${tok}` } }),
      fetch(apiUrl("/v1/account/api-keys"), { headers: { Authorization: `Bearer ${tok}` } }),
    ]);
    if (sRes.ok) setSessions((await sRes.json()).sessions ?? []);
    if (kRes.ok) setApiKeys((await kRes.json()).api_keys ?? []);
  }

  useEffect(() => {
    if (authToken) void refreshAccount(authToken);
  }, [authToken]);

  async function handleAuth() {
    setMessage(null);
    const endpoint = mode === "login" ? "/v1/auth/login" : "/v1/auth/register";
    const payload =
      mode === "login"
        ? { username, password }
        : { username, password, age_18_confirmed: age18, consent_accepted: consent };
    const res = await fetch(apiUrl(endpoint), {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    const data = await res.json();
    if (!res.ok) {
      setMessage(data.message ?? data.error_code ?? "Authentication failed");
      return;
    }
    if (mode === "register") {
      setMessage("Account created. Please sign in.");
      setMode("login");
      return;
    }
    onAuthChange(data.token, data.user.username);
  }

  async function createKey() {
    if (!authToken) return;
    const res = await fetch(apiUrl("/v1/account/api-keys"), {
      method: "POST",
      headers: { "Content-Type": "application/json", Authorization: `Bearer ${authToken}` },
      body: "{}",
    });
    const data = await res.json();
    if (res.ok) {
      setNewKey(data.api_key.api_key);
      void refreshAccount(authToken);
    }
  }

  async function revokeKey(id: number) {
    if (!authToken) return;
    await fetch(apiUrl("/v1/account/api-keys/revoke"), {
      method: "POST",
      headers: { "Content-Type": "application/json", Authorization: `Bearer ${authToken}` },
      body: JSON.stringify({ id }),
    });
    void refreshAccount(authToken);
  }

  async function deleteSession(id?: number) {
    if (!authToken) return;
    await fetch(apiUrl("/v1/account/sessions/delete"), {
      method: "POST",
      headers: { "Content-Type": "application/json", Authorization: `Bearer ${authToken}` },
      body: JSON.stringify(id !== undefined ? { id } : {}),
    });
    void refreshAccount(authToken);
  }

  async function deleteAccount() {
    if (!authToken) return;
    const res = await fetch(apiUrl("/v1/account/delete"), {
      method: "POST",
      headers: { "Content-Type": "application/json", Authorization: `Bearer ${authToken}` },
      body: "{}",
    });
    if (res.ok) {
      onAuthChange(null, null);
      setSessions([]);
      setApiKeys([]);
      setMessage("Account deleted.");
    }
  }

  if (!authToken) {
    return (
      <div className="card" style={{ maxWidth: 460 }}>
        <div style={{ display: "flex", gap: 8, marginBottom: 12 }}>
          <button type="button" className={`btn btn-sm ${mode === "login" ? "btn-primary" : ""}`} onClick={() => setMode("login")}>
            Sign In
          </button>
          <button type="button" className={`btn btn-sm ${mode === "register" ? "btn-primary" : ""}`} onClick={() => setMode("register")}>
            Create Optional Account
          </button>
        </div>

        <div style={{ display: "grid", gap: 10 }}>
          <input
            type="text"
            placeholder="Username (3-48 chars)"
            value={username}
            onChange={(e) => setUsername(e.target.value)}
            style={{ padding: "8px 10px", borderRadius: 6, border: "1px solid var(--border)", background: "var(--surface-alt)", color: "var(--fg)" }}
          />
          <input
            type="password"
            placeholder="Password (min 10 chars)"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            style={{ padding: "8px 10px", borderRadius: 6, border: "1px solid var(--border)", background: "var(--surface-alt)", color: "var(--fg)" }}
          />
          {mode === "register" && (
            <>
              <label style={{ fontSize: "0.82rem", display: "flex", gap: 8, alignItems: "center" }}>
                <input type="checkbox" checked={age18} onChange={(e) => setAge18(e.target.checked)} />
                I confirm I am 18 years or older (Decision D-30).
              </label>
              <label style={{ fontSize: "0.82rem", display: "flex", gap: 8, alignItems: "center" }}>
                <input type="checkbox" checked={consent} onChange={(e) => setConsent(e.target.checked)} />
                I consent to storing my account credentials and opt-in saved sessions (queries are not stored by default).
              </label>
            </>
          )}
          <button type="button" className="btn btn-primary" onClick={handleAuth}>
            {mode === "login" ? "Sign In" : "Register"}
          </button>
          {message && <div className="banner banner-warn">{message}</div>}
        </div>
      </div>
    );
  }

  return (
    <div style={{ display: "grid", gap: 16 }}>
      <div className="card" style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 8 }}>
        <div>
          <strong>Signed In</strong> · Default retention: <span className="mono">do not store my queries</span>
        </div>
        <div style={{ display: "flex", gap: 8 }}>
          <button type="button" className="btn btn-sm" onClick={() => onAuthChange(null, null)}>
            Sign Out
          </button>
          <button type="button" className="btn btn-sm" onClick={deleteAccount}>
            Delete Account
          </button>
        </div>
      </div>

      <div className="card">
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 8 }}>
          <h3 style={{ margin: 0, fontSize: "1rem" }}>Saved Sessions (Opt-In)</h3>
          {sessions.length > 0 && (
            <button type="button" className="btn btn-sm" onClick={() => deleteSession(undefined)}>
              Delete All
            </button>
          )}
        </div>
        {sessions.length === 0 ? (
          <p className="muted" style={{ margin: 0 }}>No saved sessions.</p>
        ) : (
          <ul style={{ margin: 0, paddingLeft: 18 }}>
            {sessions.map((s) => (
              <li key={s.id} style={{ marginBottom: 6 }}>
                <strong>{s.title}</strong> ({s.tool}){" "}
                <button type="button" className="btn btn-sm" onClick={() => deleteSession(s.id)}>
                  Delete
                </button>
              </li>
            ))}
          </ul>
        )}
      </div>

      <div className="card">
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 8 }}>
          <h3 style={{ margin: 0, fontSize: "1rem" }}>Free API Keys (Hashed &amp; Revocable)</h3>
          <button type="button" className="btn btn-sm btn-primary" onClick={createKey}>
            Create API Key
          </button>
        </div>
        {newKey && (
          <div className="banner banner-info" style={{ marginBottom: 10 }}>
            Copy your new API key now (shown once): <span className="mono">{newKey}</span>
          </div>
        )}
        {apiKeys.length === 0 ? (
          <p className="muted" style={{ margin: 0 }}>No API keys created.</p>
        ) : (
          <ul style={{ margin: 0, paddingLeft: 18 }}>
            {apiKeys.map((k) => (
              <li key={k.id} style={{ marginBottom: 6 }}>
                <span className="mono">{k.key_prefix}…</span> ({k.scope}):{" "}
                {k.revoked ? (
                  <span className="muted">Revoked</span>
                ) : (
                  <button type="button" className="btn btn-sm" onClick={() => revokeKey(k.id)}>
                    Revoke
                  </button>
                )}
              </li>
            ))}
          </ul>
        )}
      </div>
    </div>
  );
}
