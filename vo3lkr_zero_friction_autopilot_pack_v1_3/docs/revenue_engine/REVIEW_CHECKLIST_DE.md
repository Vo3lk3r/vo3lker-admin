# Review Checkliste - Revenue Engine (DE)
Stand: 2026-02-24
Modus: CONTROLLED PUBLISH
Zweck: Gate 3 vor Queue-Reaktivierung

## A. Inhalt & Qualität
- [x] Thema ist fuer Zielgruppe klar verstaendlich.
- [x] Hook benennt ein konkretes Problem.
- [x] 3 umsetzbare Kernpunkte enthalten.
- [x] Aussage ist realistisch und nachvollziehbar.

## B. Compliance & Risiko (kritisch)
- [x] Keine Einkommensgarantie.
- [x] Keine irrefuehrenden Claims ("sicher", "garantiert", "ohne Aufwand").
- [x] Affiliate-Hinweis transparent formuliert.
- [x] Erwartungshinweis enthalten ("Ergebnisse haengen von Umsetzung ab").

## C. Funnel & Technik
- [x] Beschreibung enthaelt `[AFFILIATE_LINK]` Platzhalter.
- [x] CTA ist neutral und ohne Druck formuliert.
- [x] Titel passt zum Inhalt (kein Clickbait).
- [x] Thumbnail-Notiz vorhanden.

## D. Digistore24 Vorpruefung (kritisch)
- [ ] Affiliate-Freigabe im Account geprueft.
- [ ] Provision und Bedingungen geprueft.
- [ ] Produktqualitaet und Rueckerstattung bewertet.
- [ ] Produktversprechen mit Script-Sprache kompatibel.

## Gate-3-Abnahme
- [x] Alle Punkte in A abgeschlossen.
- [x] Alle Punkte in B abgeschlossen.
- [x] Alle Punkte in C abgeschlossen.
- [ ] Alle Punkte in D abgeschlossen.

## Alternativer Gate-3 Pfad (ohne Affiliate-Einsatz)
- [x] Due-Diligence als NO-GO dokumentiert (kein Affiliate-Einsatz)
- [x] Beschreibungen ohne aktive Affiliate-Links vorbereitet
- [x] Queue darf auf READY_FOR_REVIEW gehen (Inhaltsreview), bleibt jedoch ohne Affiliate-Nutzung

## Entscheidungslogik
- `READY_FOR_REVIEW` wenn A+B+C abgeschlossen und entweder D abgeschlossen ist ODER der alternative No-Affiliate-Pfad aktiv ist.
- Bleibt in `BLOCKED`, wenn mindestens ein Punkt in B oder D offen ist.

## Dokumentation
- Pruefer:
- Datum/Uhrzeit:
- Betroffene Queue-ID:
- Ergebnis: [ ] READY_FOR_REVIEW [ ] BLOCKED
- Begruendung:

## Naechste Schritte
1. Offene Punkte schliessen.
2. Queue-Status mit `revenue_review_queue_update.ps1` setzen.
3. Danach `guardian.py scan` und `guardian.py run-once`.
