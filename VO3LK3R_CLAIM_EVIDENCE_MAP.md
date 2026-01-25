# VO3LK3R_CLAIM_EVIDENCE_MAP (v1)

Quelle(n):
- VO3LK3R_CONTEXT_PACK.md (hochgeladen)
- AGENTS.md (hochgeladen)

Ziel:
- Jede starke Behauptung bekommt eine **Beleg-Anforderung**.
- Ohne Beleg: Status bleibt **CLAIM (unverified)**.

---

## 1) Systemstatus & Validierung

### Claim
„System ist auf Stand Phase 83. Alle Kernkomponenten implementiert und via Extrem‑Stress‑Tests validiert.“
- Evidence needed (mindestens eins):
  - Link auf Test-Run-Artefakt (Summary/Report) + Datum/Seed
  - Befehl + Logauszug (Exit 0) + Output-Pfade
  - CI-Run / GitHub Actions Link (falls existiert)

### Claim
„P95-Resilienz unter Last & Rogue-Tasks validiert.“
- Evidence needed:
  - Stress-Test Report (JSON) mit Metriken (N, P95, Fehlerquote) + reproduzierbarer Seed

---

## 2) Komponenten

### Claim
„MultiSwarmOrchestrator / MetaReasoningEngine / EthicsAlignmentEngine existieren in src/agents/“
- Evidence needed:
  - Dateipfade + Klassen/Exports + Import-Stellen (grep)
  - Minimaler „smoke run“ der diese Klassen instanziert

### Claim
„SharedStateManager thread-safe + rollback support“
- Evidence needed:
  - File path + tests die Rollback beweisen

### Claim
„MemoryManager: Persistentes RAG via ChromaDB“
- Evidence needed:
  - requirements/pyproject entry + init code + local db path + smoke test

---

## 3) Security / Resilience

### Claim
„Stale Lock Detection via PID-Check (Windows & Linux)“
- Evidence needed:
  - Implementierung in vo3lkr.ps1 oder zugehörigem Modul
  - Test: erzeugt stale lock, wird automatisch bereinigt/flagged

### Claim
„Atomic Persistence: Write-then-Move Pattern“
- Evidence needed:
  - Implementierung + test, der Crash-Szenarien abdeckt

---

## 4) Dashboard

### Claim
„Streamlit Control Center für Monitoring/Triggering“
- Evidence needed:
  - app.py / streamlit entry + Start-Befehl + Screenshot/Output

---

## 5) Ergebnis-Definition (Pass/Fail)
- PASS: Evidence vorhanden + reproduzierbar
- WARN: Evidence teilweise, aber nicht reproduzierbar
- FAIL: Keine Evidence

---

## Nächste Aktion
1) Repo-Root nennen
2) Ich generiere automatisch eine Evidence-Tabelle (grep/paths) + schlage Fixes vor
