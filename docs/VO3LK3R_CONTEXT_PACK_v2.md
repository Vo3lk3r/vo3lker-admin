# VO3LK3R_CONTEXT_PACK_v2 (SSOT-ready)

> Ziel: Dieses Dokument ist **Single Source of Truth (SSOT)** für die operative Arbeit.
> Jede „Implemented/Completed“-Aussage muss **reproduzierbar** sein (Datei/Commit/Befehl/Artefakt).
> Wenn kein Beleg existiert: Status = **CLAIM (unverified)**.

---

## 0) Quick Facts
| Feld | Wert |
|---|---|
| Owner | Jan Völker |
| Zeitzone | Europe/Berlin |
| Arbeitsmodus | Laptop (Ausführung) |
| Output-Standard | (1) Kurzfassung (einfach) + (2) Profiversion (druckfertig) |
| Stop-Regel | Stop nur bei klarer Rechts-/Finanz-/Außenwirkungs-Gefahr |

---

## 1) System-Ziel (1 Satz)
**Vollautonomes KI-System zur Solo‑Selbstständigkeit (rechtssichere Dokumente + automatisierte Einnahmen) mit auditierbaren Workflows.**

---

## 2) Repository / Pfade (SSOT)
> TODO: Bitte hier echte Pfade eintragen.

- Workspace Root: `TODO: C:\Users\...\Vo3lk3r\`
- Projekt/Repo Root: `TODO: C:\Users\...\Vo3lk3r\02_PROJECTS\...\`
- Primär-Skript: `vo3lkr.ps1` (Pfad: `TODO:`)
- Output Root (Default): `TODO: ...\05_OUTPUT\`

### 2.1 Datei-Namensschema (SSOT)
- `YYYY-MM-DD__KATEGORIE__BETREFF__vN.ext`
- Beispiel: `2026-01-24__AUTOPILOT__verify-phases__v1.json`

---

## 3) Betriebsmodi (Governance)
### 3.1 Modi
- **Umsetzung (default):** Geld, Behörden, Veröffentlichung, Techbetrieb
- **Ideenmodus:** nur Strukturierung, keine Freigaben ohne Tragfähigkeit

### 3.2 Review-Gates
- ✔ Freigabe
- ↺ Überarbeiten
- ✖ Verwerfen

---

## 4) Operative Commands (Befehle)
> TODO: Sobald Pfade stehen, hier 1:1 Copy‑Paste Befehle eintragen (mit Beispielen).

### 4.1 System-Check (Ist-Zustand)
- `pwsh -File .\vo3lkr.ps1 audit`

### 4.2 Bootstrap / Verify
- `pwsh -File .\vo3lkr.ps1 bootstrap`
- `pwsh -File .\vo3lkr.ps1 verify`

### 4.3 Tests (Phasen / Stress / Adversarial)
- `python .\test_all_phases.py`
- `python .\simulate_extreme_stress_test.py --seed 42` *(empfohlen, falls implementiert)*
- `python .\simulate_adversarial_swarm_behavior.py`

---

## 5) Artefakte / Outputs (Pflicht)
> Jeder Run erzeugt **einen Run-Ordner** + **Summary** + **Manifest/SHA**.

- Run Folder: `TODO: output\autopilot\<RUN_ID>\`
- Summary JSON: `TODO: AUTOPILOT_SUMMARY.json`
- Manifest: `TODO: manifest.json`
- Hashes: `TODO: sha256.txt`
- Logs: `TODO: run.log`

---

## 6) Komponentenstatus (Evidence-first)
> Regel: **Implemented** nur wenn Beleg existiert.

| Komponente | Status | Evidence (Datei/Befehl/Artefakt) |
|---|---|---|
| MultiSwarmOrchestrator | CLAIM (unverified) | TODO |
| MetaReasoningEngine | CLAIM (unverified) | TODO |
| EthicsAlignmentEngine | CLAIM (unverified) | TODO |
| SharedStateManager | CLAIM (unverified) | TODO |
| MemoryManager / ChromaDB | CLAIM (unverified) | TODO |
| MCP Server | CLAIM (unverified) | TODO |
| Dashboard (Streamlit) | CLAIM (unverified) | TODO |

---

## 7) Risiken & harte Stopps (Kern)
### 7.1 Harte Stopps
- Rechtsrisiko: Frist/Behörden/Vertrag/Abmahnung → STOP + Eskalation
- Finanzrisiko: Zahlung/Invest/Bindung → STOP + Eskalation
- Außenwirkung: Veröffentlichung mit Personen/Marke/Behörden → STOP + Eskalation

### 7.2 Soft Risks (Warn-only)
- Performance regressions
- Token/Cost thresholds
- Flaky tests

---

## 8) Minimal-Fragen (max. 10) — um SSOT zu schließen
1) Wo ist dein **Repo-Root-Pfad** (Windows)?
2) Wo liegt dein **Output-Root** (05_OUTPUT)?
3) Wie startest du aktuell **Autopilot** (genauer Befehl)?
4) Welche Dateien sind **echte Implementierung** von Orchestrator/Ethics/Memory (Pfad)?
5) Welche **CI/Tests** laufen stabil (Welche sind flaky)?
6) Welche externen Integrationen sind aktiv (Telegram, GitHub, Airtable)?
7) Welche Dokument-Standards sind Pflicht (DIN 5008, PDF-only, etc.)?
8) Welche Behörden-Themen sind gerade aktiv (WBA/EKS/…)?
9) Welche Monetarisierungs-Pipeline hat Priorität (Affiliate/Shopify/PDF)?
10) Welche Daten dürfen **niemals** verarbeitet/gespeichert werden (DSGVO/Privat)?

---

## 9) Audit-Notiz
Dieses Dokument ist absichtlich „Evidence-first“. Es ersetzt Marketing-/Roadmap-Texte durch belegbare Realität.
