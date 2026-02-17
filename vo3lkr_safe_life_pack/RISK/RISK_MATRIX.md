# Risiko-Matrix (v1)

## Risikoklassen
- R0: sicher (Lesen/Planen/Docs)
- R1: niedrig (neue Datei, kleine Änderung, lokal testbar)
- R2: mittel (Configs, Automationen, Systemverhalten ändern)
- R3: hoch (Security, Deploy/Publish, Daten löschen)
- R4: kritisch (Geld, Recht/Behörden, Reputation/öffentlich)

## Regel
R3/R4 = Gate C → Freigabe zwingend.

## Beispiele
- „Prometheus config ändern“ = R2
- „/metrics endpoint implementieren“ = R2
- „Upload YouTube Video“ = R4
- „Token in .env setzen“ = R3
- „cleanup logs / delete old files“ = R3
