# VO3LK3R – Runbook: Incident Response

## 1. Klassifizierung (Severity)
- **S1 (Critical)**: Datenleck, unautorisierte Zahlungen, System-Halt in Prod.
- **S2 (High)**: Performance-Einbruch > 50%, Fehlfunktionen bei Kern-Agenten.
- **S3 (Medium)**: UI-Bugs, verzögerte Reports, minor Compliance-Fehler.

## 2. Sofortmaßnahmen (S1/S2)
1. **Omega Interlock**: System manuell anhalten via `python src/governance/omega_interlock.py --halt`.
2. **Isolation**: API-Keys temporär sperren.
3. **Diagnose**: `src/recovery_engine.py` starten für Fehleranalyse.

## 3. Dokumentation & Recovery
- Eintrag im `registers/risk_register.md`.
- Evidence-Sicherung (Logs/Screenshots) für `manifest.json`.
- Post-Mortem Bericht nach Abschluss der Recovery.
