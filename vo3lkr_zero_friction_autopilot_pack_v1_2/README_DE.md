# Vo3lk3r Zero‑Friction Autopilot Pack (v1.2) – DE
**Datum:** 2026-02-20

## Einstieg
- Schnellstart: `START_HERE_DE.md`
- Health-Status (lokal): `logs/overall_status.txt`
- Detailstatus (JSON): `logs/task_check_latest.json`

## Kernprinzip
**Default = KI macht.** Stop nur bei: **Geld / Recht / Öffentlichkeit / Daten / irreversibel**.

## Neu in v1.2
1) **Decision‑Bundler Generator**: macht aus Decision Queue automatisch eine 1‑Seite‑Entscheidung (BUNDLE.md)
2) **Auto‑Reminder Regeln**: nur für Klasse C, ohne Spam
3) **Risk‑Scoring 0–100** zusätzlich zu A/B/C (feiner, bleibt simpel)
4) **Auto‑Redaction Tool**: bevor irgendwas „Public Use“ wäre
5) **Secret‑Scanner (lokal, kostenlos)**: schneller Scan + Blocker
6) **Rollback‑Snapshots**: vor jeder Klasse B Änderung automatisch Backup
7) **One‑Line STATUS**: Autonomie‑Quote, offene C, letzter Fehler, letzter Rollback

## Bedienung (1 Wort)
- BUSY (24h) • BUNDLE • OK • STATUS • STOP • RESUME • REPORT

## Ordner
- docs/ = Regeln & Policies
- tools/ = lokale Helfer-Skripte (kostenlos)
- governance/ = Queue & Audit
- runbooks/ + checklists/

## Betrieb in 2 Minuten
1. Task-Status prüfen:
   - `schtasks /Query /TN "VO3LK3R ZeroFriction Status v1.2" /V /FO LIST`
   - `schtasks /Query /TN "VO3LK3R ZeroFriction Snapshot v1.2" /V /FO LIST`
   - `schtasks /Query /TN "VO3LK3R ZeroFriction Health Summary v1.2" /V /FO LIST`
   - `schtasks /Query /TN "VO3LK3R ZeroFriction OPS Snapshot v1.2" /V /FO LIST`
   - `schtasks /Query /TN "VO3LK3R ZeroFriction Alert Guard v1.2" /V /FO LIST`
   - `schtasks /Query /TN "VO3LK3R ZeroFriction Status Badge v1.2" /V /FO LIST`
   - `schtasks /Query /TN "VO3LK3R ZeroFriction Release State v1.2" /V /FO LIST`
   - `schtasks /Query /TN "VO3LK3R ZeroFriction Doctor v1.2" /V /FO LIST`
   - `schtasks /Query /TN "VO3LK3R ZeroFriction Verify-All v1.2" /V /FO LIST`
   - `schtasks /Query /TN "VO3LK3R ZeroFriction Status Board v1.2" /V /FO LIST`
2. Erwartung:
   - `Status: Bereit`
   - `Letztes Ergebnis: 0`
3. Bei Bedarf einmal manuell starten:
   - `schtasks /Run /TN "VO3LK3R ZeroFriction Status v1.2"`
   - `schtasks /Run /TN "VO3LK3R ZeroFriction Snapshot v1.2"`
   - `schtasks /Run /TN "VO3LK3R ZeroFriction Health Summary v1.2"`
   - `schtasks /Run /TN "VO3LK3R ZeroFriction OPS Snapshot v1.2"`
   - `schtasks /Run /TN "VO3LK3R ZeroFriction Alert Guard v1.2"`
   - `schtasks /Run /TN "VO3LK3R ZeroFriction Status Badge v1.2"`
   - `schtasks /Run /TN "VO3LK3R ZeroFriction Release State v1.2"`
   - `schtasks /Run /TN "VO3LK3R ZeroFriction Doctor v1.2"`
   - `schtasks /Run /TN "VO3LK3R ZeroFriction Verify-All v1.2"`
   - `schtasks /Run /TN "VO3LK3R ZeroFriction Status Board v1.2"`

## Wichtige Dokumente
- Betriebsleitfaden:
  - `docs/OPERATIONS_QUICKSTART_DE.md`
- Delta v1.1 vs v1.2:
  - `docs/DIFF_SUMMARY_v1_1_vs_v1_2_DE.md`
- Aenderungshistorie:
  - `CHANGELOG_DE.md`
- Release-Snapshot:
  - `RELEASE_STATE_DE.md`
- Handover:
  - `HANDOVER_DE.md`
- Tageslaufplan:
  - `DAILY_SCHEDULE_DE.md`
- Start/Recovery:
  - `runbooks/01_START_DE.md`
  - `runbooks/04_ROLLBACK_DE.md`
