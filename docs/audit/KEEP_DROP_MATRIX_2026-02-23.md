# Keep/Drop-Matrix (lokale Restpfade)

Stand: 2026-02-23 01:46:23

Legende:
- `KEEP_LOCAL`: lokal behalten, nicht pushen
- `QUARANTAENE`: in Stash/Quarantäne halten, optional später sauberer Einzel-PR
- `MANUELL_SENSITIV`: manuelle Sicherheitsentscheidung erforderlich (Secret-/Config-nah)

| Status | Empfehlung | Pfad | Begründung |
|---|---|---|---|
|  D | MANUELL_SENSITIV | `.env` | Secret-/Zugangsnah. Niemals automatisch stagen/commiten/pushen. |
|  M | MANUELL_SENSITIV | `.env.example` | Secret-/Zugangsnah. Niemals automatisch stagen/commiten/pushen. |
|  D | MANUELL_SENSITIV | `SECRETS_POLICY.md` | Secret-/Zugangsnah. Niemals automatisch stagen/commiten/pushen. |
|  D | MANUELL_SENSITIV | `VO3LK3R_EVALPACK_workflows_v2_1/VO3LK3R_EVALPACK_workflows_v2_1/get_token.ps1` | Secret-/Zugangsnah. Niemals automatisch stagen/commiten/pushen. |
|  D | MANUELL_SENSITIV | `VO3LK3R_EVALPACK_workflows_v2_1/VO3LK3R_EVALPACK_workflows_v2_1/token_request.json.template` | Secret-/Zugangsnah. Niemals automatisch stagen/commiten/pushen. |
|  D | QUARANTAENE | `"Vo3lk3r Doctor Report.html"` | Nicht-produktive Drift/Artefakt; in Stash oder lokal isolieren. |
| ?? | QUARANTAENE | `"# VO3LK3R \342\200\224 ABSOLUTE LAST LAYER (1).txt"` | Nicht-produktive Drift/Artefakt; in Stash oder lokal isolieren. |
| ?? | MANUELL_SENSITIV | `.env.digistore24` | Secret-/Zugangsnah. Niemals automatisch stagen/commiten/pushen. |
| ?? | MANUELL_SENSITIV | `.env.secrets.local` | Secret-/Zugangsnah. Niemals automatisch stagen/commiten/pushen. |
| ?? | KEEP_LOCAL | `.hypothesis/` | Lokale Test-/Laufzeit-Artefakte. Lokal behalten oder lokal ignorieren. |
| ?? | KEEP_LOCAL | `.tmp_tests/` | Lokale Test-/Laufzeit-Artefakte. Lokal behalten oder lokal ignorieren. |
| ?? | QUARANTAENE | `".trae/documents/Blindspot Scan & Remediation Plan.md"` | Nicht-produktive Drift/Artefakt; in Stash oder lokal isolieren. |
| ?? | QUARANTAENE | `".trae/documents/Phase 3_ Multi-Agent Orchestration Plan.md"` | Nicht-produktive Drift/Artefakt; in Stash oder lokal isolieren. |
| ?? | QUARANTAENE | `".trae/documents/Phase 5 Execution Plan.md"` | Nicht-produktive Drift/Artefakt; in Stash oder lokal isolieren. |
| ?? | QUARANTAENE | `".trae/documents/Phase 6 Execution Plan.md"` | Nicht-produktive Drift/Artefakt; in Stash oder lokal isolieren. |
| ?? | QUARANTAENE | `"Final Core/"` | Nicht-produktive Drift/Artefakt; in Stash oder lokal isolieren. |
| ?? | QUARANTAENE | `Loop/` | Nicht-produktive Drift/Artefakt; in Stash oder lokal isolieren. |
| ?? | QUARANTAENE | `backups/snapshot_20260128_024300/` | Nicht-produktive Drift/Artefakt; in Stash oder lokal isolieren. |
| ?? | MANUELL_SENSITIV | `config/` | Konfig-/Systemdaten; erst manuell prüfen, dann gezielt entscheiden. |
| ?? | KEEP_LOCAL | `core_test_results.log` | Lokale Test-/Laufzeit-Artefakte. Lokal behalten oder lokal ignorieren. |
| ?? | MANUELL_SENSITIV | `dashboard/frontend/.env` | Secret-/Zugangsnah. Niemals automatisch stagen/commiten/pushen. |
| ?? | QUARANTAENE | `"doc sync engine/"` | Nicht-produktive Drift/Artefakt; in Stash oder lokal isolieren. |
| ?? | QUARANTAENE | `docs/agents/` | Doku-Drift außerhalb sauberem PR-Fluss; bei Bedarf separat in Clean-Branch. |
| ?? | QUARANTAENE | `docs/audit/` | Doku-Drift außerhalb sauberem PR-Fluss; bei Bedarf separat in Clean-Branch. |
| ?? | QUARANTAENE | `docs/workflows/` | Doku-Drift außerhalb sauberem PR-Fluss; bei Bedarf separat in Clean-Branch. |
| ?? | MANUELL_SENSITIV | `input/` | Konfig-/Systemdaten; erst manuell prüfen, dann gezielt entscheiden. |
| ?? | KEEP_LOCAL | `logs/` | Lokale Test-/Laufzeit-Artefakte. Lokal behalten oder lokal ignorieren. |
| ?? | MANUELL_SENSITIV | `memory_stack/` | Konfig-/Systemdaten; erst manuell prüfen, dann gezielt entscheiden. |
| ?? | MANUELL_SENSITIV | `models/` | Konfig-/Systemdaten; erst manuell prüfen, dann gezielt entscheiden. |
| ?? | MANUELL_SENSITIV | `ops/system_stack/` | Konfig-/Systemdaten; erst manuell prüfen, dann gezielt entscheiden. |
| ?? | QUARANTAENE | `repro_json.py` | Nicht-produktive Drift/Artefakt; in Stash oder lokal isolieren. |
| ?? | MANUELL_SENSITIV | `scripts/generate_secrets_hygiene_report.py` | Secret-/Zugangsnah. Niemals automatisch stagen/commiten/pushen. |
| ?? | MANUELL_SENSITIV | `security_reports/` | Secret-/Zugangsnah. Niemals automatisch stagen/commiten/pushen. |
| ?? | QUARANTAENE | `state.json` | Nicht-produktive Drift/Artefakt; in Stash oder lokal isolieren. |
| ?? | KEEP_LOCAL | `test_orchestrator_error.log` | Lokale Test-/Laufzeit-Artefakte. Lokal behalten oder lokal ignorieren. |
| ?? | QUARANTAENE | `tests/compliance/` | Nicht-produktive Drift/Artefakt; in Stash oder lokal isolieren. |
| ?? | MANUELL_SENSITIV | `tools/secret_incident_scan.py` | Secret-/Zugangsnah. Niemals automatisch stagen/commiten/pushen. |
| ?? | MANUELL_SENSITIV | `tools/youtube_oauth_refresh_token.py` | Secret-/Zugangsnah. Niemals automatisch stagen/commiten/pushen. |
| ?? | QUARANTAENE | `vo3lkr_zero_friction_autopilot_pack_v1_2/` | Nicht-produktive Drift/Artefakt; in Stash oder lokal isolieren. |
| ?? | QUARANTAENE | `youtube_factory/` | Nicht-produktive Drift/Artefakt; in Stash oder lokal isolieren. |
| ?? | QUARANTAENE | `youtube_pipeline/` | Nicht-produktive Drift/Artefakt; in Stash oder lokal isolieren. |

## Sicherheitsregeln (verbindlich)
1. Keine `.env*`, Token-, Key-, Credential-, Password- oder OAuth-Dateien committen/pushen.
2. Kein `git add .`; nur explizite Pfade.
3. Vor jedem Commit: `git status --short` + Secret-Scan auf Zielpfade.
