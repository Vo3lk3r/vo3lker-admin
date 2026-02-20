from __future__ import annotations

import csv
import re
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INVENTORY = ROOT / "docs" / "audit" / "SKILL_ACTIVATION_REPORT.md"
USAGE_LOG = ROOT / "registers" / "skill_usage_log.csv"
FEEDBACK_LOG = ROOT / "registers" / "skill_feedback_log.csv"
OUT_DASHBOARD = ROOT / "SKILL_PERFORMANCE_DASHBOARD.md"
OUT_RUNLOG = ROOT / "SKILL_AGGREGATION_RUN.md"


@dataclass
class SkillStats:
    name: str
    uses: int = 0
    feedback_count: int = 0
    feedback_sum: float = 0.0
    corrections: int = 0
    last_used: str = "n/a"

    @property
    def score(self) -> str:
        if self.feedback_count == 0:
            return "n/a"
        return f"{self.feedback_sum / self.feedback_count:.2f}"

    @property
    def error_rate(self) -> str:
        if self.uses == 0:
            return "n/a"
        pct = (self.corrections / self.uses) * 100.0
        return f"{pct:.1f}%"

    @property
    def status(self) -> str:
        if self.feedback_count > 0 and (self.feedback_sum / self.feedback_count) < 4.0:
            return "In Review"
        return "Aktiv"

    @property
    def update_need(self) -> str:
        if self.feedback_count > 0 and (self.feedback_sum / self.feedback_count) < 4.0:
            return "Hoch"
        if self.uses == 0:
            return "Mittel"
        return "Keiner"


def now_local() -> str:
    return datetime.now().astimezone().strftime("%Y-%m-%d %H:%M:%S %z")


def parse_inventory(path: Path) -> list[str]:
    if not path.exists():
        return []
    skills: list[str] = []
    patt = re.compile(r"- \[OK\] `([^`]+)`")
    for line in path.read_text(encoding="utf-8", errors="ignore").splitlines():
        m = patt.search(line)
        if m:
            skills.append(m.group(1))
    return sorted(set(skills))


