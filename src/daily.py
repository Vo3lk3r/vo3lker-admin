from __future__ import annotations

import argparse
import csv
import json
import os
import subprocess
import sys
from dataclasses import dataclass
from datetime import date as date_type
from datetime import datetime
from pathlib import Path

from src.config import load_connector_config
from src.evidence import sha256_file, write_manifest_for_primary
from src.ingest import run_ingest_once


def _project_root() -> Path:
    return Path(__file__).resolve().parents[1]


def _parse_date(value: str) -> date_type:
    try:
        return datetime.strptime(value, "%Y-%m-%d").date()
    except ValueError as e:
        raise ValueError(f"Invalid --date '{value}' (expected YYYY-MM-DD): {e}")


def _as_abs_under_repo(path_str: str, *, repo_root: Path) -> Path:
    p = Path(path_str)
    return (p if p.is_absolute() else (repo_root / p)).resolve()


def _relpath_for_display(path: Path, *, repo_root: Path) -> str:
    try:
        return str(path.resolve().relative_to(repo_root.resolve())).replace("\\", "/")
    except Exception:
        return str(path)


def _safe_read_json(path: Path) -> dict:
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
        return payload if isinstance(payload, dict) else {}
    except Exception:
        return {}


def _title_from_response(resp: dict) -> str:
    header = resp.get("header") if isinstance(resp.get("header"), dict) else {}
    title = str(header.get("TITLE") or header.get("NAME") or "").strip()
    if title:
        return title
    subj = str(resp.get("header", {}).get("SUBJECT") or "").strip()
    if subj:
        return subj
    return str(resp.get("domain") or "")


def _priority_from_response(resp: dict) -> str:
    header = resp.get("header") if isinstance(resp.get("header"), dict) else {}
    return str(header.get("PRIORITY") or "").strip()


def _due_or_deadline_from_response(resp: dict) -> str:
    header = resp.get("header") if isinstance(resp.get("header"), dict) else {}
    due = str(header.get("DUE") or "").strip()
    if due:
        return due
    deadline = str(header.get("DEADLINE") or "").strip()
    if deadline:
        return deadline
    return ""


