"""SQLite storage with migrations for optional accounts, API keys, opt-in saved sessions, and audit logs."""

from __future__ import annotations

import hashlib
import hmac
import json
import os
import secrets
import sqlite3
import time
from pathlib import Path
from typing import Any

MIGRATIONS = [
    """
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        password_hash TEXT NOT NULL,
        role TEXT NOT NULL DEFAULT 'analyst',
        age_18_confirmed INTEGER NOT NULL DEFAULT 1,
        consent_at INTEGER NOT NULL,
        store_history_opt_in INTEGER NOT NULL DEFAULT 0,
        created_at INTEGER NOT NULL
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS sessions (
        token_hash TEXT PRIMARY KEY,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        csrf_token TEXT NOT NULL,
        expires_at INTEGER NOT NULL
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS api_keys (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        key_prefix TEXT NOT NULL,
        key_hash TEXT UNIQUE NOT NULL,
        scope TEXT NOT NULL DEFAULT 'analyst',
        revoked INTEGER NOT NULL DEFAULT 0,
        created_at INTEGER NOT NULL
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS saved_sessions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        title TEXT NOT NULL,
        tool TEXT NOT NULL,
        result_json TEXT NOT NULL,
        created_at INTEGER NOT NULL
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS audit_log (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        actor TEXT NOT NULL,
        action TEXT NOT NULL,
        status TEXT NOT NULL,
        created_at INTEGER NOT NULL
    );
    """,
]


def hash_password(password: str, salt: bytes | None = None) -> str:
    s = salt or os.urandom(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), s, 200_000)
    return f"pbkdf2_sha256$200000${s.hex()}${dk.hex()}"


def verify_password(password: str, stored: str) -> bool:
    try:
        alg, iters_s, salt_hex, dk_hex = stored.split("$", 3)
        if alg != "pbkdf2_sha256":
            return False
        dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), bytes.fromhex(salt_hex), int(iters_s))
        return hmac.compare_digest(dk.hex(), dk_hex)
    except (ValueError, TypeError):
        return False


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


