# Decision Policy (DE)

## Zweck
Dieses Dokument definiert **wann** eine Entscheidung in `governance/decisions.jsonl` geloggt wird.

## Grundregel
- **A/B Routine** (lokal, reversibel, keine Außenwirkung): **kein Ledger nötig**
- **C** (Geld/Recht/Öffentlichkeit/Daten/irreversibel): **Ledger Pflicht**
- **Strategische Änderungen** (Architektur/Policies/Autopilot-Verhalten): **Ledger Pflicht**

## Ledger Pflicht (Beispiele)
- Aktivieren/Deaktivieren von Autopush/Autocommit
- Änderungen an Publish Policy / Deny/Allow Listen
- Änderungen an Mesh/Runtime Steuerdateien (z. B. sovereign_mesh.json)
- Einführen neuer Agenten-Rollen / Hierarchieänderungen
- Recovery-Regeln ändern (Rollback/Retry)
- Öffentliche Texte/Uploads (immer C)

## Minimaler Eintrag (wenn wenig Zeit)
- decision
- risk_level
- reason (1 Satz)
- evidence (Pfad zum Report/Status)

## Review-Regel
- Bei **MED/HIGH** immer `review_after` setzen.
- Review Ergebnis in `actual_outcome` eintragen und Status auf CLOSED setzen.

## Append-only Regel
- Niemals alte Zeilen überschreiben.
- Status/Outcome werden **über Update-Tool** als neuer Eintrag oder als gezielte Zeilen-Rewrite (optional) gepflegt.
