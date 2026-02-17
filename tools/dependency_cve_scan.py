from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path


def _run(*cmd: str) -> tuple[int, str, str]:
    p = subprocess.run(cmd, capture_output=True, text=True)
    return p.returncode, p.stdout.strip(), p.stderr.strip()


def main() -> int:
    parser = argparse.ArgumentParser(description="Dependency and CVE scan.")
    parser.add_argument("--json-out", default="output/autopilot/dependency_cve_scan.json")
    parser.add_argument("--md-out", default="output/autopilot/dependency_cve_scan.md")
    args = parser.parse_args()

    root = Path(__file__).resolve().parents[1]

    pip_check_rc, pip_check_out, pip_check_err = _run(sys.executable, "-m", "pip", "check")
    pip_list_rc, pip_list_out, pip_list_err = _run(sys.executable, "-m", "pip", "list", "--format", "json")
    packages = []
    if pip_list_rc == 0 and pip_list_out:
        try:
            packages = json.loads(pip_list_out)
        except Exception:
            packages = []

    status = "pass"
    findings = []

    audit_available = False
    audit_rc = 0
    vulns_total = 0
    audit_summary = "not_installed"
    rc, _, _ = _run(sys.executable, "-m", "pip", "show", "pip_audit")
    if rc == 0:
        audit_available = True
        audit_rc, audit_out, audit_err = _run(sys.executable, "-m", "pip_audit", "-f", "json")
        if audit_rc == 0 and audit_out:
            try:
                rows = json.loads(audit_out)
                for item in rows:
                    vulns_total += len(item.get("vulns", []))
                audit_summary = "ok"
            except Exception:
                audit_summary = "parse_error"
        else:
            combined = f"{audit_err} {audit_out}".strip().lower()
            if "known vulnerabilities" in combined:
                findings.append("cve_findings_detected")
                status = "fail"
            audit_summary = f"error:{audit_err or audit_out}"

    if pip_check_rc != 0:
        status = "fail"
        findings.append("pip_check_failed")
    if audit_available and vulns_total > 0:
        status = "fail"
        findings.append("cve_findings_detected")

    payload = {
        "status": status,
        "findings": findings,
        "pip_check": {
            "ok": pip_check_rc == 0,
            "stdout": pip_check_out,
            "stderr": pip_check_err,
        },
        "packages_count": len(packages),
        "pip_audit": {
            "available": audit_available,
            "summary": audit_summary,
            "vulns_total": vulns_total,
            "exit_code": audit_rc,
        },
    }

    j = root / args.json_out
    j.parent.mkdir(parents=True, exist_ok=True)
    j.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")

    md = root / args.md_out
    md.write_text(
        "\n".join(
            [
                "# Dependency CVE Scan",
                f"- status: {status}",
                f"- findings: {', '.join(findings) if findings else 'none'}",
                f"- packages_count: {len(packages)}",
                f"- pip_check_ok: {payload['pip_check']['ok']}",
                f"- pip_audit_available: {audit_available}",
                f"- pip_audit_vulns_total: {vulns_total}",
            ]
        ),
        encoding="utf-8",
    )
    print(json.dumps(payload, ensure_ascii=False))
    return 0 if status == "pass" else 1


if __name__ == "__main__":
    raise SystemExit(main())
