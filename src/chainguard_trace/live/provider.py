"""SSRF-safe Esplora-compatible Bitcoin provider client with TTL cache and circuit breaker."""

from __future__ import annotations

import ipaddress
import json
import os
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import OrderedDict
from dataclasses import dataclass
from typing import Any

_TXID_RE = re.compile(r"^[0-9a-fA-F]{64}$")


def is_valid_btc_txid(txid: str) -> bool:
    return bool(_TXID_RE.match(txid.strip()))


def _is_private_or_loopback_host(hostname: str) -> bool:
    try:
        ip = ipaddress.ip_address(hostname)
        return ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_multicast or ip.is_reserved
    except ValueError:
        return hostname.lower() in {"localhost", "127.0.0.1", "::1"}


@dataclass
class ProviderConfig:
    base_url: str
    timeout_seconds: float = 5.0
    max_response_bytes: int = 512_000
    cache_ttl_seconds: float = 60.0
    max_cache_entries: int = 256
    circuit_failure_threshold: int = 3
    circuit_reset_seconds: float = 30.0
    allow_private_hosts: bool = False  # Only True in local unit/mock tests


class _NoRedirectHandler(urllib.request.HTTPRedirectHandler):
    """Reject HTTP redirects so upstream 3xx responses cannot bypass the SSRF guard."""

    def redirect_request(self, req: urllib.request.Request, fp: Any, code: int, msg: str, headers: Any, newurl: str) -> None:
        raise PermissionError("SSRF guard: HTTP redirects are disallowed for provider requests.")


