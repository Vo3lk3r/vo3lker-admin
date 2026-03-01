# Stash Vergleich: block-a vs block-c

Zeitpunkt: 2026-02-23 20:28:03

## Kennzahlen
- stash@{1} Dateien: 139
- stash@{2} Dateien: 119
- Überschneidung: 0

## Befund
- Die beiden Stashes sind **nicht redundant**.
- stash@{1} enthält vorwiegend Root/Infra/Doku/Meta-Artefakte.
- stash@{2} enthält vorwiegend src/, val/, 	ests/, dashboard/.

## Empfehlung
1. Beide Stashes vorerst behalten (Review-Paket für unterschiedliche Arbeitsstränge).
2. Wenn Reduktion gewünscht: zuerst jeweils als Patch exportieren, dann separat droppen.
3. stash@{0} (runtime drift) unverändert behalten.

## Sicherheitsstatus
- In diesem Schritt wurde kein weiterer Stash gelöscht.
