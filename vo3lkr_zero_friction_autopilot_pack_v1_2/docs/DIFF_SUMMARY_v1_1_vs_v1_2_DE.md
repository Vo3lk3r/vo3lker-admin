# Delta-Übersicht v1.1 vs v1.2
_Stand: 2026-02-20_

## Kurzfazit
- Beide Pakete sind lauffähig.
- `v1_2` ist funktional breiter und als Primärpaket empfohlen.
- `v1_1` ist jetzt operativ stabil (inkl. Status/Snapshot/Health Tasks), aber konzeptionell schlanker.

## Inhaltliche Unterschiede
- `v1_2` enthält zusätzliche Governance-/Safety-Bausteine:
  - `tools/decision_bundler.py`
  - `tools/redact_for_public.py`
  - `tools/secret_scan_stub.py`
  - `docs/09_RISK_SCORING_DE.md`
  - `docs/10_REMINDER_POLICY_DE.md`
- `v1_1` enthält weiterhin klassische v1.1-Basisstruktur mit erweiterten Checklisten/Runbooks.

## Betriebsstatus (heute verifiziert)
- `VO3LK3R ZeroFriction Status v1.1` -> Letztes Ergebnis `0`
- `VO3LK3R ZeroFriction Snapshot v1.1` -> Letztes Ergebnis `0`
- `VO3LK3R ZeroFriction Health Summary v1.1` -> Letztes Ergebnis `0`
- `VO3LK3R ZeroFriction Status v1.2` -> Letztes Ergebnis `0`
- `VO3LK3R ZeroFriction Snapshot v1.2` -> Letztes Ergebnis `0`
- `VO3LK3R ZeroFriction Health Summary v1.2` -> Letztes Ergebnis `0`

## Technische Anpassungen an v1.1 (durchgeführt)
- `scripts/` aus stabilem `v1_2`-Stand übernommen und auf `v1.1` Tasknamen angepasst.
- Fehlende Tools ergänzt:
  - `tools/one_line_status.py`
  - `tools/make_snapshot.py`
- `README_DE.md` um lokalen Schnellstart erweitert.

## Empfehlung
- Primärbetrieb auf `v1_2` belassen.
- `v1_1` nur als kompatibler Fallback oder Parallel-Testkanal nutzen.
- Bei Reduktion auf ein Paket: zuerst `v1_1` Tasks deinstallieren, danach nur `v1_2` aktiv lassen.

## Nächste Schritte
1. Optional: `v1_1` Tasks entfernen (`uninstall_*_task.ps1`).
2. Optional: kleines Betriebs-Runbook für "nur v1_2 aktiv" ergänzen.
