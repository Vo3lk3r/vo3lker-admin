#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import subprocess
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any


REGISTRY_REL = "eval/profiles/phase16_lifecycle_registry.json"


@dataclass
class Finding:
    code: str
    message: str
    severity: str = "error"


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def _json_from_git(base_ref: str, rel_path: str) -> dict[str, Any] | None:
    proc = subprocess.run(
        ["git", "show", f"{base_ref}:{rel_path.replace('\\', '/')}"],
        capture_output=True,
        text=True,
        check=False,
        encoding="utf-8",
    )
    if proc.returncode != 0:
        return None
    return json.loads(proc.stdout)


def _load_previous_json(rel_path: str, base_ref: str | None) -> dict[str, Any] | None:
    if base_ref:
        return _json_from_git(base_ref, rel_path)
    return None


def _collect_changed(changed_files_path: Path | None, profiles_dir: Path) -> list[str]:
    if changed_files_path and changed_files_path.exists():
        changed: list[str] = []
        for raw in changed_files_path.read_text(encoding="utf-8").splitlines():
            rel = raw.strip().replace("\\", "/")
            if rel.startswith("eval/profiles/") and rel.endswith(".json"):
                changed.append(rel)
            if rel.startswith("config/") and rel.endswith(".json"):
                changed.append(rel)
        return sorted(set(changed))
    return sorted(str(p).replace("\\", "/") for p in profiles_dir.glob("*.json"))


def _decision_id_ok(value: Any) -> bool:
    return isinstance(value, str) and value.startswith("DEC-") and len(value) >= 14


