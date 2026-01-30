# 10-Punkte-Aufgabenliste für das Vo3lkr-Projektteam

## 1. Stabilisierung der CI/CD-Pipeline (Priority: High)
- **Aufgabe**: Sicherstellung, dass die `verify`-Pipeline stabil durchläuft und alle erwarteten Artefakte (`VERIFY_SUMMARY.json`, `AUDIT_SUMMARY.json`, `quality_gate_result.json`) generiert.
- **Kriterien**: Exit Code 0, Completion Rate 100% für `verify_001`.
- **Deadline**: Sofort (Bereits erledigt/in Verifizierung).
- **Verantwortlich**: DevOps Engineer / Setup Expert.
- **Ressourcen**: `vo3lkr.ps1`, `eval/runner.py`.
- **Abhängigkeiten**: Keine.
- **Qualitätsstandard**: Alle Artefakte müssen valides JSON sein.
- **Risiken**: Fehlende Berechtigungen im Output-Verzeichnis.
- **Test**: `.\vo3lkr.ps1 verify` in Clean Environment.

## 2. Integration von `src/ingest.py` (Status: Erledigt)
- **Aufgabe**: Implementierung des fehlenden `src/ingest.py` Moduls zur Datenaufnahme.
- **Status**: Erledigt. Modul existiert und ist funktionsfähig.
- **Test**: `python -m src.ingest` läuft fehlerfrei.

## 3. Behebung der rekursiven Duplizierung (Status: In Prüfung/Unbestätigt)
- **Aufgabe**: Analyse und Fix des Problems, bei dem `vo3lkr-setup-check` sich selbst rekursiv in Unterordner kopiert/entpackt.
- **Status**: Aktuell nicht reproduzierbar. Verzeichnisstruktur ist sauber. `backup/` enthält lediglich komprimierte Projekt-Snapshots.
- **Kriterien**: Keine geschachtelten Projektordner mehr nach `bootstrap` oder `statepack` Erstellung.

## 4. Refactoring der PowerShell-Module (Priority: Medium)
- **Aufgabe**: Vollständige Integration von `tools/modules/AuditModule.psm1` in `vo3lkr.ps1` und Entfernung von redundanten Shims (`check.ps1`).
- **Status**: Teilerfolg. `check.ps1` Shim wurde entfernt. Vollständige Integration in `vo3lkr.ps1` steht noch aus.
- **Kriterien**: `Invoke-Audit` nutzt das Modul, keine Hardcoded-Logic im Hauptskript.

## 11. Fehlerbehebung & Stabilisierung (Status: Erledigt)
- **Aufgabe**: Behebung kritischer Laufzeitfehler in Dashboard und MCP-Server.
- **Fixes**:
    - `eval/dashboard.py`: `ZeroDivisionError` in Stress-Automation behoben.
    - `src/mcp_server.py`: Fehlender Import von `get_stress_automation` behoben.
    - `src/config.py`: JSON-Parsing-Konflikt durch Umleitung von Warnungen nach stderr gelöst.
- **Status**: Erledigt. Systemkomponenten sind stabil.

## 5. Implementierung der Semantic Quality Evaluation (Priority: Low/Strategic)
- **Aufgabe**: Aktivierung der Azure OpenAI Integration für `eval/evaluators/semantic_quality.py` (aktuell Fallback-Modus).
- **Kriterien**: `semantic_mode: azure` im Report, Score basiert auf AI-Analyse.
- **Deadline**: T+7 Tage.
- **Verantwortlich**: AI Engineer.
- **Ressourcen**: Azure OpenAI Credentials, `eval/requirements_eval.txt`.
- **Abhängigkeiten**: Azure Budget/Access.
- **Qualitätsstandard**: Latenz < 2s pro Query.
- **Risiken**: Kostenexplosion, API-Throttling.
- **Test**: `python -m eval.run_evaluators --full`.

## 6. Erweiterung der Testabdeckung auf >70% (Priority: Medium)
- **Aufgabe**: Erhöhung der Testabdeckung für Edge Cases und Fehlerbehandlung in allen Agenten.
- **Kriterien**: Pytest Coverage Report zeigt >70% Total Coverage.
- **Deadline**: T+5 Tage.
- **Verantwortlich**: QA Engineer.
- **Ressourcen**: `tests/`.
- **Abhängigkeiten**: Integration `src/ingest.py`.
- **Qualitätsstandard**: Keine Flaky Tests.
- **Risiken**: Aufwand für Mocking externer Services.
- **Test**: `pytest --cov=src`.

## 7. Performance-Optimierung & Monitoring (Priority: Low)
- **Aufgabe**: Etablierung von Performance-Baselines und Alerting bei Regression (P95 Latenz).
- **Kriterien**: `performance_governance` Evaluator warnt bei >1.5x Verlangsamung.
- **Deadline**: T+10 Tage.
- **Verantwortlich**: SRE / DevOps.
- **Ressourcen**: `eval/evaluators/performance_governance.py`.
- **Abhängigkeiten**: Tracing Integration.
- **Qualitätsstandard**: < 5% Overhead durch Monitoring.
- **Risiken**: False Positives bei CI-Schwankungen.
- **Test**: Load-Tests mit künstlicher Latenz.

## 8. Erweiterung der Compliance-Checks (Priority: Medium)
- **Aufgabe**: Hinzufügen von Checks auf "Secret Leaks" und "License Headers" im Compliance Agent.
- **Kriterien**: Build bricht ab bei gefundenen Secrets oder fehlenden Headern.
- **Deadline**: T+6 Tage.
- **Verantwortlich**: Security Engineer.
- **Ressourcen**: `src/compliance_snapshot.py`.
- **Abhängigkeiten**: Keine.
- **Qualitätsstandard**: Keine False Positives bei High-Entropy-Strings.
- **Risiken**: Blockierte Releases durch zu strikte Regeln.
- **Test**: Test-Files mit Dummy-Secrets.

## 9. Dokumentations-Update (Priority: Low)
- **Aufgabe**: Aktualisierung von `AGENTS.md` und `EVALUATORS.md` mit den neuesten Änderungen (z.B. neue Evaluatoren, JSON-Output-Pfade).
- **Kriterien**: Dokumentation stimmt zu 100% mit dem Code überein.
- **Deadline**: T+8 Tage.
- **Verantwortlich**: Technical Writer.
- **Ressourcen**: Alle `.md` Files.
- **Abhängigkeiten**: Abschluss Tasks 1-4.
- **Qualitätsstandard**: Markdown-Linting pass.
- **Risiken**: Veraltete Docs bei schnellen Änderungen.
- **Test**: Review durch Entwickler.

## 10. Finales Release-Packaging (Priority: High)
- **Aufgabe**: Automatisierung der Erstellung eines deploybaren "Statepacks" mit Versionierung und Changelog.
- **Kriterien**: `vo3lkr.ps1 release` erstellt signiertes ZIP.
- **Deadline**: T+14 Tage.
- **Verantwortlich**: Release Manager.
- **Ressourcen**: `tools/make_repo_root_zip.ps1`.
- **Abhängigkeiten**: Alle vorherigen Tasks.
- **Qualitätsstandard**: Reproduzierbare Builds (Binary Identical wenn möglich).
- **Risiken**: Fehlende Dateien im Release-Paket.
- **Test**: Deploy in Staging-Umgebung aus ZIP.
