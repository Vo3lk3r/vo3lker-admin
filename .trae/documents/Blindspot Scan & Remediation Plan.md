Basierend auf dem umfassenden "Blindspot Scan" habe ich folgende kritischen Bereiche identifiziert und einen Maßnahmenplan erstellt.

### 🔍 Analyse-Ergebnisse (Zusammenfassung)

1.  **🚨 Sicherheits-Blindspot (Kritisch)**:
    *   Die `.env`-Datei (mit Secrets) wird **nicht** von Git ignoriert. Hohes Risiko für Credential-Leaks.
    *   Standard-Passwörter (`admin`/`admin`) sind im Code präsent.

2.  **⚠️ Repository-Integrität (Git-State)**:
    *   Massive Diskrepanz im `tests/`-Ordner. Git meldet Tests als "gelöscht", während sie physisch in neue Unterordner (`tests/core/`, etc.) verschoben wurden, die aber **untracked** sind. Ein `git clean` würde die Testsuite zerstören.

3.  **🛠️ Dependency & Architektur-Drift**:
    *   `pyproject.toml` vs. `requirements.txt`: Wichtige Pakete (`mcp`, `openai`) sind optional definiert, werden aber im Code als Pflicht vorausgesetzt → Crash-Gefahr.
    *   **Meta Governor Fork**: Zwei unterschiedliche Versionen von `meta_governor_runner.py` existieren parallel.

---

### 📋 Vorgeschlagene Tasklist (Plan)

Ich schlage vor, diese Punkte in folgender Reihenfolge abzuarbeiten:

#### Phase 1: Security & Stability (Sofortmaßnahmen)
1.  **Security Hardening**:
    *   `.gitignore` aktualisieren (Add `.env`).
    *   Sicheres `.env.example` Template erstellen.
2.  **Git State Repair**:
    *   Die Umstrukturierung der Tests (`tests/`) korrekt in Git stagen (Add untracked folders, confirm deletions).

#### Phase 2: Dependency & Code Hygiene
3.  **Dependency Governance**:
    *   `pyproject.toml` korrigieren: `mcp`, `openai`, `chromadb` zu Core-Dependencies machen (Sync mit Realität).
    *   `src/mcp_server.py` Import-Logik härten.
4.  **Cleanup & Konsolidierung**:
    *   Duplizierte Tools löschen (`tools/import_audit.py` entfernen, `v2` behalten).
    *   `meta_governor_runner.py` Konflikt lösen (Single Source of Truth in `src/`).
    *   Veraltete Backups (`backups/`) bereinigen.

Soll ich diese Tasklist so übernehmen und mit der Abarbeitung beginnen?
