"""Secret Tower utility helpers (safe-by-default)."""

from __future__ import annotations

import hashlib
import math
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable

_CONTEXT_KEYWORDS = (
    "KEY",
    "TOKEN",
    "SECRET",
    "PASSWORD",
    "CLIENT_SECRET",
    "REFRESH_TOKEN",
    "API_KEY",
    "BEARER",
    "AUTH",
    "PRIVATE",
)
_CONTEXT_RE = re.compile(r"(?i)\b(?:" + "|".join(re.escape(k) for k in _CONTEXT_KEYWORDS) + r")\b")
_CONTEXT_PARTS = {
    "key",
    "token",
    "secret",
    "password",
    "client",
    "clientid",
    "clientsecret",
    "refresh",
    "bearer",
    "auth",
    "private",
    "apikey",
    "api",
}


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def sha256_fingerprint(value: str) -> str:
    data = value.encode("utf-8", errors="replace")
    return hashlib.sha256(data).hexdigest()


def mask_secret(value: str, prefix: int = 4, suffix: int = 4) -> str:
    if value is None:
        return "…masked…"
    if len(value) <= (prefix + suffix + 1):
        return "…masked…"
    return f"{value[:prefix]}…{value[-suffix:]}"


def shannon_entropy(text: str) -> float:
    if not text:
        return 0.0
    counts: dict[str, int] = {}
    for ch in text:
        counts[ch] = counts.get(ch, 0) + 1
    length = len(text)
    entropy = 0.0
    for count in counts.values():
        p = count / length
        entropy -= p * math.log2(p)
    return entropy


def looks_binary(chunk: bytes) -> bool:
    return b"\x00" in chunk


def normalize_path(path: str) -> str:
    return path.replace("\\", "/")


def compact_whitespace(s: str) -> str:
    return re.sub(r"\s+", " ", s).strip()


def safe_context_hint(line: str) -> str:
    key_name_re = re.compile(
        r"(?i)\b([A-Z0-9_]*(?:key|token|secret|password|client_id|client_secret|refresh_token|bearer|auth)[A-Z0-9_]*)\b"
    )
    m = key_name_re.search(line)
    if m:
        return f"Umgebungs-/Keyname nahe Fund: {m.group(1)}"
    return "Keine direkte Key-Benennung im Umfeld erkannt"


def has_context_keywords(text: str) -> bool:
    return _CONTEXT_RE.search(text or "") is not None


def has_context_keywords_near(line: str, start: int, end: int, window: int = 80) -> bool:
    left = max(0, start - window)
    right = min(len(line), end + window)
    return has_context_keywords(line[left:right])


def token_contains_context_word(token: str) -> bool:
    parts = [p for p in re.split(r"[^A-Za-z0-9]+", token.lower()) if p]
    if not parts:
        return False
    compact = "".join(parts)
    if compact in _CONTEXT_PARTS:
        return True
    return any(part in _CONTEXT_PARTS for part in parts)


def extract_dir(path: str) -> str:
    p = Path(normalize_path(path))
    parent = str(p.parent)
    if parent in ("", "."):
        return "."
    return normalize_path(parent)


def summarize_counter(values: Iterable[str]) -> dict[str, int]:
    out: dict[str, int] = {}
    for item in values:
        out[item] = out.get(item, 0) + 1
    return dict(sorted(out.items(), key=lambda kv: kv[0]))