def read_csv_rows(path: Path) -> Iterable[dict[str, str]]:
    if not path.exists():
        return []
    with path.open("r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        return [dict(r) for r in reader]


def build_stats(
    skills: list[str], usage_rows: list[dict[str, str]], feedback_rows: list[dict[str, str]]
) -> dict[str, SkillStats]:
    stats = {s: SkillStats(name=s) for s in skills}
    for row in usage_rows:
        s = (row.get("skill_name") or "").strip()
        if not s:
            continue
        stats.setdefault(s, SkillStats(name=s))
        st = stats[s]
        st.uses += 1
        ts = (row.get("timestamp") or "").strip()
        if ts and (st.last_used == "n/a" or ts > st.last_used):
            st.last_used = ts

    for row in feedback_rows:
        s = (row.get("skill_name") or "").strip()
        if not s:
            continue
        stats.setdefault(s, SkillStats(name=s))
        st = stats[s]
        score_raw = (row.get("score_1_5") or "").strip()
        try:
            score = float(score_raw)
        except ValueError:
            score = None
        if score is not None:
            st.feedback_count += 1
            st.feedback_sum += score
        corr = (row.get("correction_needed") or "").strip().lower()
        if corr in {"true", "1", "yes", "y"}:
            st.corrections += 1
    return stats


def select_rows(stats: dict[str, SkillStats], limit: int = 30) -> list[SkillStats]:
    ordered = sorted(
        stats.values(),
        key=lambda s: (s.uses, s.feedback_count, s.name),
        reverse=True,
    )
    if all(s.uses == 0 for s in ordered):
        return sorted(stats.values(), key=lambda s: s.name)[:limit]
    return ordered[:limit]


def top3(stats: dict[str, SkillStats]) -> list[SkillStats]:
    scored = [s for s in stats.values() if s.feedback_count > 0]
    scored.sort(key=lambda s: (s.feedback_sum / s.feedback_count, s.uses), reverse=True)
    return scored[:3]


def update_radar(stats: dict[str, SkillStats]) -> tuple[list[SkillStats], list[SkillStats], list[SkillStats]]:
    urgent: list[SkillStats] = []
    soon: list[SkillStats] = []
    good: list[SkillStats] = []
    for s in stats.values():
        if s.feedback_count > 0 and (s.feedback_sum / s.feedback_count) < 4.0:
            urgent.append(s)
        elif s.uses == 0:
            soon.append(s)
        else:
            good.append(s)
    urgent.sort(key=lambda x: x.name)
    soon.sort(key=lambda x: x.name)
    good.sort(key=lambda x: x.name)
    return urgent, soon, good


def write_dashboard(
    skills: list[str],
    usage_rows: list[dict[str, str]],
    feedback_rows: list[dict[str, str]],
    stats: dict[str, SkillStats],
) -> None:
    ts = now_local()
    rows = select_rows(stats, limit=30)
    urgent, soon, good = update_radar(stats)
    t3 = top3(stats)
    active = sum(1 for s in stats.values() if s.status == "Aktiv")

    lines: list[str] = []
    lines.append("# SKILL_PERFORMANCE_DASHBOARD")
    lines.append(f"Stand: {ts}")
    lines.append("")
    lines.append("## Gesamtübersicht")
    lines.append(f"- Skills gesamt (Inventar): **{len(skills)}**")
    lines.append(f"- Aktiv (Status-Regel): **{active}**")
    lines.append(f"- Usage-Einträge: **{len(usage_rows)}**")
    lines.append(f"- Feedback-Einträge: **{len(feedback_rows)}**")
    lines.append(
        "- Datenquellen: `docs/audit/SKILL_ACTIVATION_REPORT.md`, `registers/skill_usage_log.csv`, `registers/skill_feedback_log.csv`"
    )
    lines.append("")
    lines.append("## Dashboard")
    lines.append("| Skill | Ver | Score | Einsätze | Letzte Verwendung | Status | Update-Bedarf | Fehlerrate |")
    lines.append("|---|---|---:|---:|---|---|---|---:|")
    for s in rows:
        lines.append(
            f"| `{s.name}` | v1 | {s.score} | {s.uses} | {s.last_used} | {s.status} | {s.update_need} | {s.error_rate} |"
        )

    lines.append("")
    lines.append("## Update-Radar")
    lines.append("### Dringend")
    if urgent:
        for s in urgent[:10]:
            lines.append(f"- `{s.name}` (Score {s.score}, Einsätze {s.uses})")
    else:
        lines.append("- keine")
    lines.append("")
    lines.append("### Bald")
    if soon:
        for s in soon[:10]:
            lines.append(f"- `{s.name}` (noch keine Nutzung)")
    else:
        lines.append("- keine")
    lines.append("")
    lines.append("### Alles gut")
    if good:
        for s in good[:10]:
            lines.append(f"- `{s.name}`")
    else:
        lines.append("- keine")

    lines.append("")
    lines.append("## Top 3")
    if t3:
        for i, s in enumerate(t3, start=1):
            lines.append(f"{i}. `{s.name}` (Score {s.score}, Einsätze {s.uses})")
    else:
        lines.append("- Noch keine belastbaren Score-Daten.")

    lines.append("")
    lines.append("## Telemetry Status")
    lines.append("- Pipeline: **active**")
    lines.append(f"- Usage log: `registers/skill_usage_log.csv` (rows: {len(usage_rows)})")
    lines.append(f"- Feedback log: `registers/skill_feedback_log.csv` (rows: {len(feedback_rows)})")
    lines.append("- Nächster Schritt: täglicher Scheduled Run dieses Aggregators.")
    lines.append("")
    lines.append("## Unterstützte Kommandos (Readout-Design)")
    lines.append("- `dashboard`")
    lines.append("- `detail [skill-name]`")
    lines.append("- `update-radar`")
    lines.append("- `top 3`")
    lines.append("- `archiviere [skill-name]`")
    lines.append("- `reset [skill-name]`")
    lines.append("- `vergleiche [skill-a] [skill-b]`")

    OUT_DASHBOARD.write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_runlog(skills: list[str], usage_rows: list[dict[str, str]], feedback_rows: list[dict[str, str]]) -> None:
    ts = now_local()
    lines = [
        "# SKILL_AGGREGATION_RUN",
        f"Stand: {ts}",
        "",
        "## Ergebnis",
        "- Aggregation erfolgreich.",
        f"- Inventar-Skills: {len(skills)}",
        f"- Usage-Zeilen: {len(usage_rows)}",
        f"- Feedback-Zeilen: {len(feedback_rows)}",
        "",
        "## Output",
        "- `SKILL_PERFORMANCE_DASHBOARD.md` aktualisiert.",
    ]
    OUT_RUNLOG.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> None:
    skills = parse_inventory(INVENTORY)
    usage_rows = list(read_csv_rows(USAGE_LOG))
    feedback_rows = list(read_csv_rows(FEEDBACK_LOG))
    stats = build_stats(skills, usage_rows, feedback_rows)
    write_dashboard(skills, usage_rows, feedback_rows, stats)
    write_runlog(skills, usage_rows, feedback_rows)
    print("OK: dashboard aggregated")


if __name__ == "__main__":
    main()
