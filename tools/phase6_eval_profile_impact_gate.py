#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import re
import subprocess
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


VERSION_RE = re.compile(r"_v(?P<version>\d+)$")


@dataclass
class ProfileImpact:
    path: str
    profile_name: str
    version_current: int
    version_previous: int | None
    changed: bool
    version_bumped: bool
    added_evaluators: list[str]
    removed_evaluators: list[str]
    required_status_added: list[str]
    required_status_removed: list[str]
    required_status_changed: list[str]
    errors: list[str]


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def _version_from_name(name: str) -> int | None:
    match = VERSION_RE.search(name)
    if not match:
        return None
    return int(match.group("version"))


def _load_previous_from_git(base_ref: str, rel_path: str) -> dict[str, Any] | None:
    try:
        proc = subprocess.run(
            ["git", "show", f"{base_ref}:{rel_path.replace('\\', '/')}"],
            capture_output=True,
            text=True,
            check=False,
            encoding="utf-8",
        )
    except OSError:
        return None

    if proc.returncode != 0:
        return None
    return json.loads(proc.stdout)


def _load_previous(
    *,
    rel_path: str,
    base_profiles_dir: Path | None,
    base_ref: str | None,
) -> dict[str, Any] | None:
    if base_profiles_dir is not None:
        candidate = base_profiles_dir / rel_path
        if candidate.exists():
            return _read_json(candidate)
        return None
    if base_ref:
        return _load_previous_from_git(base_ref, rel_path)
    return None


def _collect_changed_profiles(
    *,
    profiles_dir: Path,
    changed_files_path: Path | None,
) -> list[str]:
    if changed_files_path and changed_files_path.exists():
        changed = []
        for raw in changed_files_path.read_text(encoding="utf-8").splitlines():
            line = raw.strip().replace("\\", "/")
            if line.startswith("eval/profiles/") and line.endswith(".json"):
                changed.append(line)
        return sorted(set(changed))

    return sorted(str(p).replace("\\", "/") for p in profiles_dir.glob("*.json"))


def _diff_list(old: list[str], new: list[str]) -> tuple[list[str], list[str]]:
    old_set = set(old)
    new_set = set(new)
    return sorted(new_set - old_set), sorted(old_set - new_set)


def _diff_required_status(
    old: dict[str, str],
    new: dict[str, str],
) -> tuple[list[str], list[str], list[str]]:
    old_keys = set(old)
    new_keys = set(new)
    added = sorted(new_keys - old_keys)
    removed = sorted(old_keys - new_keys)
    changed = sorted(k for k in old_keys & new_keys if old[k] != new[k])
    return added, removed, changed


def _analyze_profile(
    *,
    rel_path: str,
    current: dict[str, Any],
    previous: dict[str, Any] | None,
    strict: bool,
) -> ProfileImpact:
    errors: list[str] = []
    name = str(current.get("name", ""))
    current_version = _version_from_name(name)
    if not name:
        errors.append("missing profile name")
    if current_version is None:
        errors.append("profile name must end with _v<integer>")
        current_version = -1

    prev_version: int | None = None
    changed = previous is None or current != previous
    version_bumped = True

    previous_name = ""
    old_include: list[str] = []
    old_required: dict[str, str] = {}
    if previous:
        previous_name = str(previous.get("name", ""))
        prev_version = _version_from_name(previous_name)
        if prev_version is None:
            errors.append("previous profile name is missing version suffix")
        if changed and prev_version is not None:
            version_bumped = current_version > prev_version
            if strict and not version_bumped:
                errors.append(
                    f"version bump required for changed profile (old={prev_version}, new={current_version})"
                )
        old_include = [str(x) for x in previous.get("include_evaluators", [])]
        old_required = {
            str(k): str(v) for k, v in dict(previous.get("required_status", {})).items()
        }

    new_include = [str(x) for x in current.get("include_evaluators", [])]
    new_required = {
        str(k): str(v) for k, v in dict(current.get("required_status", {})).items()
    }
    add_eval, rem_eval = _diff_list(old_include, new_include)
    add_req, rem_req, chg_req = _diff_required_status(old_required, new_required)

    return ProfileImpact(
        path=rel_path,
        profile_name=name,
        version_current=current_version,
        version_previous=prev_version,
        changed=changed,
        version_bumped=version_bumped,
        added_evaluators=add_eval,
        removed_evaluators=rem_eval,
        required_status_added=add_req,
        required_status_removed=rem_req,
        required_status_changed=chg_req,
        errors=errors,
    )


