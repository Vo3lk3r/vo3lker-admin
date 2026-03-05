from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Any


class DatabaseTool:
  def __init__(self, root: str | Path) -> None:
    self.root = Path(root).resolve()

  def query_database(self, action: str, payload: dict[str, Any]) -> dict[str, Any]:
    action_key = action.strip().lower()
    if action_key not in {"query", "execute"}:
      raise ValueError("DatabaseTool supports actions 'query' and 'execute'.")
    db_path = self._resolve_db(payload.get("db_path", "01_CORE/tools/tools.db"))
    sql = str(payload.get("sql", "")).strip()
    if not sql:
      raise ValueError("Missing SQL statement.")
    params = tuple(payload.get("params", []))

    db_path.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(str(db_path)) as conn:
      cur = conn.cursor()
      cur.execute(sql, params)
      if action_key == "query":
        columns = [x[0] for x in cur.description or []]
        rows = [dict(zip(columns, row)) for row in cur.fetchall()]
        return {"db_path": str(db_path), "rows": rows, "count": len(rows)}
      conn.commit()
      return {"db_path": str(db_path), "rows_affected": cur.rowcount}

  def _resolve_db(self, value: str | Path) -> Path:
    path = Path(value)
    candidate = (self.root / path).resolve(strict=False) if not path.is_absolute() else path.resolve(strict=False)
    try:
      candidate.relative_to(self.root)
      return candidate
    except ValueError as exc:
      raise PermissionError(f"Database path outside workspace root: {candidate}") from exc
