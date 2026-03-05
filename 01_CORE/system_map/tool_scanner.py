from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


@dataclass(slots=True)
class ToolRecord:
  tool_id: str
  path: str
  tool_type: str
  exports: list[str] = field(default_factory=list)
  workflows: list[str] = field(default_factory=list)


class ToolScanner:
  def __init__(self, root: str | Path) -> None:
    self.root = Path(root).resolve()
    self._scan_roots = [
      self.root / "tools",
      self.root / "01_CORE" / "scripts",
      self.root / "05_SCRIPTS",
      self.root / "01_CORE" / "vo3lkr_runner_pack_BC_telemetry_trust_v1" / "scripts",
    ]

  def scan_tools(self) -> list[ToolRecord]:
    records: list[ToolRecord] = []
    for base in self._scan_roots:
      if not base.exists() or not base.is_dir():
        continue
      for file_path in base.rglob("*"):
        if not file_path.is_file():
          continue
        suffix = file_path.suffix.lower()
        if suffix not in {".ps1", ".py", ".cmd", ".bat", ".sh"}:
          continue
        rel = str(file_path.relative_to(self.root)).replace("\\", "/")
        records.append(
          ToolRecord(
            tool_id=file_path.stem,
            path=rel,
            tool_type=self._type_for_suffix(suffix),
            exports=self._extract_exports(file_path),
            workflows=[rel] if any(x in rel.lower() for x in ["workflow", "run", "orchestr"]) else [],
          )
        )
    return sorted(records, key=lambda x: x.path.lower())

  def scan_workflows(self) -> list[dict[str, Any]]:
    workflows: list[dict[str, Any]] = []
    for record in self.scan_tools():
      path_l = record.path.lower()
      if any(token in path_l for token in ["workflow", "run", "pipeline", "automation", "orchestr"]):
        workflows.append(
          {
            "name": record.tool_id,
            "path": record.path,
            "tool_type": record.tool_type,
          }
        )
    return workflows

  def to_dict(self, tools: list[ToolRecord]) -> list[dict[str, Any]]:
    return [
      {
        "tool_id": x.tool_id,
        "path": x.path,
        "tool_type": x.tool_type,
        "exports": x.exports,
        "workflows": x.workflows,
      }
      for x in tools
    ]

  def _type_for_suffix(self, suffix: str) -> str:
    if suffix == ".ps1":
      return "powershell"
    if suffix == ".py":
      return "python"
    return "script"

  def _extract_exports(self, file_path: Path) -> list[str]:
    try:
      text = file_path.read_text(encoding="utf-8", errors="ignore")
    except Exception:
      return []
    exports: list[str] = []
    for line in text.splitlines():
      line_l = line.strip().lower()
      if line_l.startswith("def "):
        exports.append(line.strip().split("(")[0].replace("def ", ""))
      elif line_l.startswith("function "):
        exports.append(line.strip().split("{")[0].replace("function ", "").strip())
    return exports[:25]
