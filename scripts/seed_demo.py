"""Seed script for local demo testing (creates a local test user and prints synthetic fixture IDs; no real credentials)."""

from __future__ import annotations

import os
import secrets
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.chainguard_trace.storage.db import TraceStore


def main() -> None:
    db_path = os.environ.get("CHAINGUARD_DB_PATH", "artifacts/chainguard_local.db")
    store = TraceStore(db_path)
    demo_pw = os.environ.get("CHAINGUARD_DEMO_PASSWORD") or secrets.token_urlsafe(14)
    uname = os.environ.get("CHAINGUARD_DEMO_USER", "demo_researcher")
    try:
        user = store.create_user(
            username=uname,
            password=demo_pw,
            role="analyst",
            age_18_confirmed=True,
            consent_accepted=True,
        )
        print(f"[seed_demo] Created local demo user: {user['username']} (role={user['role']})")
        if not os.environ.get("CHAINGUARD_DEMO_PASSWORD"):
            print(f"[seed_demo] Generated one-time password: {demo_pw}")
    except ValueError as exc:
        print(f"[seed_demo] Skipped user creation: {exc}")
    finally:
        store.close()


if __name__ == "__main__":
    main()
