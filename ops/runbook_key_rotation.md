# VO3LK3R – Runbook: Key Rotation

## 1. Zyklus
- **Standard**: Monatlich (jeder 1. des Monats).
- **Notfall**: Sofort nach Verdacht auf Kompromittierung.

## 2. Ablauf
1. **Identifikation**: Liste aller aktiven Keys in `ops/rbac_matrix.csv` prüfen.
2. **Generierung**: Neue Keys im jeweiligen Provider (OpenAI, Anthropic, Stripe etc.) erstellen.
3. **Update**: `.env` Datei lokal aktualisieren (NICHT in Git).
4. **Verifikation**: `python src/setup_check.py` ausführen.
5. **Revoke**: Alte Keys erst nach erfolgreichem Test (24h Überlappung) deaktivieren.

## 3. Dokumentation
Rotation im `registers/audit_log.csv` vermerken (Zweck: Key Rotation).
