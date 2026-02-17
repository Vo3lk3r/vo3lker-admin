from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

PACK_ROOT = Path(__file__).resolve().parents[1]
REPORTS_DAILY = PACK_ROOT / "reports" / "daily"
REPORTS_WEEKLY = PACK_ROOT / "reports" / "weekly"
STATE = PACK_ROOT / "state" / "supervisor_state.json"
CANDIDATES = PACK_ROOT / "data" / "candidates.json"

OUT_DIR = PACK_ROOT / "reports" / "reflection"
OUT_DIR.mkdir(parents=True, exist_ok=True)


def read_text(p: Path) -> str:
    try:
        return p.read_text(encoding="utf-8", errors="ignore")
    except Exception:
        return ""


def read_json(p: Path):
    try:
        return json.loads(read_text(p)) if p.exists() else None
    except Exception:
        return None


def newest(pattern: str, folder: Path) -> Path | None:
    files = sorted(folder.glob(pattern))
    return files[-1] if files else None


def summarize_state(state: dict | None) -> dict:
    if not state:
        return {"available": False}
    agents = state.get("agents", {})
    counts = {"running": 0, "blocked": 0, "crashed": 0, "stopped": 0, "other": 0}
    for a in agents.values():
        s = a.get("status", "other")
        counts[s] = counts.get(s, 0) + 1
    return {"available": True, "updated_at": state.get("updated_at"), "counts": counts}


def detect_redflags(text: str) -> list[str]:
    flags = []
    keywords = [
        "delete",
        "remove",
        "wipe",
        "format",
        "purge",
        "cleanup",
        "deploy",
        "publish",
        "token",
        "key",
        "password",
    ]
    low = text.lower()
    for k in keywords:
        if k in low:
            flags.append(k)
    return sorted(set(flags))


def build_reflection(md: bool = True) -> str:
    date = time.strftime("%Y-%m-%d %H:%M:%S")

    last_top1 = newest("DAILY_TOP1_*.json", REPORTS_DAILY)
    last_yt = newest("YT_PLAN_*.md", REPORTS_DAILY)
    last_weekly = newest("WEEKLY_REPORT_*.md", REPORTS_WEEKLY)

    top1 = read_json(last_top1) if last_top1 else None
    yt = read_text(last_yt) if last_yt else ""
    weekly = read_text(last_weekly) if last_weekly else ""
    state = read_json(STATE)
    cand = read_json(CANDIDATES)

    st = summarize_state(state)

    # ---- Loop A: Primary Reflection (operativ)
    issues = []
    wins = []
    next_actions = []

    if top1:
        t = top1.get("top1", {})
        wins.append(f"Top-1 Task vorhanden: {t.get('title','(ohne Titel)')}")
        next_actions.append(f"Umsetzen: {t.get('next_action','(keine next_action)')}")
    else:
        issues.append("Kein DAILY_TOP1 Report gefunden (Money Radar noch nicht gelaufen).")

    if yt.strip():
        wins.append("YT Plan vorhanden (Daily).")
    else:
        issues.append("Kein YT Plan gefunden (YouTube Runner noch nicht gelaufen).")

    if st.get("available"):
        c = st["counts"]
        if c.get("crashed", 0) > 0:
            issues.append(f"Supervisor: {c.get('crashed')} Agent(en) crashed → Logs prüfen.")
        if c.get("blocked", 0) > 0:
            issues.append(f"Supervisor: {c.get('blocked')} Agent(en) blocked (Gate-C).")
        if c.get("running", 0) == 0:
            issues.append("Supervisor: kein Agent läuft (evtl. AUTOPILOT_OFF oder Supervisor nicht gestartet).")
    else:
        issues.append("Kein Supervisor State gefunden (Supervisor noch nicht gestartet).")

    # ---- Loop B: Safety Reflection (Redflags)
    redflags = []
    redflags += detect_redflags(weekly)
    redflags += detect_redflags(yt)
    if redflags:
        issues.append(f"Safety-Redflags in Text/Reports gefunden: {', '.join(redflags)} (prüfen).")

    # ---- Meta Reflection (2nd loop): Pattern/Drift
    meta = []
    if not cand or not cand.get("items"):
        meta.append("Keine Opportunity-Liste gepflegt (data/candidates.json). -> 3–10 Ideen eintragen.")
    else:
        meta.append(f"Candidates vorhanden: {len(cand.get('items',[]))} Ideen. (ok)")

    if weekly.strip() == "":
        meta.append("Kein Weekly Report vorhanden. -> run_weekly_report.bat 1× pro Woche.")
    else:
        meta.append("Weekly Report vorhanden. (ok)")

    # Hard rule: Engine is read-only; no changes.
    # Output
    lines = []
    lines.append(f"# REFLECTION REPORT — {time.strftime('%Y-%m-%d')}  ({date})")
    lines.append("")
    lines.append("## Loop 1–2: Task + Safety (Status)")
    if st.get("available"):
        lines.append(f"- Supervisor updated: {st.get('updated_at')}")
        lines.append(f"- Counts: {st.get('counts')}")
    else:
        lines.append("- Supervisor: (keine Daten)")
    lines.append("")

    lines.append("## Loop 3: Performance (Geld/Output)")
    if top1:
        lines.append(f"- Top-1 Score: {top1.get('top1_score')}")
        t = top1.get("top1", {})
        lines.append(f"- Top-1 Titel: {t.get('title')}")
        lines.append(f"- Next Action: {t.get('next_action')}")
    else:
        lines.append("- Top-1: (fehlt)")
    lines.append("")

    lines.append("## Loop 4: Strategy (Woche)")
    lines.append("- Weekly Report: " + ("OK" if weekly.strip() else "FEHLT"))
    lines.append("")

    lines.append("## Loop 5: Meta (System-Verbesserung)")
    for m in meta:
        lines.append(f"- {m}")
    lines.append("")

    lines.append("## Wins")
    for w in wins or ["- (keine)"]:
        lines.append(f"- {w}")
    lines.append("")

    lines.append("## Issues / Blocker")
    for i in issues or ["- (keine)"]:
        lines.append(f"- {i}")
    lines.append("")

    lines.append("## Next Actions (Top-3)")
    if next_actions:
        for a in next_actions[:3]:
            lines.append(f"- {a}")
    else:
        lines.append("- 1) Money Radar Daily Top-1 laufen lassen")
        lines.append("- 2) YT Plan erzeugen")
        lines.append("- 3) Supervisor starten")
    lines.append("")
    lines.append("## Safety Note")
    lines.append("- Reflection Engine ist READ-ONLY. Keine Auto-Änderungen, kein Publish, kein Kauf.")
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--format", choices=["md", "json"], default="md")
    args = ap.parse_args()

    if args.format == "md":
        text = build_reflection(md=True)
        out = OUT_DIR / f"REFLECTION_{time.strftime('%Y-%m-%d')}.md"
        out.write_text(text, encoding="utf-8")
        print("Wrote:", out)
        return 0

    # json
    md = build_reflection(md=True)
    out = OUT_DIR / f"REFLECTION_{time.strftime('%Y-%m-%d')}.json"
    out.write_text(json.dumps({"md": md}, ensure_ascii=False, indent=2), encoding="utf-8")
    print("Wrote:", out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