class TraceStore:
    """Thread-safe SQLite store (ephemeral by default; zero query logging)."""

    def __init__(self, db_path: str | Path = "artifacts/chainguard_local.db") -> None:
        self.db_path = str(db_path)
        if self.db_path != ":memory:":
            Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(self.db_path, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._conn.execute("PRAGMA foreign_keys = ON;")
        for sql in MIGRATIONS:
            self._conn.execute(sql)
        self._conn.commit()

    def close(self) -> None:
        self._conn.close()

    def log_audit(self, actor: str, action: str, status: str) -> None:
        """Record non-PII action metadata (never addresses, uploads, or features)."""
        self._conn.execute(
            "INSERT INTO audit_log (actor, action, status, created_at) VALUES (?, ?, ?, ?)",
            (actor, action, status, int(time.time())),
        )
        self._conn.commit()

    def create_user(
        self,
        username: str,
        password: str,
        role: str = "analyst",
        age_18_confirmed: bool = True,
        consent_accepted: bool = True,
    ) -> dict[str, Any]:
        uname = username.strip().lower()
        if len(uname) < 3 or len(uname) > 48:
            raise ValueError("Username must be 3-48 characters.")
        if len(password) < 10:
            raise ValueError("Password must be at least 10 characters.")
        if not age_18_confirmed or not consent_accepted:
            raise ValueError("18+ confirmation and privacy consent are required.")
        if role not in ("viewer", "analyst", "admin"):
            raise ValueError("Invalid role.")
        now = int(time.time())
        pw_hash = hash_password(password)
        try:
            cur = self._conn.execute(
                "INSERT INTO users (username, password_hash, role, age_18_confirmed, consent_at, store_history_opt_in, created_at) VALUES (?, ?, ?, ?, ?, 0, ?)",
                (uname, pw_hash, role, 1, now, now),
            )
            self._conn.commit()
        except sqlite3.IntegrityError as exc:
            raise ValueError("Username already exists.") from exc
        self.log_audit(uname, "account_create", "ok")
        return {"id": cur.lastrowid, "username": uname, "role": role, "store_history_opt_in": False}

    def authenticate_user(self, username: str, password: str) -> dict[str, Any] | None:
        row = self._conn.execute(
            "SELECT id, username, password_hash, role, store_history_opt_in FROM users WHERE username = ?",
            (username.strip().lower(),),
        ).fetchone()
        if not row or not verify_password(password, row["password_hash"]):
            return None
        token = secrets.token_urlsafe(32)
        csrf = secrets.token_urlsafe(16)
        exp = int(time.time()) + 86400
        self._conn.execute(
            "INSERT INTO sessions (token_hash, user_id, csrf_token, expires_at) VALUES (?, ?, ?, ?)",
            (hash_token(token), row["id"], csrf, exp),
        )
        self._conn.commit()
        return {
            "token": token,
            "csrf_token": csrf,
            "user": {
                "id": row["id"],
                "username": row["username"],
                "role": row["role"],
                "store_history_opt_in": bool(row["store_history_opt_in"]),
            },
        }

    def get_session_user(self, token: str) -> dict[str, Any] | None:
        now = int(time.time())
        row = self._conn.execute(
            """
            SELECT u.id, u.username, u.role, u.store_history_opt_in, s.csrf_token
            FROM sessions s JOIN users u ON s.user_id = u.id
            WHERE s.token_hash = ? AND s.expires_at > ?
            """,
            (hash_token(token), now),
        ).fetchone()
        if not row:
            return None
        return {
            "id": row["id"],
            "username": row["username"],
            "role": row["role"],
            "store_history_opt_in": bool(row["store_history_opt_in"]),
            "csrf_token": row["csrf_token"],
        }

    def create_api_key(self, user_id: int, scope: str = "analyst") -> dict[str, Any]:
        raw_key = f"cg_{secrets.token_urlsafe(24)}"
        prefix = raw_key[:10]
        now = int(time.time())
        cur = self._conn.execute(
            "INSERT INTO api_keys (user_id, key_prefix, key_hash, scope, revoked, created_at) VALUES (?, ?, ?, ?, 0, ?)",
            (user_id, prefix, hash_token(raw_key), scope, now),
        )
        self._conn.commit()
        return {"id": cur.lastrowid, "key_prefix": prefix, "api_key": raw_key, "scope": scope}

    def list_api_keys(self, user_id: int) -> list[dict[str, Any]]:
        rows = self._conn.execute(
            "SELECT id, key_prefix, scope, revoked, created_at FROM api_keys WHERE user_id = ? ORDER BY id DESC",
            (user_id,),
        ).fetchall()
        return [dict(r) for r in rows]

    def revoke_api_key(self, user_id: int, key_id: int) -> bool:
        cur = self._conn.execute(
            "UPDATE api_keys SET revoked = 1 WHERE id = ? AND user_id = ?",
            (key_id, user_id),
        )
        self._conn.commit()
        return cur.rowcount > 0

    def authenticate_api_key(self, raw_key: str) -> str | None:
        row = self._conn.execute(
            "SELECT scope FROM api_keys WHERE key_hash = ? AND revoked = 0",
            (hash_token(raw_key),),
        ).fetchone()
        return str(row["scope"]) if row else None

    def save_session_item(self, user_id: int, title: str, tool: str, result: dict[str, Any]) -> dict[str, Any]:
        now = int(time.time())
        cur = self._conn.execute(
            "INSERT INTO saved_sessions (user_id, title, tool, result_json, created_at) VALUES (?, ?, ?, ?, ?)",
            (user_id, title[:120], tool[:40], json.dumps(result), now),
        )
        self._conn.commit()
        return {"id": cur.lastrowid, "title": title[:120], "tool": tool[:40], "created_at": now}

    def list_saved_sessions(self, user_id: int) -> list[dict[str, Any]]:
        rows = self._conn.execute(
            "SELECT id, title, tool, result_json, created_at FROM saved_sessions WHERE user_id = ? ORDER BY id DESC LIMIT 100",
            (user_id,),
        ).fetchall()
        out = []
        for r in rows:
            out.append({
                "id": r["id"],
                "title": r["title"],
                "tool": r["tool"],
                "result": json.loads(r["result_json"]),
                "created_at": r["created_at"],
            })
        return out

    def delete_saved_session(self, user_id: int, item_id: int | None = None) -> int:
        if item_id is None:
            cur = self._conn.execute("DELETE FROM saved_sessions WHERE user_id = ?", (user_id,))
        else:
            cur = self._conn.execute("DELETE FROM saved_sessions WHERE id = ? AND user_id = ?", (item_id, user_id))
        self._conn.commit()
        return cur.rowcount

    def export_user_data(self, user_id: int) -> dict[str, Any]:
        u = self._conn.execute(
            "SELECT id, username, role, age_18_confirmed, consent_at, store_history_opt_in, created_at FROM users WHERE id = ?",
            (user_id,),
        ).fetchone()
        return {
            "user": dict(u) if u else None,
            "api_keys": self.list_api_keys(user_id),
            "saved_sessions": self.list_saved_sessions(user_id),
        }

    def delete_user(self, user_id: int) -> bool:
        cur = self._conn.execute("DELETE FROM users WHERE id = ?", (user_id,))
        self._conn.commit()
        return cur.rowcount > 0
