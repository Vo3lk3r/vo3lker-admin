---
name: workspace-drift-guard
description: >
  Erkennt und neutralisiert Workspace-Drift-Artefakte (unerwartete Root-Dateien,
  Snapshots, Previews, Temp-Reports), die sichere Git-/Autopilot-Flows blockieren.
  Arbeitet lokal, sicher und ohne destruktive Aktionen.
version: v1
language: de
---

# Workspace Drift Guard

## Zweck
Dieser Skill stabilisiert lokale Repositories, wenn Drift-Artefakte den Arbeitsfluss blockieren.
Er klassifiziert Funde aus `git status --short`, quarantänisiert nur gezielt per Stash und erzeugt nachvollziehbare Audit-Ausgaben.

## Kernfunktionen
1. Parse + Klassifikation aus `git status --short`:
- `harmlos`
- `blockierend`
- `review-required`
2. Allowlist-Prüfung für Root-Level-Dateien/-Ordner.
3. Sichere Quarantäne:
- nur gezielte `git stash push -u -- <paths>`
- niemals globales `stash all`
4. Lokale Stabilisierung:
- `.git/info/exclude` lokal ergänzen
- niemals Ignore-Regeln committen
5. Healthcheck-Kette:
- `status` -> `run-once` -> Report-Validierung
6. Audit-Ausgaben unter `docs/audit/`:
- Kurzbericht + Detailprotokoll + Risiko

## Harte Sicherheitsregeln
- Keine Netzwerkaktionen.
- Kein `git push`, `merge`, `rebase`, `reset`, `clean`.
- Niemals Secrets lesen/modifizieren/stashen: `.env`, Keys, Tokens, Credentials.
- Keine Löschaktionen an Nutzdaten; nur Quarantäne per Stash.
- Nur innerhalb des Repo-Roots arbeiten; Path Traversal strikt ablehnen.

## Trigger
Nutze den Skill, wenn:
1. Root-untracked Dateien Muster treffen:
- `*_PREVIEW*`
- `*_PATCH*`
- `*_SNAPSHOT*`
- `AUTOGEN_*`
- `*.tmp`
- `*.bak`
2. Wiederholte Läufe inkonsistente Zustände oder fehlende Preview-Artefakte erzeugen.

## Entscheidungslogik
1. Erfassen:
- `git status --short` lesen
- Root-Pfade von tieferen Pfaden trennen
2. Klassifizieren:
- `harmlos`: innerhalb erlaubter Bereiche, keine Secret-Muster, keine Drift-Indikatoren
- `blockierend`: Root-Drift, Allowlist-Verstoß, Snapshot-/Preview-/Temp-Muster
- `review-required`: sensible Config-Drift, potenziell fachlich relevante Dateiänderungen
3. Handeln:
- `blockierend` -> gezielte Stash-Quarantäne mit sprechendem Namen
- `review-required` -> nicht automatisch quarantänisieren, menschliche Entscheidung einholen
- `harmlos` -> im Bericht ausweisen, nicht eskalieren

## Ausgabeformat (Deutsch)
### Kurzbericht
- Anzahl Funde je Klasse
- ausgeführte Aktion
- Healthcheck-Ergebnis

### Detailprotokoll
- betroffene Pfade
- Klassifikation + Begründung
- verwendete Befehle
- Stash-Name (falls erstellt)

### Risiko
- LOW/MED/HIGH mit kurzer Begründung

## Beispiele (Klassifikation + Aktion)
1. `SYSTEM_MAP_PREVIEW.md` (Root, untracked)
- Klassifikation: `blockierend`
- Aktion: gezielt stashen, z. B. `meta-codex-drift-preview-<ts>`

2. `docs/phase7_8/DOCUMENTATION_INDEX.md.snapshot_20260220` (Snapshot)
- Klassifikation: `blockierend`
- Aktion: gezielt stashen + lokales Exclude-Muster prüfen

3. `config/sovereign_mesh.json` (modified)
- Klassifikation: `review-required`
- Aktion: keine Auto-Quarantäne; menschliche Bewertung anfordern

## Deliverables
- `docs/skills/workspace-drift-guard/SKILL.md`
- `docs/audit/` mit Report-Templates
- optional `scripts/drift_guard_run_once.ps1` für One-Shot-Lauf

## Ausführung (kurz)
1. One-Shot:
```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/drift_guard_run_once.ps1
```
2. Ergebnis lesen:
- `docs/audit/DRIFT_GUARD_SHORT_REPORT.md`
- `docs/audit/DRIFT_GUARD_DETAIL_LOG.md`
- `docs/audit/DRIFT_GUARD_RISK.md`