class EsploraProvider:
    """Bounded, SSRF-safe Esplora REST client."""

    def __init__(self, config: ProviderConfig) -> None:
        parsed = urllib.parse.urlparse(config.base_url.rstrip("/"))
        if parsed.scheme not in ("https", "http") or not parsed.hostname:
            raise ValueError("Provider base_url must be a valid http(s) URL.")
        if not config.allow_private_hosts and _is_private_or_loopback_host(parsed.hostname):
            raise ValueError("Refusing private/loopback provider host without allow_private_hosts=True.")
        self.config = config
        self.base_url = f"{parsed.scheme}://{parsed.netloc}{parsed.path}".rstrip("/")
        self._allowed_netloc = parsed.netloc
        self._cache: OrderedDict[str, tuple[float, Any]] = OrderedDict()
        self._opener = urllib.request.build_opener(_NoRedirectHandler)
        self._failures = 0
        self._circuit_open_until = 0.0

    @classmethod
    def from_env(cls) -> EsploraProvider | None:
        url = os.environ.get("CHAINGUARD_ESPLORA_URL", "").strip()
        if not url:
            return None
        return cls(ProviderConfig(base_url=url))

    def health_summary(self) -> dict[str, Any]:
        now = time.time()
        return {
            "configured": True,
            "provider_host": self._allowed_netloc,
            "circuit_open": now < self._circuit_open_until,
            "consecutive_failures": self._failures,
            "cache_entries": len(self._cache),
        }

    def _get_json(self, path: str) -> Any:
        if not path.startswith("/"):
            raise ValueError("Provider path must start with '/'.")
        now = time.time()
        if now < self._circuit_open_until:
            raise RuntimeError("Provider circuit breaker is open; try again later.")

        cached = self._cache.get(path)
        if cached is not None:
            if (now - cached[0]) < self.config.cache_ttl_seconds:
                self._cache.move_to_end(path)
                return cached[1]
            self._cache.pop(path, None)

        full_url = f"{self.base_url}{path}"
        parsed = urllib.parse.urlparse(full_url)
        if parsed.netloc != self._allowed_netloc:
            raise PermissionError("SSRF guard: target netloc does not match configured provider.")

        req = urllib.request.Request(full_url, headers={"Accept": "application/json"}, method="GET")
        try:
            with self._opener.open(req, timeout=self.config.timeout_seconds) as resp:
                raw = resp.read(self.config.max_response_bytes + 1)
                if len(raw) > self.config.max_response_bytes:
                    raise ValueError("Provider response exceeded max_response_bytes cap.")
                data = json.loads(raw.decode("utf-8"))
        except urllib.error.HTTPError as exc:
            if exc.code == 404:
                self._failures = 0
                raise LookupError("Identifier not found on Bitcoin mainnet (404).") from exc
            self._failures += 1
            if self._failures >= self.config.circuit_failure_threshold:
                self._circuit_open_until = time.time() + self.config.circuit_reset_seconds
            raise RuntimeError(f"Provider HTTP error {exc.code}: {exc.reason}") from exc
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, ValueError) as exc:
            self._failures += 1
            if self._failures >= self.config.circuit_failure_threshold:
                self._circuit_open_until = time.time() + self.config.circuit_reset_seconds
            raise RuntimeError(f"Provider fetch failed: {exc}") from exc

        self._failures = 0
        self._evict_expired_cache(now)
        self._cache[path] = (now, data)
        self._cache.move_to_end(path)
        while len(self._cache) > max(1, self.config.max_cache_entries):
            self._cache.popitem(last=False)
        return data

    def _evict_expired_cache(self, now: float) -> None:
        expired = [k for k, (ts, _) in self._cache.items() if (now - ts) >= self.config.cache_ttl_seconds]
        for k in expired:
            self._cache.pop(k, None)

    def fetch_transaction(self, txid: str, max_neighbor_txs: int = 10) -> dict[str, Any]:
        if not is_valid_btc_txid(txid):
            raise ValueError("Invalid Bitcoin txid format (expected 64 hex chars).")
        tx = self._get_json(f"/tx/{txid}")
        if not isinstance(tx, dict):
            raise TypeError("Malformed provider transaction payload.")
        vin = list(tx.get("vin", []))[:max_neighbor_txs]
        vout = list(tx.get("vout", []))[:max_neighbor_txs]
        truncated = len(tx.get("vin", [])) > max_neighbor_txs or len(tx.get("vout", [])) > max_neighbor_txs
        edges: list[dict[str, Any]] = []
        for idx, inp in enumerate(vin):
            prev = inp.get("prevout") or {}
            src = str(prev.get("scriptpubkey_address") or f"in:{idx}")
            amt = float(prev.get("value", 0)) / 1e8
            edges.append({"source": src, "target": txid[:12], "amount": round(amt, 8), "tx_id": txid})
        for idx, out in enumerate(vout):
            dst = str(out.get("scriptpubkey_address") or f"out:{idx}")
            amt = float(out.get("value", 0)) / 1e8
            edges.append({"source": txid[:12], "target": dst, "amount": round(amt, 8), "tx_id": txid})
        return {
            "subject_type": "transaction",
            "subject_id": txid,
            "provider_host": self._allowed_netloc,
            "fetched_at": int(time.time()),
            "confirmed": bool((tx.get("status") or {}).get("confirmed", False)),
            "block_height": (tx.get("status") or {}).get("block_height"),
            "fee_sats": tx.get("fee"),
            "size_bytes": tx.get("size"),
            "in_count": len(tx.get("vin", [])),
            "out_count": len(tx.get("vout", [])),
            "truncated": truncated,
            "edges": edges,
        }

    def fetch_address(self, address: str, max_txs: int = 15) -> dict[str, Any]:
        info = self._get_json(f"/address/{urllib.parse.quote(address, safe='')}")
        txs = self._get_json(f"/address/{urllib.parse.quote(address, safe='')}/txs")
        if not isinstance(info, dict) or not isinstance(txs, list):
            raise TypeError("Malformed provider address payload.")
        capped_txs = txs[:max_txs]
        truncated = len(txs) > max_txs
        edges: list[dict[str, Any]] = []
        for tx in capped_txs:
            txid = str(tx.get("txid", "unknown"))
            for inp in list(tx.get("vin", []))[:5]:
                prev = inp.get("prevout") or {}
                src = str(prev.get("scriptpubkey_address") or "unknown_in")
                amt = float(prev.get("value", 0)) / 1e8
                edges.append({"source": src, "target": txid[:12], "amount": round(amt, 8), "tx_id": txid})
            for out in list(tx.get("vout", []))[:5]:
                dst = str(out.get("scriptpubkey_address") or "unknown_out")
                amt = float(out.get("value", 0)) / 1e8
                edges.append({"source": txid[:12], "target": dst, "amount": round(amt, 8), "tx_id": txid})
        chain_stats = info.get("chain_stats") or {}
        return {
            "subject_type": "address",
            "subject_id": address,
            "provider_host": self._allowed_netloc,
            "fetched_at": int(time.time()),
            "tx_count": int(chain_stats.get("tx_count", len(txs))),
            "funded_txo_sum_sats": int(chain_stats.get("funded_txo_sum", 0)),
            "spent_txo_sum_sats": int(chain_stats.get("spent_txo_sum", 0)),
            "truncated": truncated,
            "edges": edges,
        }
