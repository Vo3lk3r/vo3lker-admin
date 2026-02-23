# Sensitiver Reststatus (manuelle Entscheidungsliste)

Stand: 2026-02-23 01:48:43
Anzahl Restpfade: 19

| Status | Pfad | Aktion | Grund | Nächster Schritt |
|---|---|---|---|---|
|  D | `.env` | KEEP_LOCAL_SENSITIV | Umgebungsgeheimnisse/Token-Risiko. | lokal behalten; nie committen |
|  M | `.env.example` | KEEP_LOCAL_SENSITIV | Umgebungsgeheimnisse/Token-Risiko. | lokal behalten; nie committen |
|  D | `SECRETS_POLICY.md` | QUARANTAENE_DOKU | Policy-Datei, aber sensitives Thema; getrennt reviewen. | separater Doku-Branch nach manueller Sichtung |
|  D | `VO3LK3R_EVALPACK_workflows_v2_1/VO3LK3R_EVALPACK_workflows_v2_1/get_token.ps1` | SICHER_ARCHIVIEREN | Token-Beschaffungsvorlage; credentials-nah. | in geschuetztes lokales Archiv verschieben |
|  D | `VO3LK3R_EVALPACK_workflows_v2_1/VO3LK3R_EVALPACK_workflows_v2_1/token_request.json.template` | SICHER_ARCHIVIEREN | Token-Beschaffungsvorlage; credentials-nah. | in geschuetztes lokales Archiv verschieben |
|  D | `"Vo3lk3r Doctor Report.html"` | KEEP_LOCAL | Lokaler Report/Artefakt. | lokal behalten oder archivieren |
| ?? | `.env.digistore24` | KEEP_LOCAL_SENSITIV | Umgebungsgeheimnisse/Token-Risiko. | lokal behalten; nie committen |
| ?? | `.env.secrets.local` | KEEP_LOCAL_SENSITIV | Umgebungsgeheimnisse/Token-Risiko. | lokal behalten; nie committen |
| ?? | `config/` | MANUELL_SENSITIV | System-/Konfigdaten; unbekannte Sensitivität. | inhaltlich prüfen, dann gezielt whitelisten |
| ?? | `dashboard/frontend/.env` | KEEP_LOCAL_SENSITIV | Umgebungsgeheimnisse/Token-Risiko. | lokal behalten; nie committen |
| ?? | `input/` | MANUELL_SENSITIV | System-/Konfigdaten; unbekannte Sensitivität. | inhaltlich prüfen, dann gezielt whitelisten |
| ?? | `models/` | MANUELL_SENSITIV | System-/Konfigdaten; unbekannte Sensitivität. | inhaltlich prüfen, dann gezielt whitelisten |
| ?? | `ops/system_stack/` | MANUELL_SENSITIV | System-/Konfigdaten; unbekannte Sensitivität. | inhaltlich prüfen, dann gezielt whitelisten |
| ?? | `repro_json.py` | MANUELL_REVIEW_CODE | Utility-Script; Thema sensibel, aber ggf. nützlich. | Code review, dann ggf. separater Clean-PR |
| ?? | `scripts/generate_secrets_hygiene_report.py` | MANUELL_REVIEW_CODE | Utility-Script; Thema sensibel, aber ggf. nützlich. | Code review, dann ggf. separater Clean-PR |
| ?? | `security_reports/` | KEEP_LOCAL_SENSITIV | Security/OAuth-Kontext; mögliches Secret-Leak-Risiko. | lokal halten, nicht versionieren |
| ?? | `state.json` | KEEP_LOCAL | Laufzeit-/State-Artefakt. | lokal behalten oder lokal ignorieren |
| ?? | `tools/secret_incident_scan.py` | KEEP_LOCAL_SENSITIV | Security/OAuth-Kontext; mögliches Secret-Leak-Risiko. | lokal halten, nicht versionieren |
| ?? | `tools/youtube_oauth_refresh_token.py` | KEEP_LOCAL_SENSITIV | Security/OAuth-Kontext; mögliches Secret-Leak-Risiko. | lokal halten, nicht versionieren |

## Minimal sichere Reihenfolge
1. `.env*` und token/oAuth-nahe Dateien strikt lokal halten.
2. `config/`, `input/`, `models/`, `ops/system_stack/` manuell sichten.
3. Nur nach Sichtung einzelne Pfade in separatem Clean-PR aufnehmen.

## Verbindliche Guardrails
- Kein `git add .`
- Kein Push von `.env*`, Tokens, Keys, Credentials
- Vor Commit: `git status --short` + selektives Staging
