"""Small, auditable security primitives for EDEN SECURITY-001.

These are reference controls, not a production identity/key-management system.
HMAC uses a shared secret; it does not provide non-repudiation or public-key identity.
ReplayGuard is process-local and must be replaced by durable shared state in deployment.
"""
from __future__ import annotations

import hashlib
import hmac
import json
import math
import re
import time
from dataclasses import dataclass
from typing import Any, Mapping

_HEX_256 = re.compile(r"^[0-9a-f]{64}$")


class SecurityError(ValueError):
    """Raised when an input violates a security invariant."""


def _validate_json(value: Any, path: str = "$", depth: int = 0) -> None:
    if depth > 64:
        raise SecurityError(f"maximum JSON depth exceeded at {path}")
    if value is None or isinstance(value, (str, bool, int)):
        return
    if isinstance(value, float):
        if not math.isfinite(value):
            raise SecurityError(f"non-finite number at {path}")
        return
    if isinstance(value, list):
        for i, item in enumerate(value):
            _validate_json(item, f"{path}[{i}]", depth + 1)
        return
    if isinstance(value, dict):
        for key, item in value.items():
            if not isinstance(key, str):
                raise SecurityError(f"non-string object key at {path}")
            _validate_json(item, f"{path}.{key}", depth + 1)
        return
    raise SecurityError(f"unsupported JSON type at {path}: {type(value).__name__}")


def canonical_json_bytes(value: Any) -> bytes:
    """Encode a JSON value deterministically; reject ambiguous/non-JSON values."""
    _validate_json(value)
    return json.dumps(
        value, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
        allow_nan=False,
    ).encode("utf-8")


def sha256_hex(data: bytes) -> str:
    if not isinstance(data, bytes):
        raise TypeError("data must be bytes")
    return hashlib.sha256(data).hexdigest()


def verify_sha256(data: bytes, expected_hex: str) -> bool:
    if not isinstance(expected_hex, str) or not _HEX_256.fullmatch(expected_hex):
        return False
    return hmac.compare_digest(sha256_hex(data), expected_hex)


def _mac_payload(key: bytes, envelope: Mapping[str, Any]) -> str:
    if not isinstance(key, bytes) or len(key) < 32:
        raise SecurityError("HMAC key must contain at least 32 bytes")
    unsigned = {k: v for k, v in envelope.items() if k != "mac"}
    return hmac.new(key, canonical_json_bytes(unsigned), hashlib.sha256).hexdigest()


def sign_envelope(payload: Mapping[str, Any], *, key: bytes, key_id: str,
                  nonce: str, issued_at: int | None = None) -> dict[str, Any]:
    """Create an authenticated envelope. Caller must supply unique nonce per key."""
    if not isinstance(payload, Mapping):
        raise SecurityError("payload must be a mapping")
    if not key_id or not nonce or len(key_id) > 128 or len(nonce) > 256:
        raise SecurityError("key_id and nonce must be non-empty and bounded")
    envelope = {
        "schema": "eden.security.envelope.v1",
        "key_id": key_id,
        "nonce": nonce,
        "issued_at": int(time.time()) if issued_at is None else int(issued_at),
        "payload": dict(payload),
    }
    envelope["mac"] = _mac_payload(key, envelope)
    return envelope


def verify_envelope(envelope: Mapping[str, Any], *, key: bytes,
                    expected_key_id: str, now: int | None = None,
                    max_age_seconds: int = 300, clock_skew_seconds: int = 30) -> bool:
    """Verify schema, key identity, timestamp window and HMAC (not replay state)."""
    try:
        if not isinstance(envelope, Mapping):
            return False
        if envelope.get("schema") != "eden.security.envelope.v1":
            return False
        if envelope.get("key_id") != expected_key_id:
            return False
        if not isinstance(envelope.get("nonce"), str) or not envelope["nonce"]:
            return False
        issued = envelope.get("issued_at")
        if isinstance(issued, bool) or not isinstance(issued, int):
            return False
        current = int(time.time()) if now is None else int(now)
        if issued > current + clock_skew_seconds or current - issued > max_age_seconds:
            return False
        supplied = envelope.get("mac")
        if not isinstance(supplied, str) or not _HEX_256.fullmatch(supplied):
            return False
        expected = _mac_payload(key, envelope)
        return hmac.compare_digest(expected, supplied)
    except (SecurityError, TypeError, ValueError, OverflowError):
        return False


@dataclass
class ReplayGuard:
    """Bounded process-local nonce cache. Not durable or cluster-safe."""
    max_entries: int = 10000

    def __post_init__(self) -> None:
        if self.max_entries < 1:
            raise SecurityError("max_entries must be positive")
        self._seen: dict[tuple[str, str], int] = {}

    def accept(self, key_id: str, nonce: str, *, now: int | None = None,
               ttl_seconds: int = 600) -> bool:
        if not key_id or not nonce or ttl_seconds < 1:
            return False
        current = int(time.time()) if now is None else int(now)
        self._seen = {k: expiry for k, expiry in self._seen.items() if expiry >= current}
        identity = (key_id, nonce)
        if identity in self._seen:
            return False
        if len(self._seen) >= self.max_entries:
            # Fail closed instead of evicting a still-valid nonce.
            return False
        self._seen[identity] = current + ttl_seconds
        return True


class HashChainLedger:
    """Minimal append-only hash chain for tamper-evident local test evidence."""
    GENESIS = "0" * 64

    def __init__(self) -> None:
        self._records: list[dict[str, Any]] = []

    def append(self, record: Mapping[str, Any]) -> dict[str, Any]:
        body = dict(record)
        previous = self._records[-1]["record_hash"] if self._records else self.GENESIS
        committed = {"sequence": len(self._records), "previous_hash": previous, "record": body}
        digest = sha256_hex(canonical_json_bytes(committed))
        item = {**committed, "record_hash": digest}
        self._records.append(item)
        return dict(item)

    def records(self) -> list[dict[str, Any]]:
        return json.loads(json.dumps(self._records))

    @classmethod
    def verify(cls, records: list[Mapping[str, Any]]) -> bool:
        previous = cls.GENESIS
        for index, item in enumerate(records):
            if not isinstance(item, Mapping):
                return False
            if set(item) != {"sequence", "previous_hash", "record", "record_hash"}:
                return False
            if item.get("sequence") != index or item.get("previous_hash") != previous:
                return False
            digest = item.get("record_hash")
            committed = {k: item[k] for k in ("sequence", "previous_hash", "record") if k in item}
            if set(committed) != {"sequence", "previous_hash", "record"}:
                return False
            try:
                expected = sha256_hex(canonical_json_bytes(committed))
            except (SecurityError, TypeError):
                return False
            if not isinstance(digest, str) or not hmac.compare_digest(expected, digest):
                return False
            previous = digest
        return True
