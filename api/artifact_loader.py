"""SHA-256 allowlisted artifact loader (blocks unverified/untrusted deserialization)."""

import hashlib
import json
from pathlib import Path
from typing import Any

import torch


def sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


class VerifiedArtifactLoader:
    """Loads only artifacts whose SHA-256 matches an explicit allowlist."""

    def __init__(self, allowlist_path: str | None = None, allowlist: dict[str, str] | None = None) -> None:
        if allowlist is not None:
            self.allowlist = dict(allowlist)
        elif allowlist_path and Path(allowlist_path).is_file():
            with open(allowlist_path, "r") as f:
                data = json.load(f)
            self.allowlist = dict(data.get("sha256_allowlist", {}))
        else:
            self.allowlist = {}

    def verify_file(self, artifact_name: str, file_path: str) -> str:
        expected = self.allowlist.get(artifact_name)
        if not expected:
            raise PermissionError(
                f"Artifact '{artifact_name}' is not in the verified SHA-256 allowlist."
            )
        actual = sha256_file(file_path)
        if actual != expected:
            raise PermissionError(
                f"SHA-256 mismatch for '{artifact_name}': expected {expected}, got {actual}."
            )
        return actual

    def load_torch_weights_only(self, artifact_name: str, file_path: str) -> Any:
        """Load PyTorch checkpoint strictly with weights_only=True after SHA-256 verification."""
        self.verify_file(artifact_name, file_path)
        return torch.load(file_path, map_location="cpu", weights_only=True)

    def load_json_verified(self, artifact_name: str, file_path: str) -> dict[str, Any]:
        """Load JSON artifact strictly after SHA-256 verification."""
        self.verify_file(artifact_name, file_path)
        with open(file_path, "r", encoding="utf-8") as f:
            return dict(json.load(f))
