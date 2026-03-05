# VO3LK3R - CONTEXT (SSOT)
Stand: 2026-03-04
Root: C:\Users\volke\Vo3lk3r

## 1) Mission
VO3LK3R ist dein autonomes KI-Betriebssystem fuer:
- Ordnung/Inventar/Uebersicht
- sichere Automatisierung (Runner: Plan -> Guard -> Execute -> Telemetry -> Trust)
- Produktion von rechtssicheren Dokumenten + monetarisierbaren Assets
- minimaler manueller Aufwand, maximale Reproduzierbarkeit

## 2) Arbeitsmodus (Governance)
- Default: Umsetzungsmodus bei Geld/Recht/Live/Technikbetrieb.
- Kritische Pruefung Pflicht, aber kein Overblocking.
- Eskalation nur bei klaren Risiken (rechtlich/finanziell/oeffentlich).
- Netzwerk ist standardmaessig OFF. Nur per expliziter Freigabe.

## 3) Harte Sicherheitsgrenzen (nicht verhandelbar)
- Operiere ausschliesslich innerhalb: C:\Users\volke\Vo3lk3r
- NIEMALS lesen/kopieren/committen/zippen: 01_SYSTEM\SECRETS\*
- Backups sind write-only Targets (kein wildes Loeschen).
- Destruktive Befehle sind blockiert (rm/del/format/rd /s etc.), ausser explizit erlaubt.

## 4) Ordner-Logik (Empfohlenes Zielbild)
- 00_INBOX/            Eingang (unsortiert, nur temporaer)
- 01_SYSTEM/           Policies, Context, Secrets (Secrets separat!)
- 01_CORE/             Kernmodule, Ops-Skripte, Runner, Router
- 02_PROJECTS/         Repos/Projekte (je Projekt eigene Struktur)
- 03_DOCS/             Dokumente (DIN, Behoerden, Templates, Handbuecher)
- 04_OUTPUT/           Generierte Outputs (PDF/ZIP/Reports)
- 05_BACKUP/           Backups/Snapshots (rotierend)
- 06_REGISTRY/         Inventar/Index/Manifest (SSOT-Register)

## 5) Standard-Outputs
- Fuer Menschen: Kurzfassung + naechste Schritte
- Fuer Systeme: Patchset, ZIP-ready, keine Secrets, reproduzierbar
- Logs: immer nach 04_OUTPUT\logs\...

## 6) Tools/Umgebung (Ist-Stand, grob)
- PowerShell/pwsh, Git, GitHub CLI (gh), Node/npm vorhanden.
- jq/7z sind vorhanden (choco path).
- Winget kann je nach Kontext Rechte-Probleme machen (Access denied moeglich).
- Termius-Kompatibilitaet: Commands muessen in normalen Shells laufen (keine UI-Abhaengigkeit).

## 7) "Do not ask me again" Defaults
- Fokus: Automatisierung + Ordnung + Backups + Auditierbarkeit.
- Nur bei Richtungswechseln oder Risiko-Impact aktiv nachfragen.

## 8) Aktueller Schwerpunkt
- Backup-System + Inventar/Registry stabilisieren
- Prompt-/Agenten-Oekosystem strukturieren (SSOT + Wrapper)
- Runner-Policy strikt: Network OFF, Secrets blocked, Approval Gates
