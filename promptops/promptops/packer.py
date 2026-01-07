from __future__ import annotations

import json
import zipfile
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

from promptops.validator import load_validated_prompts, ValidationResult


@dataclass(frozen=True)
class PackResult:
    markdown_path: Path
    zip_path: Path
    validation: ValidationResult


def _format_prompt_md(prompt: Dict[str, Any]) -> str:
    tags = ", ".join(prompt.get("tags", []) or [])
    metadata = json.dumps(prompt.get("metadata") or {}, ensure_ascii=False)
    lines = [
        f"## {prompt.get('name','').strip() or prompt.get('id','(no id)')}",
        "",
        f"**ID:** {prompt.get('id','')}  ",
        f"**Tags:** {tags if tags else 'n/a'}  ",
        f"**Metadata:** {metadata}",
        "",
        "```",
        prompt.get("text", ""),
        "```",
        "",
    ]
    return "\n".join(lines)


def build_markdown(payload: Dict[str, Any]) -> str:
    prompts: List[Dict[str, Any]] = payload.get("prompts", [])
    header = [
        "# Prompt Pack",
        "",
        f"Generated: {datetime.now(timezone.utc).isoformat()}",
        f"Prompts: {len(prompts)}",
        "",
        "| id | name | tags |",
        "| --- | --- | --- |",
    ]
    for item in prompts:
        tags = ", ".join(item.get("tags", []) or [])
        header.append(f"| {item.get('id','')} | {item.get('name','')} | {tags} |")
    header.append("")

    body_parts = [header]
    for item in prompts:
        body_parts.append([_format_prompt_md(item)])
    # Flatten parts
    lines: List[str] = []
    for part in body_parts:
        lines.extend(part)
    return "\n".join(lines) + "\n"


def pack_prompts(prompts_path: Path, out_dir: Path) -> PackResult:
    payload, validation = load_validated_prompts(prompts_path)
    out_dir.mkdir(parents=True, exist_ok=True)

    md_path = out_dir / "prompt_pack.md"
    zip_path = out_dir / "prompt_pack.zip"

    if not validation.ok:
        # still write a note for visibility
        md_path.write_text("Validation failed. See errors.\n", encoding="utf-8")
        return PackResult(markdown_path=md_path, zip_path=zip_path, validation=validation)

    markdown = build_markdown(payload)
    md_path.write_text(markdown, encoding="utf-8")

    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.write(md_path, arcname="prompt_pack.md")
        zf.write(prompts_path, arcname="prompts.json")

    return PackResult(markdown_path=md_path, zip_path=zip_path, validation=validation)


__all__ = ["PackResult", "pack_prompts", "build_markdown"]
