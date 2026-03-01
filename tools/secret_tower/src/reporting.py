"""German report generation for Secret Tower."""

from __future__ import annotations

import json
from pathlib import Path

from .utils import utc_now_iso


def _table_escape(text: str) -> str:
    return str(text).replace("|", "\\|").replace("\n", " ").strip()


def write_key_inventory_md(inventory: dict, out_path: str) -> None:
    findings = inventory.get("findings", [])
    summary = inventory.get("summary", {})
    scope = inventory.get("scope", {})

    lines: list[str] = []
    lines.append("# KEY_INVENTORY")
    lines.append("")
    lines.append(f"Generiert: `{inventory.get('generated_at', utc_now_iso())}`")
    lines.append(f"Host: `{inventory.get('host', 'unknown')}`")
    lines.append(f"Repo-Root: `{scope.get('repo_root', '')}`")
    extra_paths = scope.get("extra_paths", [])
    lines.append(f"Zusatzpfade: `{', '.join(extra_paths) if extra_paths else 'keine'}`")
    lines.append("")
    lines.append("## Zusammenfassung")
    lines.append("")
    lines.append(f"- Gesamtfunde: **{summary.get('total_findings', 0)}**")
    lines.append(f"- Hochrisiko: **{summary.get('high_risk', 0)}**")
    lines.append(f"- Mittel: **{summary.get('medium_risk', 0)}**")
    lines.append(f"- Niedrig: **{summary.get('low_risk', 0)}**")
    lines.append("")

    lines.append("## Matrix: Service x Art")
    lines.append("")
    service_kind = summary.get("service_kind", [])
    if service_kind:
        lines.append("| Service | Art | Anzahl | Hochrisiko |")
        lines.append("|---|---|---:|---:|")
        for row in service_kind:
            lines.append(
                "| {s} | {k} | {c} | {h} |".format(
                    s=_table_escape(row.get("service_guess", "unknown")),
                    k=_table_escape(row.get("kind", "unknown")),
                    c=int(row.get("count", 0)),
                    h=int(row.get("high_risk_count", 0)),
                )
            )
    else:
        lines.append("Keine Matrixdaten vorhanden.")
    lines.append("")

    lines.append("## Top 10 Verzeichnisse nach Trefferanzahl")
    lines.append("")
    top_dirs = summary.get("top_directories", [])
    if top_dirs:
        lines.append("| Verzeichnis | Treffer |")
        lines.append("|---|---:|")
        for row in top_dirs:
            lines.append("| `{}` | {} |".format(_table_escape(row.get("directory", ".")), int(row.get("count", 0))))
    else:
        lines.append("Keine Verzeichnisdaten vorhanden.")
    lines.append("")

    lines.append("## Funde")
    lines.append("")

    if not findings:
        lines.append("Keine secret-ähnlichen Funde im definierten Scope.")
    else:
        lines.append("| Service | Art | Maskiert | Fingerprint (SHA256) | Datei | Zeile | Risiko | Vertrauen | Hinweis |")
        lines.append("|---|---|---|---|---|---:|---|---:|---|")
        for f in findings:
            lines.append(
                "| {service} | {kind} | `{masked}` | `{fp}` | `{file}` | {line} | {risk} | {conf:.2f} | {hint} |".format(
                    service=_table_escape(f.get("service_guess", "unknown")),
                    kind=_table_escape(f.get("kind", "unknown")),
                    masked=_table_escape(f.get("masked", "")),
                    fp=_table_escape(f.get("fingerprint_sha256", "")),
                    file=_table_escape(f.get("file", "")),
                    line=int(f.get("line", 0)),
                    risk=_table_escape(f.get("risk", "unknown")),
                    conf=float(f.get("confidence", 0.0)),
                    hint=_table_escape(f.get("context_hint", "")),
                )
            )

    path = Path(out_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_key_health_md(health: dict, out_path: str) -> None:
    checks = health.get("checks", [])
    summary = health.get("summary", {})

    lines: list[str] = []
    lines.append("# KEY_HEALTH_REPORT")
    lines.append("")
    lines.append(f"Generiert: `{health.get('generated_at', utc_now_iso())}`")
    lines.append(f"Modus Netzwerk: `{health.get('network_mode', 'off')}`")
    lines.append(f"Dry-Run: `{health.get('dry_run', True)}`")
    lines.append("")
    lines.append("## Zusammenfassung")
    lines.append("")
    lines.append(f"- Checks gesamt: **{summary.get('total', 0)}**")
    lines.append(f"- OK: **{summary.get('ok', 0)}**")
    lines.append(f"- Warnung: **{summary.get('warn', 0)}**")
    lines.append(f"- Fehler: **{summary.get('fail', 0)}**")
    lines.append(f"- Übersprungen: **{summary.get('skip', 0)}**")
    lines.append("")
    lines.append("## Details")
    lines.append("")

    if not checks:
        lines.append("Keine Checks ausgeführt.")
    else:
        lines.append("| Check | Status | Netz | Hinweis | Maskiert | Fingerprint |")
        lines.append("|---|---|---|---|---|---|")
        for c in checks:
            lines.append(
                "| {name} | {status} | {network} | {hint} | `{masked}` | `{fp}` |".format(
                    name=_table_escape(c.get("name", "unknown")),
                    status=_table_escape(c.get("status", "skip")),
                    network=_table_escape(str(c.get("network_used", False))),
                    hint=_table_escape(c.get("hint", "")),
                    masked=_table_escape(c.get("masked", "")),
                    fp=_table_escape(c.get("fingerprint_sha256", "")),
                )
            )

    path = Path(out_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_top_high_risk_json(rows: list[dict], out_path: str) -> None:
    path = Path(out_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as fh:
        json.dump(rows, fh, ensure_ascii=False, indent=2)


def write_top_high_risk_md(rows: list[dict], out_path: str, include_masked: bool = False) -> None:
    lines: list[str] = []
    lines.append("# TOP50_HIGH_RISK")
    lines.append("")
    lines.append(f"Generiert: `{utc_now_iso()}`")
    lines.append(f"Einträge: `{len(rows)}`")
    lines.append("")

    if not rows:
        lines.append("Keine Hochrisiko-Einträge vorhanden.")
    else:
        if include_masked:
            lines.append("| Art | Service | Datei | Zeile | Vertrauen | Risiko | Hinweis | Maskiert |")
            lines.append("|---|---|---|---:|---:|---|---|---|")
        else:
            lines.append("| Art | Service | Datei | Zeile | Vertrauen | Risiko | Hinweis |")
            lines.append("|---|---|---|---:|---:|---|---|")

        for r in rows:
            if include_masked:
                lines.append(
                    "| {kind} | {svc} | `{file}` | {line} | {conf:.2f} | {risk} | {hint} | `{masked}` |".format(
                        kind=_table_escape(r.get("kind", "unknown")),
                        svc=_table_escape(r.get("service_guess", "unknown")),
                        file=_table_escape(r.get("file", "")),
                        line=int(r.get("line", 0)),
                        conf=float(r.get("confidence", 0.0)),
                        risk=_table_escape(r.get("risk", "high")),
                        hint=_table_escape(r.get("context_hint", "")),
                        masked=_table_escape(r.get("masked", "")),
                    )
                )
            else:
                lines.append(
                    "| {kind} | {svc} | `{file}` | {line} | {conf:.2f} | {risk} | {hint} |".format(
                        kind=_table_escape(r.get("kind", "unknown")),
                        svc=_table_escape(r.get("service_guess", "unknown")),
                        file=_table_escape(r.get("file", "")),
                        line=int(r.get("line", 0)),
                        conf=float(r.get("confidence", 0.0)),
                        risk=_table_escape(r.get("risk", "high")),
                        hint=_table_escape(r.get("context_hint", "")),
                    )
                )

    path = Path(out_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
