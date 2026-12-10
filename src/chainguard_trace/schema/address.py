"""Cryptocurrency address format validation (BTC primary)."""

import hashlib
import re

_BASE58_ALPHABET = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"
_BASE58_MAP = {c: i for i, c in enumerate(_BASE58_ALPHABET)}


def _valid_base58check(addr: str) -> bool:
    """Verify Base58Check 4-byte double-SHA256 checksum for legacy/P2SH BTC addresses."""
    num = 0
    for ch in addr:
        if ch not in _BASE58_MAP:
            return False
        num = num * 58 + _BASE58_MAP[ch]
    raw = num.to_bytes((num.bit_length() + 7) // 8, "big") if num > 0 else b""
    leading_zeros = len(addr) - len(addr.lstrip("1"))
    full = b"\x00" * leading_zeros + raw
    if len(full) != 25:
        return False
    payload, checksum = full[:-4], full[-4:]
    digest = hashlib.sha256(hashlib.sha256(payload).digest()).digest()[:4]
    return digest == checksum


def validate_crypto_address(address: str, blockchain: str = "BTC") -> bool:
    """
    Validate whether the input string conforms to supported cryptocurrency address formats.
    Returns False for non-wallet strings, malformed hashes, or invalid Base58Check checksums.
    """
    if not address or not isinstance(address, str):
        return False

    addr = address.strip()
    if len(addr) < 24 or len(addr) > 105 or " " in addr:
        return False

    chain = (blockchain or "BTC").upper()

    if chain == "BTC":
        if re.match(r"^(1|3)[a-km-zA-HJ-NP-Z1-9]{25,34}$", addr):
            return _valid_base58check(addr)
        return bool(re.match(r"^bc1[a-zA-Z0-9]{8,87}$", addr))
    if chain in ("ETH", "USDT"):
        return bool(re.match(r"^0x[a-fA-F0-9]{40}$|^T[a-zA-Z0-9]{33}$", addr))
    if chain == "SOL":
        return bool(re.match(r"^[1-9A-HJ-NP-Za-km-z]{32,44}$", addr))
    if chain == "LTC":
        return bool(re.match(r"^(L|M)[a-km-zA-HJ-NP-Z1-9]{26,34}$|^ltc1[a-zA-Z0-9]{8,87}$", addr))
    if chain == "XMR":
        return bool(re.match(r"^[48][0-9a-zA-Z]{94}$", addr))
    if chain == "XRP":
        return bool(re.match(r"^r[0-9a-zA-Z]{24,34}$", addr))
    return bool(re.match(r"^[a-zA-Z0-9]{25,95}$", addr))
