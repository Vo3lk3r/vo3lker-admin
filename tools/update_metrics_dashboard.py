"""
Update metrics dashboard data by parsing the nightly trend issue.

Inputs via environment:
  - GITHUB_TOKEN: GitHub token (Actions or local PAT). Used for higher rate limits.
  - GITHUB_REPOSITORY: "owner/repo" (e.g., "Vo3lk3r/vo3lker-admin").
  - TREND_ISSUE_NUMBER: Optional explicit issue number to read.

Outputs:
  - docs/metrics-dashboard/data/trend.json (sorted ascending by date)

Contract & constraints:
  - Stdlib only (no third-party packages).
  - Defensive parsing: if rows fail, skip with a warning; exit code remains 0.
  - Supports slight format drift in the table header by using flexible field mapping.
"""

from __future__ import annotations

import json
import os
import urllib.request
from dataclasses import asdict, dataclass
from datetime import datetime
from pathlib import Path
from typing import Any

API_BASE = "https://api.github.com"


def _http_get(url: str, token: str | None) -> dict[str, Any] | list[Any]:
    req = urllib.request.Request(url)
    req.add_header("Accept", "application/vnd.github+json")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(req, timeout=30) as resp:
        raw = resp.read().decode("utf-8", errors="replace")
        return json.loads(raw)


def _find_trend_issue(repo: str, token: str | None, explicit_number: str | None) -> dict[str, Any] | None:
    owner, name = repo.split("/", 1)
    if explicit_number and explicit_number.strip():
        url = f"{API_BASE}/repos/{owner}/{name}/issues/{explicit_number.strip()}"
        try:
            return _http_get(url, token)
        except Exception:
            return None

    # newest open issue with label nightly-trend
    url = (
        f"{API_BASE}/repos/{owner}/{name}/issues?labels=nightly-trend&state=open&sort=created&direction=desc&per_page=1"
    )
    try:
        arr = _http_get(url, token)
        if isinstance(arr, list) and arr:
            return arr[0]
    except Exception:
        return None
    return None


def _strip(s: str | None) -> str:
    return (s or "").strip()


def _normalize_header_cell(cell: str) -> str:
    c = cell.strip().lower()
    c = c.replace(" ", "_")
    c = c.replace("-", "_")
    return c


def _parse_percent_to_ratio(text: str) -> float:
    t = text.strip()
    if not t:
        return 0.0
    if t.endswith("%"):
        try:
            return float(t[:-1]) / 100.0
        except Exception:
            return 0.0
    try:
        # already a ratio 0..1
        val = float(t)
        return val if 0.0 <= val <= 1.0 else max(0.0, min(1.0, val))
    except Exception:
        return 0.0


def _parse_int(text: str) -> int:
    try:
        return int(text.strip())
    except Exception:
        return 0


def _has_alert_markers(line: str) -> bool:
    line_lower = line.lower()
    return ("alert" in line_lower) or ("🔴" in line)


@dataclass
class TrendRow:
    date: str
    semantic_mode: str
    dataset_type: str
    overall_pass_rate: float
    fail_count: int
    data_integrity_skipped: int
    data_integrity_counted: int
    dataset_count: int
    alert: bool


def _map_header(header_cells: list[str]) -> dict[str, int]:
    """Map flexible header names to canonical keys.

    Recognized (case-insensitive, underscores normalized):
      - date -> date
      - mode | semantic_mode -> semantic_mode
      - dataset_type | type -> dataset_type
      - overall_pass_rate | pass_rate | pass% -> overall_pass_rate
      - fail | fails | failcount -> fail_count
      - data_int_skip | data_integrity_skipped -> data_integrity_skipped
      - data_int_count | data_integrity_counted -> data_integrity_counted
      - datasets | dataset_count -> dataset_count
    """
    keys: dict[str, int] = {}
    for idx, raw in enumerate(header_cells):
        h = _normalize_header_cell(raw)
        if h in {"date"}:
            keys["date"] = idx
        elif h in {"mode", "semantic_mode"}:
            keys["semantic_mode"] = idx
        elif h in {"dataset_type", "type"}:
            keys["dataset_type"] = idx
        elif h in {"overall_pass_rate", "pass_rate", "pass%", "pass_pct", "pass_percentage"}:
            keys["overall_pass_rate"] = idx
        elif h in {"fail", "fails", "failcount"}:
            keys["fail_count"] = idx
        elif h in {"data_int_skip", "data_integrity_skipped", "skip"}:
            keys["data_integrity_skipped"] = idx
        elif h in {"data_int_count", "data_integrity_counted", "count"}:
            keys["data_integrity_counted"] = idx
        elif h in {"datasets", "dataset_count"}:
            keys["dataset_count"] = idx
    return keys