def _load_deadlines_for_digest(*, ssot_root: Path, run_date: date_type) -> dict[str, list[dict[str, str]]]:
    """Load open deadlines and group for digest.

    Groups:
    - overdue: due_date < run_date
    - due_3: due_date in [run_date, run_date+3]
    - next_14: due_date in (run_date+3, run_date+14]
    """

    csv_path = (ssot_root / "registers" / "deadlines.csv").resolve()
    if not csv_path.exists():
        return {"overdue": [], "due_3": [], "next_14": []}

    rows: list[dict[str, str]] = []
    with csv_path.open("r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        for r in reader:
            row = {k: (v or "") for k, v in r.items()}
            if (row.get("status") or "").strip().lower() != "open":
                continue
            due = (row.get("due_date") or "").strip()
            try:
                due_d = datetime.strptime(due, "%Y-%m-%d").date()
            except Exception:
                continue
            row["_due_date"] = due_d.isoformat()
            rows.append(row)

    def sort_key(r: dict[str, str]) -> tuple:
        return (
            r.get("_due_date", ""),
            r.get("priority", ""),
            r.get("area", ""),
            r.get("title", ""),
            r.get("deadline_id", ""),
        )

    rows = sorted(rows, key=sort_key)

    overdue: list[dict[str, str]] = []
    due_3: list[dict[str, str]] = []
    next_14: list[dict[str, str]] = []

    for r in rows:
        due_d = datetime.strptime(r.get("_due_date", "1970-01-01"), "%Y-%m-%d").date()
        delta = (due_d - run_date).days
        if delta < 0:
            overdue.append(r)
        elif delta <= 3:
            due_3.append(r)
        elif delta <= 14:
            next_14.append(r)

    return {"overdue": overdue, "due_3": due_3, "next_14": next_14}


def _render_deadlines_section(groups: dict[str, list[dict[str, str]]]) -> list[str]:
    lines: list[str] = []
    lines.append("## DEADLINES")

    def render_group(title: str, items: list[dict[str, str]]) -> None:
        lines.append(f"### {title}")
        if not items:
            lines.append("- (none)")
            lines.append("")
            return
        for r in items:
            lines.append(
                f"- {r.get('due_date','')} | {r.get('priority','')} | {r.get('area','')} | {r.get('title','')}"
                f" | source={r.get('source_ref','')} | id={r.get('deadline_id','')}"
            )
        lines.append("")

    render_group("Overdue", groups.get("overdue", []))
    render_group("Due in <= 3 days", groups.get("due_3", []))
    render_group("Next 14 days", groups.get("next_14", []))

    return lines


@dataclass(frozen=True)
class MessageDigest:
    connector: str
    message_id: str
    status: str
    domain: str
    action: str
    title: str
    priority: str
    due_or_deadline: str
    artifacts: list[tuple[str, str]]  # (path_rel_or_abs, sha256)
    ssot_meta: dict | None
    error: str | None


def _build_statepack(*, repo_root: Path, out_dir: Path, prefix: str = "VO3LK3R_STATEPACK") -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)

    try:
        rev = subprocess.run(
            ["git", "-C", str(repo_root), "rev-parse", "--short", "HEAD"],
            check=True,
            capture_output=True,
            text=True,
        ).stdout.strip()
    except (subprocess.CalledProcessError, FileNotFoundError) as e:
        raise RuntimeError(f"Failed to get git revision for statepack: {e}")

    stamp = datetime.now().strftime("%Y-%m-%d_%H%M%S")
    zip_name = f"{prefix}_{stamp}__{rev}.zip"
    zip_path = (out_dir / zip_name).resolve()

    try:
        subprocess.run(
            ["git", "-C", str(repo_root), "archive", "--format=zip", "-o", str(zip_path), "HEAD"],
            check=True,
            capture_output=True,
            text=True,
        )
    except subprocess.CalledProcessError as e:
        raise RuntimeError(f"git archive failed: {e.stderr.strip() or e}")

    if not zip_path.exists() or zip_path.stat().st_size <= 0:
        raise RuntimeError(f"Statepack ZIP was not created: {zip_path}")

    return zip_path


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="daily", description="Vo3lk3r Daily Autopilot (offline, deterministic)")
    p.add_argument("--date", default=None, help="Run date (YYYY-MM-DD). Default: today (local).")
    p.add_argument(
        "--config",
        default=None,
        help="Connector config path. Default: 01_SYSTEM/base/CONNECTOR_CONFIG.json",
    )
    p.add_argument(
        "--ssot-root",
        default=None,
        help="Override SSOT root (uses same resolution logic as ingest).",
    )
    p.add_argument(
        "--out",
        default=None,
        help="Daily output base dir. Default: output/daily (date subdir added).",
    )
    p.add_argument("--reprocess", action="store_true", help="Reprocess even if already processed markers exist.")
    p.add_argument("--only", default=None, help="Only process a single message id.")
    p.add_argument("--limit", default=None, help="Process at most N messages (across connectors).")
    p.add_argument("--statepack", action="store_true", help="Build a clean tracked-only statepack zip into exports/.")
    p.add_argument("--no-digest", action="store_true", help="Skip writing DAILY_DIGEST.md (still runs ingest).")
    return p


