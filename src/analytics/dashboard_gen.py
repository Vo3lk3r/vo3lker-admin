import json
from datetime import datetime
from pathlib import Path

import pandas as pd
import yaml


def generate_dashboard():
    root = Path(__file__).parent.parent.parent
    revenue_file = root / "registers" / "revenue_log.csv"
    audit_file = root / "registers" / "audit_log.csv"
    benchmarks_file = root / "docs" / "metrics" / "benchmarks.yml"
    output_file = root / "REPORTS" / "SYSTEM_DASHBOARD.md"

    # Ensure REPORTS directory exists
    output_file.parent.mkdir(exist_ok=True)

    # 1. Revenue Analytics
    try:
        rev_df = pd.read_csv(revenue_file)
        amount_col = "Amount" if "Amount" in rev_df.columns else None
        currency_col = "Currency" if "Currency" in rev_df.columns else None
        total_rev = float(rev_df[amount_col].sum()) if amount_col else 0.0
        rev_by_currency = (
            rev_df.groupby(currency_col)[amount_col].sum().to_dict() if amount_col and currency_col else {}
        )
        recent_rev = rev_df.tail(3).to_dict("records")
    except Exception:
        total_rev = 0.0
        rev_by_currency = {}
        recent_rev = []

    # 2. Audit & Compliance
    try:
        audit_df = pd.read_csv(audit_file)
        total_events = len(audit_df)
        recent_audits = audit_df.tail(10)
        if "result" in audit_df.columns and total_events > 0:
            success_rate = float((audit_df["result"] == "SUCCESS").mean() * 100)
        else:
            success_rate = 0.0

        # Health Status calculation
        if "result" in recent_audits.columns and len(recent_audits) > 0:
            recent_success_rate = float((recent_audits["result"] == "SUCCESS").mean() * 100)
        else:
            recent_success_rate = 0.0
        if recent_success_rate == 100:
            health_status = "🟢 OPERATIONAL"
        elif recent_success_rate > 80:
            health_status = "🟡 DEGRADED"
        else:
            health_status = "🔴 CRITICAL"
    except Exception:
        total_events = 0
        success_rate = 0
        health_status = "⚪ UNKNOWN"
        recent_audits = pd.DataFrame()

    # 2.1 Compliance Level (Dynamic)
    manifest_file = root / "docs" / "evidence" / "manifest.json"
    compliance_level = "G0 (Initial)"
    evidence_count = 0
    try:
        if manifest_file.exists():
            with open(manifest_file, encoding="utf-8") as f:
                manifest = json.load(f)
                if isinstance(manifest, list):
                    evidence_count = len(manifest)
                elif isinstance(manifest, dict):
                    evidence_count = len(manifest.get("artifacts", []))

                if evidence_count > 30:
                    compliance_level = "G6 (Verified)"
                elif evidence_count > 20:
                    compliance_level = "G5 (Audited)"
                elif evidence_count > 10:
                    compliance_level = "G4 (Documented)"
        else:
            print(f"Warning: Manifest file not found at {manifest_file}")
    except Exception as e:
        print(f"Error reading manifest: {e}")

    # 3. System Benchmarks
    integrity = "N/A"
    p95_latency = "N/A"
    try:
        with open(benchmarks_file) as f:
            benchmarks_data = yaml.safe_load(f)

        if benchmarks_data and "benchmarks" in benchmarks_data:
            for b in benchmarks_data["benchmarks"]:
                if b.get("metric_name") == "System-Integrity":
                    integrity = b.get("value", "N/A")
                elif b.get("workflow_name") == "MasterTestSuite_FullRun":
                    p95_latency = b.get("p95", "N/A")
    except Exception as e:
        integrity = f"Error: {e}"
        p95_latency = f"Error: {e}"

    # 3.1 Strategic Roadmap Progress
    roadmap_file = root / "docs" / "ROADMAP_V2.md"
    roadmap_md = ""
    if roadmap_file.exists():
        try:
            with open(roadmap_file, encoding="utf-8") as f:
                lines = f.readlines()
                total_tasks = 0
                completed_tasks = 0
                for line in lines:
                    if "- [ ]" in line or "- [x]" in line:
                        total_tasks += 1
                        if "- [x]" in line:
                            completed_tasks += 1

                progress = (completed_tasks / total_tasks * 100) if total_tasks > 0 else 0
                roadmap_md = "\n## 🗺️ Strategische Roadmap (V2.0)\n"
                roadmap_md += f"- **Gesamtfortschritt:** {progress:.1f}% ({completed_tasks}/{total_tasks} Aufgaben abgeschlossen)\n"
                roadmap_md += "- [Roadmap öffnen](../docs/ROADMAP_V2.md)\n"
        except Exception:
            pass

    # 4. Available Workflows
    workflow_dir = root / "src" / "orchestration" / "workflows"
    workflows_list = []
    if workflow_dir.exists():
        for wf_file in workflow_dir.glob("*.json"):
            try:
                with open(wf_file, encoding="utf-8") as f:
                    wf_data = json.load(f)
                    if not isinstance(wf_data, dict):
                        wf_data = {}
                    steps = wf_data.get("steps", [])
                    if not isinstance(steps, list):
                        steps = []
                    workflows_list.append(
                        {
                            "name": wf_data.get("name", wf_file.stem),
                            "id": wf_file.stem,
                            "steps": len(steps),
                        }
                    )
            except Exception:
                pass

    # Generate Markdown
    formatted_rev_breakdown = ", ".join([f"{curr}: {amt:,.2f}" for curr, amt in rev_by_currency.items()])
    recent_rev_lines = []
    for r in recent_rev:
        if not isinstance(r, dict):
            continue
        date = r.get("Date", "N/A")
        amount = r.get("Amount", "N/A")
        currency = r.get("Currency", "N/A")
        record_id = r.get("ID", "N/A")
        record_type = r.get("Type", "N/A")
        recent_rev_lines.append(f"- {date}: {amount} {currency} (ID: {record_id}, Type: {record_type})")
    recent_rev_md = "\n".join(recent_rev_lines)

    wf_md = ""
    if workflows_list:
        wf_md = "\n## 🔄 Workflows\n| Workflow | ID | Steps |\n| :--- | :--- | :--- |\n"
        for wf in workflows_list:
            wf_md += f"| {wf['name']} | `{wf['id']}` | {wf['steps']} |\n"

    md = f"""# VO3LK3R System Dashboard
Generated: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}
Status: {health_status}

## 💰 Financials
- **Total Revenue:** {total_rev:,.2f} (Combined)
- **Breakdown:** {formatted_rev_breakdown if formatted_rev_breakdown else "N/A"}

### 🕒 Recent Transactions
{recent_rev_md if recent_rev_md else "No recent transactions."}

{roadmap_md}

{wf_md}

## 🛡️ Governance & Compliance
- **Total Audit Events:** {total_events}
- **Operation Success Rate:** {success_rate:.2f}%
- **Compliance Level:** {compliance_level} ({evidence_count} Artefakte)

## ⚡ Performance (Benchmarks)
- **System Integrity:** {integrity}
- **P95 Latency (Workflow):** {p95_latency}

## 📂 Related Reports
- [System Status Overview](../SYSTEM_STATUS_OVERVIEW.md)
- [Full System Report](../SYSTEM_REPORT.md)
- [Evidence Index](../docs/evidence/EVIDENCE_INDEX.md)
- [System Gap Analysis](./GAP_ANALYSIS.md)

## ⚠️ System Gaps (Critical)
- **Email Provider:** Not connected
- **Audit Ledger:** Simulated (Local state only)

## 📈 Recent Activity (Last 5)
| Timestamp | Action | Status |
| :--- | :--- | :--- |
"""
    if not recent_audits.empty:
        for _, row in recent_audits.tail(5).iloc[::-1].iterrows():
            when = row.get("when", "N/A")
            what = row.get("what", "N/A")
            result = row.get("result", "N/A")
            md += f"| {when} | {what} | {result} |\n"

    with open(output_file, "w", encoding="utf-8") as f:
        f.write(md)

    # 4. Update SYSTEM_STATUS_OVERVIEW.md timestamp
    status_file = root / "SYSTEM_STATUS_OVERVIEW.md"
    if status_file.exists():
        try:
            with open(status_file, encoding="utf-8") as f:
                lines = f.readlines()

            with open(status_file, "w", encoding="utf-8") as f:
                for line in lines:
                    if line.startswith("**Letzte Aktualisierung:**"):
                        f.write(
                            f"**Letzte Aktualisierung:** {datetime.now().strftime('%Y-%m-%d %H:%M')} UTC (via Dashboard-Gen)\n"
                        )
                    else:
                        f.write(line)
        except Exception as e:
            print(f"Error updating status overview: {e}")

    print(f"Dashboard generated at: {output_file}")


if __name__ == "__main__":
    generate_dashboard()
