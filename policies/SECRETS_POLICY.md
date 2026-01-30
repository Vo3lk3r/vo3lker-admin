# SECRETS_POLICY.md

## 1. Grundsatz
Geheimnisse (API-Keys, Passwörter, Tokens) dürfen niemals im Klartext in das Repository eingecheckt werden. Dies gilt auch für Konfigurationsdateien, Logs und Dokumentationen.

## 2. Handhabung von Keys
- **Speicherung**: Alle Secrets werden über Umgebungsvariablen (`.env`) oder einen sicheren Secret Manager verwaltet.
- **Git**: Die Datei `.env` muss in der `.gitignore` stehen.
- **Templates**: Für jede Umgebung wird eine `.env.example` bereitgestellt, die nur Platzhalter enthält.

## 3. Redaktion & Maskierung
- Logs dürfen keine sensiblen Daten enthalten.
- Fehlermeldungen müssen so gestaltet sein, dass sie keine Rückschlüsse auf interne Strukturen oder Keys zulassen.

## 4. Rotation & Revocation
- **Rotation**: API-Keys werden alle 30 Tage rotiert (siehe `runbook_key_rotation.md`).
- **Notfall**: Bei Verdacht auf Kompromittierung wird der "Emergency Revoke" Prozess eingeleitet:
  1. Key im Provider-Dashboard sperren.
  2. Neuen Key generieren.
  3. Umgebungsvariablen aktualisieren.
  4. System-Check ausführen.

## 5. Audit & Compliance
- Die Einhaltung dieser Policy wird durch automatisierte CI-Checks (Secret Scanning) und manuelle Audits sichergestellt.
- Jeder Verstoß führt zu einem sofortigen Rollback und einer Neuausstellung aller betroffenen Credentials.

---
**Status**: Aktiv (G6-Compliance)
**Version**: 1.0.0
**Datum**: 2026-01-28