def main() -> int:
    args = build_parser().parse_args()

    repo_root = _project_root()

    run_date = _parse_date(args.date) if args.date else datetime.now().date()
    date_str = run_date.isoformat()

    out_base = args.out or "output/daily"
    out_base_abs = _as_abs_under_repo(out_base, repo_root=repo_root)
    daily_dir = (out_base_abs / date_str).resolve()
    daily_dir.mkdir(parents=True, exist_ok=True)

    cli_overrides: dict[str, object] = {}
    if args.ssot_root:
        cli_overrides.setdefault("paths", {})
        cli_overrides["paths"]["ssot_root"] = str(args.ssot_root)

    cfg = load_connector_config(
        config_path=(str(args.config) if args.config else None),
        cli_overrides=cli_overrides,
        repo_root=repo_root,
    )

    # Apply debug_paths default via env var (ingest/evidence use this at runtime).
    if bool(cfg.debug_paths):
        os.environ["VO3LK3R_DEBUG_PATHS"] = "1"
    else:
        os.environ.pop("VO3LK3R_DEBUG_PATHS", None)

    connectors = list(cfg.enabled_connectors)

    limit: int | None
    if args.limit is not None:
        try:
            lim = int(args.limit)
        except Exception:
            raise SystemExit("--limit must be an integer")
        limit = None if lim <= 0 else lim
    else:
        limit = cfg.limit

    reprocess = bool(args.reprocess) is True

    results = run_ingest_once(
        project_root=repo_root,
        connectors=connectors,
        zip_enabled=bool(cfg.zip_enabled),
        inbox_dir_overrides=dict(cfg.inbox_by_connector),
        outbox_dir_overrides=dict(cfg.outbox_by_connector),
        ssot_root=cfg.ssot_root,
        reprocess=reprocess,
        only=(str(args.only).strip() if args.only else None),
        limit=limit,
    )

    # Collect per-message details for digest (deterministic ordering).
    digests: list[MessageDigest] = []
    warnings: list[str] = []

    for r in sorted(results, key=lambda x: (x.connector, x.message_id)):
        outbox_dir = r.outbox_dir
        response_path = outbox_dir / "response.json"
        resp = _safe_read_json(response_path) if response_path.exists() else {}

        domain = str(resp.get("domain") or "").strip()
        action = str(resp.get("action") or "").strip()

        # Prefer response.manifest.json for SSOT metadata.
        manifest_path = outbox_dir / "response.manifest.json"
        manifest = _safe_read_json(manifest_path) if manifest_path.exists() else {}
        ctx = manifest.get("context") if isinstance(manifest.get("context"), dict) else {}
        ssot_meta = ctx.get("ssot") if isinstance(ctx.get("ssot"), dict) else None

        artifacts: list[tuple[str, str]] = []
        for p in sorted(set(Path(x) for x in r.artifacts), key=lambda p: str(p)):
            if not p.exists() or not p.is_file():
                continue
            try:
                sha = sha256_file(p)
            except Exception:
                sha = ""
            artifacts.append((_relpath_for_display(p, repo_root=repo_root), sha))

        digests.append(
            MessageDigest(
                connector=r.connector,
                message_id=r.message_id,
                status=r.status,
                domain=domain,
                action=action,
                title=_title_from_response(resp),
                priority=_priority_from_response(resp),
                due_or_deadline=_due_or_deadline_from_response(resp),
                artifacts=artifacts,
                ssot_meta=ssot_meta,
                error=r.error,
            )
        )

        if r.status != "ok":
            warnings.append(f"{r.connector}/{r.message_id}: status={r.status} error={r.error}")

    # Optional statepack.
    statepack_path: Path | None = None
    statepack_sha: str | None = None
    if bool(args.statepack):
        statepack_path = _build_statepack(repo_root=repo_root, out_dir=(repo_root / "exports").resolve())
        statepack_sha = sha256_file(statepack_path)

    if bool(args.no_digest):
        return 0

    run_id = datetime.now().strftime("%Y%m%d_%H%M%S")
    run_ts = datetime.now().isoformat(timespec="seconds")

    # Summary counts.
    counts_by_connector: dict[str, int] = {}
    for d in digests:
        counts_by_connector[d.connector] = counts_by_connector.get(d.connector, 0) + 1

    # Registry changes.
    ssot_changes: list[dict[str, str]] = []
    for d in digests:
        if not d.ssot_meta:
            continue
        op = str(d.ssot_meta.get("operation") or "")
        target = str(d.ssot_meta.get("target") or "")
        record_id = str(d.ssot_meta.get("record_id") or "")
        before = ""
        after = ""
        if isinstance(d.ssot_meta.get("before"), dict):
            before = str(d.ssot_meta["before"].get("sha256") or "")
        if isinstance(d.ssot_meta.get("after"), dict):
            after = str(d.ssot_meta["after"].get("sha256") or "")

        ssot_changes.append(
            {
                "operation": op,
                "target": target,
                "record_id": record_id,
                "before_sha256": before,
                "after_sha256": after,
            }
        )

    digest_path = (daily_dir / "DAILY_DIGEST.md").resolve()

    lines: list[str] = []
    lines.append(f"# DAILY DIGEST — {date_str}")
    lines.append("")
    lines.append(f"Run-ID: {run_id}")
    lines.append(f"Timestamp: {run_ts}")
    lines.append("")

    lines.append("## Connectors")
    for c in sorted(connectors):
        lines.append(f"- {c}: {counts_by_connector.get(c, 0)} message(s)")
    lines.append("")

    # DEADLINES section (from SSOT)
    try:
        dl_groups = _load_deadlines_for_digest(ssot_root=cfg.ssot_root, run_date=run_date)
        lines.extend(_render_deadlines_section(dl_groups))
    except Exception:
        # Keep digest resilient; do not fail the daily pipeline due to deadlines formatting.
        err = sys.exc_info()[1]
        lines.append("## DEADLINES")
        lines.append(f"- (error loading deadlines: {err})")
        lines.append("")

    lines.append("## Messages")
    for d in digests:
        lines.append(f"### {d.connector}/{d.message_id}")
        lines.append(f"- status: {d.status}")
        lines.append(f"- domain: {d.domain}")
        lines.append(f"- action: {d.action}")
        if d.title:
            lines.append(f"- title: {d.title}")
        if d.priority:
            lines.append(f"- priority: {d.priority}")
        if d.due_or_deadline:
            lines.append(f"- due/deadline: {d.due_or_deadline}")
        if d.artifacts:
            lines.append("- artifacts:")
            for p, sha in d.artifacts:
                lines.append(f"  - {p}  (sha256={sha})")
        if d.ssot_meta:
            lines.append("- ssot:")
            lines.append(f"  - operation: {d.ssot_meta.get('operation')}")
            lines.append(f"  - target: {d.ssot_meta.get('target')}")
            lines.append(f"  - record_id: {d.ssot_meta.get('record_id')}")
            before = d.ssot_meta.get("before") if isinstance(d.ssot_meta.get("before"), dict) else {}
            after = d.ssot_meta.get("after") if isinstance(d.ssot_meta.get("after"), dict) else {}
            lines.append(f"  - before_sha256: {before.get('sha256', '')}")
            lines.append(f"  - after_sha256: {after.get('sha256', '')}")
            diff = d.ssot_meta.get("diff_summary") if isinstance(d.ssot_meta.get("diff_summary"), list) else []
            if diff:
                lines.append(f"  - diff_summary: {', '.join(str(x) for x in diff)}")
        if d.error:
            lines.append(f"- error: {d.error}")
        lines.append("")

    lines.append("## Registry Changes")
    if ssot_changes:
        for ch in ssot_changes:
            lines.append(
                f"- {ch['operation']} {ch['target']} id={ch['record_id']} "
                f"before={ch['before_sha256']} after={ch['after_sha256']}"
            )
    else:
        lines.append("- (none)")
    lines.append("")

    if statepack_path is not None and statepack_sha is not None:
        lines.append("## Statepack")
        lines.append(f"- path: {_relpath_for_display(statepack_path, repo_root=repo_root)}")
        lines.append(f"- sha256: {statepack_sha}")
        lines.append("")

    lines.append("## Errors / Warnings")
    if warnings:
        for w in warnings:
            lines.append(f"- {w}")
    else:
        lines.append("- (none)")
    lines.append("")

    digest_path.write_text("\n".join(lines), encoding="utf-8")

    # Evidence manifest for the digest.
    artifacts: list[Path] = [digest_path]

    # Include registry targets (after state) where known.
    for ch in ssot_changes:
        target = ch.get("target")
        if target:
            p = Path(str(target))
            if p.exists() and p.is_file():
                artifacts.append(p)

    if statepack_path is not None:
        artifacts.append(statepack_path)

    context: dict[str, object] = {
        "pipeline": "daily",
        "date": date_str,
        "run_id": run_id,
        "timestamp": run_ts,
        "connectors": sorted(connectors),
        "counts_by_connector": dict(sorted(counts_by_connector.items())),
        "ssot_changes": ssot_changes,
    }
    if statepack_path is not None and statepack_sha is not None:
        context["statepack"] = {
            "path": _relpath_for_display(statepack_path, repo_root=repo_root),
            "sha256": statepack_sha,
        }

    write_manifest_for_primary(primary_path=digest_path, artifacts=artifacts, context=context, schema_version="1.0")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
