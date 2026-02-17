from __future__ import annotations

import argparse
import json
import re
import subprocess
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Rule:
    name: str
    pattern: re.Pattern[str]
    severity: str


RULES: tuple[Rule, ...] = (
    Rule("openai_key", re.compile(r"\bsk-(proj|admin)-[A-Za-z0-9_\-]{20,}\b"), "critical"),
    Rule("github_pat", re.compile(r"\bghp_[A-Za-z0-9]{20,}\b"), "critical"),
    Rule("google_api_key", re.compile(r"\bAIza[0-9A-Za-z_\-]{20,}\b"), "high"),
    Rule("google_oauth_secret", re.compile(r"\bGOCSPX-[0-9A-Za-z_\-]{10,}\b"), "high"),
    Rule("telegram_bot_token", re.compile(r"\b\d{8,10}:[A-Za-z0-9_\-]{30,}\b"), "high"),
    Rule("aws_access_key", re.compile(r"\bAKIA[0-9A-Z]{16}\b"), "high"),
    Rule("private_key_block", re.compile(r"-----BEGIN (RSA |EC |OPENSSH )?PRIVATE KEY-----"), "critical"),
)


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[1]


def _tracked_files(root: Path) -> list[Path]:
    proc = subprocess.run(
        ["git", "ls-files"],
        cwd=root,
        check=False,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    if proc.returncode != 0:
        return []
    out: list[Path] = []
    for line in proc.stdout.splitlines():
        p = (root / line.strip()).resolve()
        if p.is_file():
            out.append(p)
    return out


def _candidate_files(root: Path) -> list[Path]:
    explicit = [
        root / ".env",
        root / "docker-compose.yml",
        root / "docker-compose.mcp.yml",
        root / "output" / "autopilot" / "youtube_client.local.json",
        root / "output" / "autopilot" / "youtube_env.ps1",
    ]
    files = [p for p in explicit if p.exists() and p.is_file()]
    tracked = _tracked_files(root)
    return list(dict.fromkeys(files + tracked))


def _scan_file(path: Path) -> list[dict[str, object]]:
    try:
        text = path.read_text(encoding="utf-8", errors="ignore")
    except Exception:
        return []
    findings: list[dict[str, object]] = []
    for rule in RULES:
        count = len(rule.pattern.findall(text))
        if count <= 0:
            continue
        findings.append(
            {
                "rule": rule.name,
                "severity": rule.severity,
                "count": int(count),
            }
        )
    return findings


def _build_report(root: Path) -> dict[str, object]:
    file_findings: list[dict[str, object]] = []
    by_severity: dict[str, int] = {"critical": 0, "high": 0, "medium": 0, "low": 0}
    scanned = 0
    tracked_rel = {
        str(p.relative_to(root)).replace("\\", "/")
        for p in _tracked_files(root)
        if p.exists() and p.is_file() and root in p.parents
    }
    for p in _candidate_files(root):
        scanned += 1
        findings = _scan_file(p)
        if not findings:
            continue
        rel = str(p.relative_to(root)).replace("\\", "/")
        file_findings.append({"file": rel, "findings": findings})
        for f in findings:
            sev = str(f["severity"])
            by_severity[sev] = by_severity.get(sev, 0) + int(f["count"])
    # Hard guard: local secret store must never be tracked in git.
    if ".env.secrets.local" in tracked_rel:
        file_findings.append(
            {
                "file": ".env.secrets.local",
                "findings": [{"rule": "tracked_local_secret_store", "severity": "critical", "count": 1}],
            }
        )
        by_severity["critical"] = by_severity.get("critical", 0) + 1
    status = "pass" if not file_findings else "fail"
    actions = [
        "rotate_and_revoke_all_critical_keys_within_24h",
        "migrate_runtime_secrets_to_env_or_vault_only",
        "run_post_rotation_validation_and_reissue_tokens",
        "confirm_no_secret_files_exist_in_repo_root_or_output",
    ]
    return {
        "status": status,
        "files_scanned": scanned,
        "files_with_findings": len(file_findings),
        "severity_counts": by_severity,
        "findings": file_findings,
        "actions": actions,
    }


def _write_md(path: Path, report: dict[str, object]) -> None:
    lines = [
        "# Secret Incident Scan",
        "",
        f"- status: {report.get('status', 'unknown')}",
        f"- files_scanned: {report.get('files_scanned', 0)}",
        f"- files_with_findings: {report.get('files_with_findings', 0)}",
        f"- severity_counts: {json.dumps(report.get('severity_counts', {}), ensure_ascii=False)}",
        "",
        "## Findings",
    ]
    for item in report.get("findings", []):
        file_path = str(item.get("file", "unknown"))
        lines.append(f"- {file_path}")
        for f in item.get("findings", []):
            lines.append(f"  - rule={f.get('rule')} severity={f.get('severity')} count={f.get('count')}")
    lines.extend(["", "## Actions"])
    for a in report.get("actions", []):
        lines.append(f"- {a}")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="Scan repository and local runtime files for exposed secrets.")
    parser.add_argument("--json-out", default="output/audit/secret_incident_scan.json")
    parser.add_argument("--md-out", default="output/audit/secret_incident_scan.md")
    args = parser.parse_args()

    root = _repo_root()
    report = _build_report(root)

    json_path = root / args.json_out
    md_path = root / args.md_out
    json_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    _write_md(md_path, report)
    print(json.dumps(report, ensure_ascii=False))
    return 0 if report.get("status") == "pass" else 2


if __name__ == "__main__":
    raise SystemExit(main())
