# APPROVAL GATES — Freigabe-System (v1)

## Gate A (Automatisch erlaubt)
- Lesen, Analysieren, Dokumentieren
- Status/Reports
- Lokale Tests (ohne Änderungen am System)

## Gate B (Erlaubt, aber mit Sichtprüfung)
- Neue Dateien anlegen
- Konfig-Dateien ändern (nicht produktiv)
- Refactor in kleinen Blöcken
Pflicht: Changelog + Tests/Smoke

## Gate C (MUSS manuell freigegeben werden)
- Alles mit Geld/Bezahlung
- Alles mit Veröffentlichung/Upload/Livegang
- Alles mit Behörden/Recht/Fristen
- Alles mit Security (Keys, Zugänge)
- Alles mit Datenlöschung/„Cleanup“

**Regel: Gate C ohne Freigabe = BLOCK.**

## Freigabe-Text (den du nutzt)
„Gate C: Ich gebe frei für <genau das>. Keine weiteren Änderungen.“
