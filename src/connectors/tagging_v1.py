from __future__ import annotations

import hashlib
from dataclasses import dataclass
from pathlib import Path

from .base import Attachment


@dataclass(frozen=True)
class TaggedMessageV1:
    tags_raw: tuple[str, ...]
    tags_norm: tuple[str, ...]
    tag_kv: dict[str, str]
    header: dict[str, str]
    body: str
    body_sha256: str
    attachments: tuple[Attachment, ...]


def _sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _split_attachment_names(value: str) -> list[str]:
    # Accept comma/semicolon separated.
    parts = [p.strip() for p in value.replace(";", ",").split(",")]
    return [p for p in parts if p]


def parse_tagging_spec_v1(*, text: str, source_path: Path) -> TaggedMessageV1:
    """Parse Tagging Spec v1.0.

    1) First line: tags are tokens starting with '#'
    2) Header: KEY: VALUE lines until first blank line
    3) Body: remainder

    Attachments: optional header key ATTACHMENTS/ATTACH with comma/semicolon separated names.
    """

    lines = text.splitlines()
    if not lines:
        tags_raw: list[str] = []
        header: dict[str, str] = {}
        body = ""
    else:
        tag_line = lines[0]
        tags_raw = [tok[1:] for tok in tag_line.split() if tok.startswith("#") and len(tok) > 1]

        header = {}
        i = 1
        while i < len(lines):
            line = lines[i]
            if not line.strip():
                i += 1
                break
            if ":" not in line:
                break
            k, v = line.split(":", 1)
            header[k.strip().upper()] = v.strip()
            i += 1

        body = "\n".join(lines[i:]).rstrip()

    tags_norm_list: list[str] = []
    kv: dict[str, str] = {}
    for t in tags_raw:
        t_stripped = t.strip()
        if not t_stripped:
            continue
        tags_norm_list.append(t_stripped.upper())
        if ":" in t_stripped:
            k, v = t_stripped.split(":", 1)
            if k.strip():
                kv[k.strip().upper()] = v.strip().upper()

    body_sha = _sha256_text(body)

    attachments: list[Attachment] = []

    # Spec v1.0: attachments are files alongside the message using naming:
    # <msg_stem>__attach_01.png, <msg_stem>__attach_02.pdf, ...
    attach_glob = f"{source_path.stem}__attach_*"
    for p in sorted(source_path.parent.glob(attach_glob)):
        if p.is_file():
            attachments.append(Attachment(name=p.name, path=p.resolve()))

    # Optional: allow explicit list in header (kept for backwards compatibility).
    attach_value = header.get("ATTACHMENTS") or header.get("ATTACH") or ""
    if attach_value:
        seen = {a.name for a in attachments}
        for name in _split_attachment_names(attach_value):
            if name in seen:
                continue
            p = (source_path.parent / name).resolve()
            attachments.append(Attachment(name=name, path=p))

    return TaggedMessageV1(
        tags_raw=tuple(tags_raw),
        tags_norm=tuple(tags_norm_list),
        tag_kv=kv,
        header=header,
        body=body,
        body_sha256=body_sha,
        attachments=tuple(attachments),
    )
