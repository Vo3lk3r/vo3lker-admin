from __future__ import annotations

import json
import time
from pathlib import Path

PACK_ROOT = Path(__file__).resolve().parents[1]
REPORT_DIR = PACK_ROOT / "reports" / "weekly"
REPORT_DIR.mkdir(parents=True, exist_ok=True)
DAILY_DIR = PACK_ROOT / "reports" / "daily"
STATE = PACK_ROOT / "state" / "supervisor_state.json"


def read_json(p: Path):
    try:
        return json.loads(p.read_text(encoding="utf-8", errors="ignore"))
    except Exception:
        return None


def build_md():
    date = time.strftime("%Y-%m-%d")
    daily_files = sorted(DAILY_DIR.glob("DAILY_TOP1_*.json"))
    last_daily = read_json(daily_files[-1]) if daily_files else None
    state = read_json(STATE) if STATE.exists() else None
    lines = [
        f"# WEEKLY REPORT — {date}",
        "",
        "## Summary",
        "- Fokus: Monetarisierung → Skalierung → Expansion → Verbreitung",
        "",
        "## Top-1 Daily (letzter Stand)",
    ]
    if last_daily:
        top = last_daily.get("top1", {})
        lines += [
            f"- Score: {last_daily.get('top1_score')}",
            f"- Titel: {top.get('title')}",
            f"- Next Action: {top.get('next_action')}",
        ]
    else:
        lines.append("- (kein Daily Top-1 gefunden)")
    lines += ["", "## Supervisor Status"]
    if state:
        agents = state.get("agents", {})
        running = sum(1 for a in agents.values() if a.get("status") == "running")
        blocked = sum(1 for a in agents.values() if a.get("status") == "blocked")
        crashed = sum(1 for a in agents.values() if a.get("status") == "crashed")
        lines += [
            f"- Updated: {state.get('updated_at')}",
            f"- Running: {running} | Blocked: {blocked} | Crashed: {crashed}",
        ]
    else:
        lines.append("- (kein Supervisor State vorhanden)")
    lines += [
        "",
        "## Next Week Focus (Template)",
        "- Fokus-1 (Revenue):",
        "- Fokus-2 (Traffic):",
        "- Fokus-3 (Scale):",
        "",
        "## Risks & Checks",
        "- Gate C nur mit Freigabe",
        "- Not-Aus: AUTOPILOT_OFF",
    ]
    return "\n".join(lines)


def try_pdf(md_text: str, out_pdf: Path):
    try:
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.units import mm
        from reportlab.pdfgen import canvas
    except Exception:
        return False
    c = canvas.Canvas(str(out_pdf), pagesize=A4)
    w, h = A4
    x = 18 * mm
    y = h - 20 * mm
    lh = 5 * mm
    c.setFont("Helvetica", 10)
    for line in md_text.splitlines():
        if y < 20 * mm:
            c.showPage()
            c.setFont("Helvetica", 10)
            y = h - 20 * mm
        c.drawString(x, y, line[:120])
        y -= lh
    c.save()
    return True


def main():
    date = time.strftime("%Y-%m-%d")
    md = build_md()
    out_md = REPORT_DIR / f"WEEKLY_REPORT_{date}.md"
    out_md.write_text(md, encoding="utf-8")
    out_pdf = REPORT_DIR / f"WEEKLY_REPORT_{date}.pdf"
    pdf_ok = try_pdf(md, out_pdf)
    print("Wrote:", out_md)
    print("PDF:", "OK" if pdf_ok else "skipped (install reportlab to enable)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
