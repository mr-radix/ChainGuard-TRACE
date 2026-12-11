"""Address-only exact-match public source list store with provenance (Decision D-30)."""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from typing import Any

from src.chainguard_trace.schema.address import validate_crypto_address


@dataclass
class PublicSourceList:
    list_id: str
    publisher: str
    url: str
    date_retrieved: str
    licence: str
    file_hash: str
    entry_reference: str
    addresses: set[str] = field(default_factory=set)

    def metadata(self) -> dict[str, Any]:
        return {
            "list_id": self.list_id,
            "publisher": self.publisher,
            "url": self.url,
            "date_retrieved": self.date_retrieved,
            "licence": self.licence,
            "file_hash": self.file_hash,
            "entry_reference": self.entry_reference,
            "address_count": len(self.addresses),
        }


class PublicSourceRegistry:
    """In-memory registry of admin-imported public address lists (ships empty by default)."""

    def __init__(self) -> None:
        self._lists: dict[str, PublicSourceList] = {}

    def list_metadata(self) -> list[dict[str, Any]]:
        return [lst.metadata() for lst in self._lists.values()]

    def import_list(self, payload: dict[str, Any]) -> dict[str, Any]:
        required = ("list_id", "publisher", "url", "date_retrieved", "licence", "entry_reference", "addresses")
        for key in required:
            if not payload.get(key):
                raise ValueError(f"Public list import missing required field '{key}'.")

        raw_addrs = payload["addresses"]
        if not isinstance(raw_addrs, list) or not raw_addrs:
            raise ValueError("'addresses' must be a non-empty list of Bitcoin address strings.")

        valid_addrs: set[str] = set()
        for idx, item in enumerate(raw_addrs):
            if not isinstance(item, str):
                raise TypeError(f"Address entry at index {idx} must be a plain address string (no names/entities).")
            addr = item.strip()
            if not validate_crypto_address(addr, "BTC"):
                raise ValueError(f"Invalid Bitcoin address at index {idx}: '{addr}'.")
            valid_addrs.add(addr)

        canonical = "\n".join(sorted(valid_addrs)).encode("utf-8")
        file_hash = hashlib.sha256(canonical).hexdigest()

        lst = PublicSourceList(
            list_id=str(payload["list_id"]).strip(),
            publisher=str(payload["publisher"]).strip(),
            url=str(payload["url"]).strip(),
            date_retrieved=str(payload["date_retrieved"]).strip(),
            licence=str(payload["licence"]).strip(),
            file_hash=file_hash,
            entry_reference=str(payload["entry_reference"]).strip(),
            addresses=valid_addrs,
        )
        self._lists[lst.list_id] = lst
        return lst.metadata()

    def exact_match(self, identifier: str) -> list[dict[str, Any]]:
        """Exact-match lookup only (no fuzzy matching, no inferred tags, no cluster propagation)."""
        ident = identifier.strip()
        matches: list[dict[str, Any]] = []
        for lst in self._lists.values():
            if ident in lst.addresses:
                matches.append({
                    **lst.metadata(),
                    "matched_identifier": ident,
                    "display_text": (
                        f"This identifier appears in {lst.list_id} (retrieved {lst.date_retrieved}). "
                        "This does not establish who controls it or any wrongdoing by a current holder."
                    ),
                })
        return matches