def _parse_table_lines(lines: list[str]) -> list[TrendRow]:
    # Find the first table whose header row contains pipes and a 'date' column
    tables: list[tuple[int, int]] = []  # (start_idx, end_idx)
    i = 0
    n = len(lines)
    while i < n:
        if lines[i].strip().startswith("|") and ("|" in lines[i]):
            start = i
            i += 1
            while i < n and lines[i].strip().startswith("|"):
                i += 1
            end = i
            if end - start >= 2:
                tables.append((start, end))
        else:
            i += 1

    rows: list[TrendRow] = []
    for start, end in tables:
        header = [c.strip() for c in lines[start].split("|") if c.strip()]
        cols_map = _map_header(header)
        if "date" not in cols_map:
            continue

        for j in range(start + 1, end):
            ln = lines[j].strip()
            if not ln or not ln.startswith("|"):
                continue
            parts = [c.strip() for c in ln.split("|") if c.strip()]
            try:
                date_str = _strip(parts[cols_map.get("date", -1)])
                # Allow dates like YYYY-MM-DD or with time; truncate to date
                if "T" in date_str:
                    try:
                        dt = datetime.fromisoformat(date_str)
                        date_str = dt.date().isoformat()
                    except Exception:
                        date_str = date_str.split(" ")[0]

                semantic_mode = _strip(parts[cols_map.get("semantic_mode", -1)]) or "unknown"
                dataset_type = _strip(parts[cols_map.get("dataset_type", -1)]) or "unknown"
                pass_text = _strip(parts[cols_map.get("overall_pass_rate", -1)])
                overall_pass_rate = _parse_percent_to_ratio(pass_text)
                fail_count = (
                    _parse_int(_strip(parts[cols_map.get("fail_count", -1)])) if "fail_count" in cols_map else 0
                )
                data_int_skip = (
                    _parse_int(_strip(parts[cols_map.get("data_integrity_skipped", -1)]))
                    if "data_integrity_skipped" in cols_map
                    else 0
                )
                data_int_count = (
                    _parse_int(_strip(parts[cols_map.get("data_integrity_counted", -1)]))
                    if "data_integrity_counted" in cols_map
                    else 0
                )
                dataset_count = (
                    _parse_int(_strip(parts[cols_map.get("dataset_count", -1)])) if "dataset_count" in cols_map else 0
                )

                alert = _has_alert_markers(ln)

                rows.append(
                    TrendRow(
                        date=date_str,
                        semantic_mode=semantic_mode,
                        dataset_type=dataset_type,
                        overall_pass_rate=overall_pass_rate,
                        fail_count=fail_count,
                        data_integrity_skipped=data_int_skip,
                        data_integrity_counted=data_int_count,
                        dataset_count=dataset_count,
                        alert=alert,
                    )
                )
            except Exception as e:
                print(f"[WARN] skip unparsable row: {ln} ({e})")
                continue

    # Sort ascending by date
    def _key(r: TrendRow) -> tuple:
        try:
            return (datetime.fromisoformat(r.date).date(), r.semantic_mode)
        except Exception:
            return (datetime.min.replace(tzinfo=None).date(), r.semantic_mode)

    return sorted(rows, key=_key)


def main() -> int:
    token = os.environ.get("GITHUB_TOKEN")
    repo = os.environ.get("GITHUB_REPOSITORY") or "Vo3lk3r/vo3lker-admin"
    trend_issue_number = os.environ.get("TREND_ISSUE_NUMBER")

    issue = _find_trend_issue(repo, token, trend_issue_number)
    if not issue:
        print("[WARN] No trend issue found; writing empty dataset.")
        data_dir = Path("docs/metrics-dashboard/data")
        data_dir.mkdir(parents=True, exist_ok=True)
        (data_dir / "trend.json").write_text("[]\n", encoding="utf-8")
        return 0

    body = _strip(issue.get("body"))
    if not body:
        print("[WARN] Trend issue body empty; writing empty dataset.")
        data_dir = Path("docs/metrics-dashboard/data")
        data_dir.mkdir(parents=True, exist_ok=True)
        (data_dir / "trend.json").write_text("[]\n", encoding="utf-8")
        return 0

    lines = body.splitlines()
    rows = _parse_table_lines(lines)

    data_dir = Path("docs/metrics-dashboard/data")
    data_dir.mkdir(parents=True, exist_ok=True)
    out_path = data_dir / "trend.json"
    payload = [asdict(r) for r in rows]
    out_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"[OK] trend.json written: {out_path} ({len(payload)} rows)")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main()) from None
    except Exception as e:
        # Defensive: never fail the workflow hard.
        print(f"[WARN] Unexpected error: {type(e).__name__}: {e}")
        # Write empty dataset to keep deploy deterministic
        try:
            data_dir = Path("docs/metrics-dashboard/data")
            data_dir.mkdir(parents=True, exist_ok=True)
            (data_dir / "trend.json").write_text("[]\n", encoding="utf-8")
        except Exception:
            pass
        raise SystemExit(0) from None
