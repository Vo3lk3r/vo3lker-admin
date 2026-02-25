from __future__ import annotations

import argparse
import datetime as dt
import fnmatch
import json
import sys
from pathlib import Path
from typing import Any

DOC_EXTENSIONS = {".md", ".txt", ".rst", ".adoc"}


def _read_policy(policy_path: Path) -> dict[str, Any]:
    try:
        import yaml  # type: ignore
    except Exception as exc:  # pragma: no cover
        raise RuntimeError("PyYAML is required to read policies/publish_policy.yml.") from exc

    data = yaml.safe_load(policy_path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError("Invalid policy format: root must be a mapping.")
    return data


def _to_posix_rel(root: Path, path: Path) -> str:
    return path.relative_to(root).as_posix()


def _matches(path_rel: str, pattern: str) -> bool:
    candidates = {path_rel, f"/{path_rel}", path_rel.lstrip("./"), Path(path_rel).name}
    return any(fnmatch.fnmatchcase(c, pattern) for c in candidates)


def _select_files(root: Path) -> list[Path]:
    files: list[Path] = []
    for p in root.rglob("*"):
        if p.is_file() and ".git" not in p.parts:
            files.append(p)
    return files


def _compile_rules(policy: dict[str, Any], key: str) -> list[dict[str, str]]:
    items = policy.get(key, [])
    if not isinstance(items, list):
        return []
    out: list[dict[str, str]] = []
    for item in items:
        if isinstance(item, dict) and "pattern" in item:
            out.append(
                {
                    "pattern": str(item.get("pattern", "")),
                    "reason": str(item.get("reason", "")),
                }
            )
    return out


def _first_matching_rule(path_rel: str, rules: list[dict[str, str]]) -> dict[str, str] | None:
    for rule in rules:
        if _matches(path_rel, rule["pattern"]):
            return rule
    return None


def _publish_set(root: Path, allow_rules: list[dict[str, str]]) -> list[Path]:
    include_docs_public = any(r["pattern"] == "docs/public/**" for r in allow_rules)
    bases = [root / "exports" / "public"]
    if include_docs_public:
        bases.append(root / "docs" / "public")

    out: list[Path] = []
    for base in bases:
        if not base.exists():
            continue
        for p in base.rglob("*"):
            if p.is_file():
                out.append(p)
    return sorted(set(out))


def run_guard(repo_root: Path) -> int:
    policy_path = repo_root / "policies" / "publish_policy.yml"
    reports_dir = repo_root / "reports" / "publish_guard"
    reports_dir.mkdir(parents=True, exist_ok=True)

    inventory_path = reports_dir / "PUBLISH_INVENTORY.txt"
    blocked_docs_path = reports_dir / "BLOCKED_DOCS.md"
    context_path = reports_dir / "CONTEXT_USED.json"

    if not policy_path.exists():
        raise FileNotFoundError(f"Missing policy file: {policy_path}")

    policy = _read_policy(policy_path)
    deny_rules = _compile_rules(policy, "deny")
    deny_exceptions = _compile_rules(policy, "deny_exceptions")
    allow_rules = _compile_rules(policy, "allow_publish")

    publish_files = _publish_set(repo_root, allow_rules)
    all_files = _select_files(repo_root)

    violations: list[str] = []
    inventory_lines = [
        "# Publish Inventory",
        f"generated_at={dt.datetime.now().isoformat(timespec='seconds')}",
        f"repo={repo_root}",
        f"policy={policy_path}",
        "",
        "## Publish Set",
    ]

    for f in publish_files:
        rel = _to_posix_rel(repo_root, f)
        deny_match = _first_matching_rule(rel, deny_rules)
        deny_exc = _first_matching_rule(rel, deny_exceptions)
        allow_match = _first_matching_rule(rel, allow_rules)
        status = "PASS"
        reasons: list[str] = []

        if deny_match and not deny_exc:
            status = "BLOCK"
            reasons.append(f"deny:{deny_match['pattern']} ({deny_match['reason']})")
            violations.append(f"{rel} blocked by deny rule {deny_match['pattern']}")
        if not allow_match:
            status = "BLOCK"
            reasons.append("allow:none")
            violations.append(f"{rel} not covered by allow_publish rules")

        reason_str = "; ".join(reasons) if reasons else "allow"
        inventory_lines.append(f"- [{status}] {rel} :: {reason_str}")

    if not publish_files:
        inventory_lines.append("- [INFO] publish set is empty")

    inventory_path.write_text("\n".join(inventory_lines) + "\n", encoding="utf-8")

    blocked_stubs = [
        "# Blocked Docs Stubs",
        "Generated stubs for docs blocked from publishing. Content intentionally omitted.",
        "",
    ]
    blocked_count = 0

    publish_rel = {_to_posix_rel(repo_root, p) for p in publish_files}
    for f in all_files:
        rel = _to_posix_rel(repo_root, f)
        if rel in publish_rel:
            continue
        if f.suffix.lower() not in DOC_EXTENSIONS:
            continue

        deny_match = _first_matching_rule(rel, deny_rules)
        deny_exc = _first_matching_rule(rel, deny_exceptions)
        allow_match = _first_matching_rule(rel, allow_rules)

        reason = "outside_publish_allowlist"
        if deny_match and not deny_exc:
            reason = f"denied:{deny_match['pattern']}"
        elif allow_match:
            # allowed file outside current publish set roots is still blocked for publish set
            reason = f"outside_publish_set:{allow_match['pattern']}"

        blocked_count += 1
        blocked_stubs.extend(
            [
                f"## {rel}",
                "- status: blocked",
                f"- reason: {reason}",
                "- stub: This document is intentionally excluded from publish scope.",
                "",
            ]
        )

    blocked_docs_path.write_text("\n".join(blocked_stubs), encoding="utf-8")

    context = {
        "generated_at": dt.datetime.now().isoformat(timespec="seconds"),
        "repo": str(repo_root),
        "policy_file": str(policy_path.relative_to(repo_root).as_posix()),
        "publish_set_count": len(publish_files),
        "violations_count": len(violations),
        "blocked_docs_stub_count": blocked_count,
        "inventory_file": str(inventory_path.relative_to(repo_root).as_posix()),
        "blocked_docs_file": str(blocked_docs_path.relative_to(repo_root).as_posix()),
        "violations": violations,
    }
    context_path.write_text(json.dumps(context, indent=2), encoding="utf-8")

    if violations:
        print("PUBLISH_GUARD: FAIL")
        for v in violations:
            print(f"- {v}")
        return 1

    print("PUBLISH_GUARD: PASS")
    print(f"- inventory: {inventory_path}")
    print(f"- blocked docs stubs: {blocked_docs_path}")
    print(f"- context: {context_path}")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Publish allowlist guard")
    parser.add_argument("--repo", required=True, help="Absolute repo root path")
    args = parser.parse_args()
    return run_guard(Path(args.repo).resolve())


if __name__ == "__main__":
    sys.exit(main())