def _as_map_by_name(items: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    out: dict[str, dict[str, Any]] = {}
    for item in items:
        name = str(item.get("name", "")).strip()
        if name:
            out[name] = item
    return out


def _parse_date(value: Any) -> date | None:
    if not isinstance(value, str):
        return None
    try:
        return date.fromisoformat(value.strip())
    except ValueError:
        return None


def evaluate(
    *,
    policy: dict[str, Any],
    registry_current: dict[str, Any],
    registry_previous: dict[str, Any] | None,
    changed_paths: list[str],
    today: date,
    existing_profiles: set[str],
) -> dict[str, Any]:
    findings: list[Finding] = []
    allowed_states = set(policy.get("allowed_states", ["experimental", "stable", "deprecated", "archived"]))
    max_sunset_window_days = int(policy.get("max_sunset_window_days", 120))
    archive_grace_days = int(policy.get("archive_grace_days", 30))
    require_registry_update = bool(policy.get("require_registry_update_on_profile_change", True))
    require_promotion_decision = bool(policy.get("require_decision_id_for_promotions", True))
    require_deprecation_decision = bool(policy.get("require_decision_id_for_deprecations", True))
    require_archive_decision = bool(policy.get("require_decision_id_for_archives", True))
    require_archive_reason = bool(policy.get("require_archive_reason", True))
    require_archive_after_sunset = bool(policy.get("require_archive_after_sunset", True))

    require_exit_candidates = bool(policy.get("require_exit_candidates", True))
    require_exit_candidate_owner = bool(policy.get("require_exit_candidate_owner", True))
    require_exit_candidate_evidence = bool(policy.get("require_exit_candidate_evidence", True))
    require_ready_decision = bool(policy.get("require_decision_id_for_ready_exit_candidates", True))
    exit_allowed_states = set(policy.get("exit_candidate_allowed_states", ["stable"]))
    exit_allowed_readiness = set(policy.get("exit_candidate_allowed_readiness", ["ready", "monitor", "blocked"]))

    profile_changes = [p for p in changed_paths if p.startswith("eval/profiles/") and p != REGISTRY_REL]
    registry_changed = REGISTRY_REL in changed_paths
    if profile_changes and require_registry_update and not registry_changed:
        findings.append(
            Finding(
                code="registry_not_updated",
                message="profile changes detected without phase16 lifecycle registry update",
            )
        )

    active_current = _as_map_by_name([x for x in registry_current.get("active_profiles", []) if isinstance(x, dict)])
    deprecations_current = [x for x in registry_current.get("deprecations", []) if isinstance(x, dict)]
    promotions_current = [x for x in registry_current.get("promotions", []) if isinstance(x, dict)]
    archives_current = [x for x in registry_current.get("archives", []) if isinstance(x, dict)]

    promotions_prev = [x for x in (registry_previous or {}).get("promotions", []) if isinstance(x, dict)]
    deprecations_prev = [x for x in (registry_previous or {}).get("deprecations", []) if isinstance(x, dict)]
    archives_prev = [x for x in (registry_previous or {}).get("archives", []) if isinstance(x, dict)]

    prev_prom_set = {(str(x.get("name", "")), str(x.get("date", "")), str(x.get("to", ""))) for x in promotions_prev}
    prev_dep_set = {(str(x.get("name", "")), str(x.get("sunset_date", ""))) for x in deprecations_prev}
    prev_arc_set = {(str(x.get("name", "")), str(x.get("archived_on", ""))) for x in archives_prev}

    for name, item in active_current.items():
        state = str(item.get("state", "")).strip().lower()
        if state not in allowed_states:
            findings.append(Finding(code="invalid_state", message=f"active profile {name} uses invalid state '{state}'"))

    for rel in profile_changes:
        profile_name = Path(rel).stem
        exists_now = rel in existing_profiles
        if exists_now:
            if profile_name not in active_current:
                findings.append(
                    Finding(
                        code="missing_active_profile_entry",
                        message=f"profile '{profile_name}' exists but is missing in active_profiles",
                    )
                )
        else:
            dep_ok = any(str(x.get("name", "")).strip() == profile_name for x in deprecations_current)
            arc_ok = any(str(x.get("name", "")).strip() == profile_name for x in archives_current)
            if not dep_ok and not arc_ok:
                findings.append(
                    Finding(
                        code="missing_deprecation_or_archive_entry",
                        message=f"profile '{profile_name}' removed without deprecation/archive entry",
                    )
                )

    for item in promotions_current:
        key = (str(item.get("name", "")), str(item.get("date", "")), str(item.get("to", "")))
        if key in prev_prom_set:
            continue
        name = str(item.get("name", "")).strip()
        to_state = str(item.get("to", "")).strip().lower()
        if to_state != "stable":
            findings.append(Finding(code="invalid_promotion_target", message=f"promotion for {name} must target stable"))
        if require_promotion_decision and not _decision_id_ok(item.get("decision_id")):
            findings.append(
                Finding(code="missing_promotion_decision_id", message=f"promotion for {name} requires valid decision_id")
            )

    archived_names: set[str] = set()
    for item in archives_current:
        key = (str(item.get("name", "")), str(item.get("archived_on", "")))
        if key in prev_arc_set:
            archived_names.add(str(item.get("name", "")).strip())
            continue
        name = str(item.get("name", "")).strip()
        archived_on = _parse_date(item.get("archived_on"))
        sunset_on = _parse_date(item.get("sunset_date"))
        archived_names.add(name)
        if archived_on is None:
            findings.append(Finding(code="invalid_archived_on", message=f"archive for {name} has invalid archived_on"))
            continue
        if sunset_on is not None:
            if archived_on < sunset_on:
                findings.append(Finding(code="archive_before_sunset", message=f"archive for {name} is before sunset_date"))
            if archived_on > sunset_on + timedelta(days=archive_grace_days):
                findings.append(Finding(code="archive_after_grace", message=f"archive for {name} exceeds archive grace window"))
        if require_archive_reason and not str(item.get("reason", "")).strip():
            findings.append(Finding(code="missing_archive_reason", message=f"archive for {name} requires reason"))
        if require_archive_decision and not _decision_id_ok(item.get("decision_id")):
            findings.append(Finding(code="missing_archive_decision_id", message=f"archive for {name} requires valid decision_id"))

    for item in deprecations_current:
        key = (str(item.get("name", "")), str(item.get("sunset_date", "")))
        if key not in prev_dep_set:
            name = str(item.get("name", "")).strip()
            replacement = str(item.get("replacement", "")).strip()
            if not replacement:
                findings.append(Finding(code="missing_replacement", message=f"deprecation for {name} requires replacement"))
            sunset_raw = str(item.get("sunset_date", "")).strip()
            sunset = _parse_date(sunset_raw)
            if sunset is None:
                findings.append(Finding(code="invalid_sunset_date", message=f"deprecation for {name} has invalid sunset_date"))
            else:
                delta = (sunset - today).days
                if delta < 0 or delta > max_sunset_window_days:
                    findings.append(
                        Finding(
                            code="invalid_sunset_window",
                            message=f"deprecation for {name} has sunset outside allowed window ({delta} days)",
                        )
                    )
            if require_deprecation_decision and not _decision_id_ok(item.get("decision_id")):
                findings.append(
                    Finding(code="missing_deprecation_decision_id", message=f"deprecation for {name} requires valid decision_id")
                )

        if require_archive_after_sunset:
            name = str(item.get("name", "")).strip()
            sunset = _parse_date(item.get("sunset_date"))
            if sunset and (today - sunset).days > archive_grace_days and name not in archived_names:
                findings.append(
                    Finding(
                        code="missing_archive_for_sunset",
                        message=f"deprecated profile {name} exceeded sunset+grace without archive entry",
                    )
                )

    exit_candidates = [x for x in active_current.values() if bool(x.get("exit_candidate"))]
    if require_exit_candidates and not exit_candidates:
        findings.append(Finding(code="missing_exit_candidates", message="phase16 lifecycle registry requires at least one exit candidate"))

    for item in exit_candidates:
        name = str(item.get("name", "")).strip()
        state = str(item.get("state", "")).strip().lower()
        if state not in exit_allowed_states:
            findings.append(
                Finding(
                    code="invalid_exit_candidate_state",
                    message=f"exit candidate {name} uses disallowed state '{state}'",
                )
            )
        readiness = str(item.get("exit_readiness", "")).strip().lower()
        if readiness not in exit_allowed_readiness:
            findings.append(
                Finding(
                    code="invalid_exit_candidate_readiness",
                    message=f"exit candidate {name} uses invalid exit_readiness '{readiness}'",
                )
            )
        if require_exit_candidate_owner and not str(item.get("exit_owner", "")).strip():
            findings.append(Finding(code="missing_exit_candidate_owner", message=f"exit candidate {name} requires exit_owner"))
        if require_exit_candidate_evidence and not str(item.get("exit_evidence_path", "")).strip():
            findings.append(
                Finding(code="missing_exit_candidate_evidence", message=f"exit candidate {name} requires exit_evidence_path")
            )
        if require_ready_decision and readiness == "ready" and not _decision_id_ok(item.get("exit_decision_id")):
            findings.append(
                Finding(
                    code="missing_ready_exit_decision_id",
                    message=f"ready exit candidate {name} requires valid exit_decision_id",
                )
            )

    error_count = sum(1 for f in findings if f.severity == "error")
    warn_count = sum(1 for f in findings if f.severity != "error")
    return {
        "valid": error_count == 0,
        "error_count": error_count,
        "warn_count": warn_count,
        "findings": [f.__dict__ for f in findings],
        "stats": {
            "changed_paths": len(changed_paths),
            "profile_changes": len(profile_changes),
            "registry_changed": registry_changed,
            "active_profiles_count": len(active_current),
            "exit_candidates_count": len(exit_candidates),
            "deprecations_count": len(deprecations_current),
            "promotions_count": len(promotions_current),
            "archives_count": len(archives_current),
        },
    }


def _render_md(report: dict[str, Any]) -> str:
    lines = [
        "# phase16 Eval Profile Lifecycle Gate Report",
        "",
        f"- Timestamp (UTC): `{report['timestamp_utc']}`",
        f"- Today: `{report['today']}`",
        f"- Gate: `{report['gate']}`",
        f"- Valid: `{report['valid']}`",
        f"- Errors: `{report['error_count']}`",
        f"- Warnings: `{report['warn_count']}`",
        "",
        "## Stats",
        "",
        f"- Changed paths: `{report['stats']['changed_paths']}`",
        f"- Profile changes: `{report['stats']['profile_changes']}`",
        f"- Registry changed: `{report['stats']['registry_changed']}`",
        f"- Active profiles: `{report['stats']['active_profiles_count']}`",
        f"- Exit candidates: `{report['stats']['exit_candidates_count']}`",
        f"- Promotions: `{report['stats']['promotions_count']}`",
        f"- Deprecations: `{report['stats']['deprecations_count']}`",
        f"- Archives: `{report['stats']['archives_count']}`",
        "",
        "## Findings",
        "",
    ]
    if not report["findings"]:
        lines.append("- none")
    else:
        for f in report["findings"]:
            lines.append(f"- [{f['severity']}] `{f['code']}`: {f['message']}")
    lines.append("")
    return "\n".join(lines)


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Validate eval profile lifecycle policy for Phase 16 including exit-candidate requirements.")
    p.add_argument("--profiles-dir", default="eval/profiles")
    p.add_argument("--registry-path", default=REGISTRY_REL)
    p.add_argument("--policy-path", default="config/phase16_eval_profile_lifecycle_policy.json")
    p.add_argument("--changed-files")
    p.add_argument("--base-ref")
    p.add_argument("--today", default=date.today().isoformat())
    p.add_argument("--out-json", default="reports/phase16/eval_profile_lifecycle_latest.json")
    p.add_argument("--out-md", default="reports/phase16/eval_profile_lifecycle_latest.md")
    p.add_argument("--strict", action="store_true", help="Exit 10 when report is invalid.")
    return p.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    try:
        today = date.fromisoformat(args.today)
    except ValueError:
        print(json.dumps({"error": "invalid_today"}))
        return 2

    profiles_dir = Path(args.profiles_dir)
    changed_files_path = Path(args.changed_files) if args.changed_files else None
    changed_paths = _collect_changed(changed_files_path, profiles_dir)
    existing_profiles = {
        str(p).replace("\\", "/")
        for p in profiles_dir.glob("*.json")
        if str(p).replace("\\", "/") != args.registry_path
    }

    policy = _read_json(Path(args.policy_path))
    registry_current = _read_json(Path(args.registry_path))
    registry_previous = _load_previous_json(args.registry_path, args.base_ref)

    eval_result = evaluate(
        policy=policy,
        registry_current=registry_current,
        registry_previous=registry_previous,
        changed_paths=changed_paths,
        today=today,
        existing_profiles=existing_profiles,
    )

    report = {
        "timestamp_utc": _utc_now(),
        "schema_version": "1.0",
        "gate": "phase16_eval_profile_lifecycle",
        "today": today.isoformat(),
        **eval_result,
    }

    out_json = Path(args.out_json)
    out_md = Path(args.out_md)
    out_json.parent.mkdir(parents=True, exist_ok=True)
    out_md.parent.mkdir(parents=True, exist_ok=True)
    out_json.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    out_md.write_text(_render_md(report), encoding="utf-8")

    print(json.dumps({"valid": report["valid"], "error_count": report["error_count"], "warn_count": report["warn_count"]}))
    if args.strict and not report["valid"]:
        return 10
    return 0


if __name__ == "__main__":
    raise SystemExit(main())