def _to_report(impacts: list[ProfileImpact], changed_files_count: int, base_ref: str | None) -> dict[str, Any]:
    errors: list[str] = []
    for impact in impacts:
        for err in impact.errors:
            errors.append(f"{impact.path}: {err}")
    return {
        "timestamp_utc": _utc_now(),
        "schema_version": "1.0",
        "gate": "phase6_eval_profile_impact",
        "base_ref": base_ref,
        "changed_files_count": changed_files_count,
        "profiles_checked": len(impacts),
        "valid": len(errors) == 0,
        "errors": errors,
        "impacts": [impact.__dict__ for impact in impacts],
    }


def _render_markdown(report: dict[str, Any]) -> str:
    lines = [
        "# Phase6 Eval Profile Impact Report",
        "",
        f"- Timestamp (UTC): `{report['timestamp_utc']}`",
        f"- Base Ref: `{report.get('base_ref')}`",
        f"- Changed Files: `{report['changed_files_count']}`",
        f"- Profiles Checked: `{report['profiles_checked']}`",
        f"- Valid: `{report['valid']}`",
        "",
    ]
    if report["errors"]:
        lines.append("## Errors")
        lines.append("")
        for err in report["errors"]:
            lines.append(f"- {err}")
        lines.append("")

    lines.append("## Profile Impacts")
    lines.append("")
    for impact in report["impacts"]:
        lines.append(f"- `{impact['path']}` -> `{impact['profile_name']}`")
        lines.append(
            f"  versions: previous={impact['version_previous']} current={impact['version_current']} bumped={impact['version_bumped']}"
        )
        lines.append(
            f"  evaluators: +{impact['added_evaluators']} -{impact['removed_evaluators']}"
        )
        lines.append(
            f"  required_status: +{impact['required_status_added']} -{impact['required_status_removed']} ~{impact['required_status_changed']}"
        )
    lines.append("")
    return "\n".join(lines)


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Validate eval profile versioning and generate change-impact report."
    )
    parser.add_argument("--profiles-dir", default="eval/profiles")
    parser.add_argument("--changed-files")
    parser.add_argument("--base-profiles-dir")
    parser.add_argument("--base-ref")
    parser.add_argument("--out-json", default="reports/phase6/eval_profile_impact_report.json")
    parser.add_argument("--out-md", default="reports/phase6/eval_profile_impact_report.md")
    parser.add_argument("--strict", action="store_true")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    profiles_dir = Path(args.profiles_dir)
    changed_files_path = Path(args.changed_files) if args.changed_files else None
    base_profiles_dir = Path(args.base_profiles_dir) if args.base_profiles_dir else None
    out_json = Path(args.out_json)
    out_md = Path(args.out_md)

    changed_profiles = _collect_changed_profiles(
        profiles_dir=profiles_dir,
        changed_files_path=changed_files_path,
    )

    impacts: list[ProfileImpact] = []
    for rel in changed_profiles:
        current_path = Path(rel)
        if not current_path.exists():
            continue
        current = _read_json(current_path)
        previous = _load_previous(
            rel_path=rel,
            base_profiles_dir=base_profiles_dir,
            base_ref=args.base_ref,
        )
        impacts.append(
            _analyze_profile(
                rel_path=rel,
                current=current,
                previous=previous,
                strict=args.strict,
            )
        )

    report = _to_report(
        impacts=impacts,
        changed_files_count=len(changed_profiles),
        base_ref=args.base_ref,
    )

    out_json.parent.mkdir(parents=True, exist_ok=True)
    out_md.parent.mkdir(parents=True, exist_ok=True)
    out_json.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    out_md.write_text(_render_markdown(report), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False))
    return 0 if report["valid"] else 10


if __name__ == "__main__":
    raise SystemExit(main())
