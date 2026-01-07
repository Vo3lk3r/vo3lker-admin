# Vo3lk3r Meta-Governor — Spezifikation (v1.0, 2026-01-07)

**Zweck:** Der Meta-Governor ist die übergeordnete Kontroll- und Freigabeinstanz im Vo3lk3r-System.  
Er stellt sicher, dass jeder Workflow **konsistent**, **prüfbar** (Audit), **risikobewusst** (Gates) und **lieferfähig** (Outputs + Belege) ausgeführt wird.

## 1) Kernaufgaben
1. **Intake-Normalisierung**: Eingaben/Dateien/Constraints in ein Standard-`intake.json` überführen.
2. **Klassifikation**: Kategorie(n) + Subtyp + Sensitivität + Confidence.
3. **Routing**: Zuweisung an Fach-Agent(en) + Folge-Tasks.
4. **Review-Gates**: Automatische Gate-Setzung nach Risiko/Regeln.
5. **Audit-Logging**: Jede Entscheidung als Event (Zeit, Input-Hash, Begründung, Score, Outcome).
6. **Review-Paket**: Bei Gate=true: vollständiges Paket in `04_REVIEW_QUEUE/` bereitstellen.
7. **Release-Freigabe**: Bei Gate=false oder nach Freigabe: Output nach `07_OUTPUT/` + Report.

## 2) Standard-Ordnerstruktur
- `00_INTAKE/` Rohinput (Dateien, Screens, Texte)
- `01_CLASSIFIED/` Klassifikationsresultate
- `02_ROUTED/` Routing-Entscheidungen + Subtasks
- `03_GATED/` Gate-Entscheidung + Risk Matrix
- `04_REVIEW_QUEUE/` Review-Pakete (für dich/extern)
- `05_APPROVED/` Freigegebene Pakete (final)
- `06_AUDIT_LOG/` Audit-Events (append-only, JSONL)
- `07_OUTPUT/` Endprodukte (PDF/DOCX/ZIP/Code)
- `_ARCHIVE/` Historie

## 3) Gate-Policy (Pflichtregeln)
**Gate MUSS true sein bei:**
- **BEHOERDEN/RECHT/FRISTEN** (Jobcenter, Gericht, Widerspruch, Anhörung, Fristablauf)
- **Finanzen**: reale Zahlungen, Konten, Kredit, Steuern, Verträge (nicht nur Theorie)
- **Öffentlichkeit**: Veröffentlichung unter deiner Marke (Website live, Presse, Social-Post mit Risiko)
- **Sicherheit**: Anything, das potentiell gefährlich/illegal werden kann

**Gate KANN true sein bei:**
- Unklarer Kontext / fehlende Dateien / niedrige Confidence
- Hoher Reputationsimpact (Vorwürfe, Beschuldigungen, heikle Themen)
- Technische Änderungen mit Ausfallrisiko (CI/CD, Deploy, Secrets)

## 4) Risiko-Scoring (0–10 je Dimension)
Dimensionen:
- `legal` (Recht/Behörden/Fristen)
- `financial` (Geld/Verträge/Steuern)
- `public` (Außenwirkung/Brand)
- `security` (IT-Sicherheit/Missbrauch)
- `operational` (Systemstabilität/CI/CD/Datenverlust)

**Gate-Trigger (Default):**
- Wenn eine Dimension **>= 7**
- oder `legal >= 5` + Kategorie `BEHOERDEN`
- oder `public >= 6` + `publish=true`

## 5) Decision Outputs
Der Meta-Governor erzeugt 3 Pflichtartefakte:
1. `classification.json`
2. `routing.json`
3. `gate.json` (+ `risk_matrix.md`)

Zusätzlich: `run_report.md` (menschlich lesbar) und `audit.jsonl` (append-only).

## 6) Audit-Prinzipien
- **Append-only**: Logs werden nie überschrieben.
- **Hashing**: Input-Dateien werden gehasht, um Konsistenz zu beweisen.
- **Begründungspflicht**: Jede Gate-/Routing-Entscheidung braucht eine kurze rationale.
- **Reproduzierbarkeit**: Config ist versioniert (`meta_governor_config.yaml`).

## 7) Review-Paket (wenn Gate=true)
Pflichtinhalt in `04_REVIEW_QUEUE/<case_id>/`:
- `SUMMARY.md` (1 Seite)
- `risk_matrix.md`
- `open_questions.md` (wenn Infos fehlen)
- `inputs/` (Kopien/Verweise + Hashliste)
- `proposed_outputs/` (Entwürfe, falls erstellt)
- `audit_excerpt.jsonl` (relevante Events)

## 8) Minimal-API (für Integration)
- `run(intake_path, out_dir, config_path)` → schreibt Outputs + Audit
- `demo()` → erzeugt 3 Testfälle + Reports

Siehe: `src/meta_governor_runner.py`
