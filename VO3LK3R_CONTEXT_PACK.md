# VO3LK3R_CONTEXT_PACK.md

## 0) Quick Facts (SSOT)
| Feld | Wert | Evidence |
|---|---|---|
| Owner | Jan Völker | [VO3LK3R_CONTEXT_PACK_v2.md](file:///c:/Users/volke/Vo3lk3r/02_PROJECTS/vo3lkr-setup-check/VO3LK3R_CONTEXT_PACK_v2.md) |
| Zeitzone | Europe/Berlin | [VO3LK3R_CONTEXT_PACK_v2.md](file:///c:/Users/volke/Vo3lk3r/02_PROJECTS/vo3lkr-setup-check/VO3LK3R_CONTEXT_PACK_v2.md) |
| Arbeitsmodus | Laptop (Windows) | OS-Environment |
| System-Status | Phase 83 (Active) | [AGENTS.md](file:///c:/Users/volke/Vo3lk3r/02_PROJECTS/vo3lkr-setup-check/AGENTS.md) |
| Last Validation | 2026-01-24 | [test_all_phases.py](file:///c:/Users/volke/Vo3lk3r/02_PROJECTS/vo3lkr-setup-check/test_all_phases.py) |

---

## 1) Mission & Ziele
- **Nordstern**: Vollautonomes KI-System zur Solo‑Selbstständigkeit (rechtssichere Dokumente + automatisierte Einnahmen) mit auditierbaren Workflows.
- **Ziele (0–6 Monate)**: Skalierung der Multi-Swarm Orchestrierung und Integration in rechtssichere operative Prozesse.

---

## 2) Repo & Pfade
- **Repo-Root**: `c:\Users\volke\Vo3lk3r\02_PROJECTS\vo3lkr-setup-check`
- **Vo3lkr-Root**: `c:\Users\volke\Vo3lk3r`
- **Output-Root**: `c:\Users\volke\Vo3lk3r\05_OUTPUT`
- **Namensschema**: `YYYY-MM-DD__KATEGORIE__BETREFF__vN.ext`
- **Kritische Entrypoints**:
  - [vo3lkr.ps1](file:///c:/Users/volke/Vo3lk3r/02_PROJECTS/vo3lkr-setup-check/vo3lkr.ps1) (CLI Orchestrator)
  - [neural_synthesis.py](file:///c:/Users/volke/Vo3lk3r/02_PROJECTS/vo3lkr-setup-check/src/agents/neural_synthesis.py) (Swarm Core)

---

## 3) Commands (Copy-Paste)
### Operative Befehle (PowerShell)
- `pwsh -File .\vo3lkr.ps1 audit` (System-Audit & Manifest-Check)
- `pwsh -File .\vo3lkr.ps1 verify` (Dependency & Test Verification)
- `pwsh -File .\vo3lkr.ps1 autopilot` (Autonome Workflow-Ausführung)
- `pwsh -File .\vo3lkr.ps1 start-dashboard` (Streamlit Dashboard starten)

### Tests & Simulationen
- `python .\test_all_phases.py` (Master Test Suite Phasen 1-83)
- `python .\simulate_extreme_stress_test.py` (Resilienz-Validierung unter Last)
- `python .\simulate_adversarial_swarm_behavior.py` (Ethics-Alignment Test)

---

## 4) Artefakte (Outputs)
- **Run Folder**: `output\autopilot\<RUN_ID>\`
- **Summary**: `AUTOPILOT_SUMMARY.json` (wird in jedem Run erzeugt)
- **Portfolio-Daten**: [05_OUTPUT/PORTFOLIO_SCAN/](file:///c:/Users/volke/Vo3lk3r/05_OUTPUT/PORTFOLIO_SCAN/)
- **Reports**: [05_OUTPUT/REPORTS/](file:///c:/Users/volke/Vo3lk3r/05_OUTPUT/REPORTS/)

---

## 5) Komponentenstatus (Evidence-first Tabelle)
| Komponente | Status | Evidence |
|---|---|---|
| MultiSwarmOrchestrator | Implemented | [neural_synthesis.py](file:///c:/Users/volke/Vo3lk3r/02_PROJECTS/vo3lkr-setup-check/src/agents/neural_synthesis.py) |
| MetaReasoningEngine | Implemented | [meta_reasoning.py](file:///c:/Users/volke/Vo3lk3r/02_PROJECTS/vo3lkr-setup-check/src/agents/meta_reasoning.py) |
| EthicsAlignmentEngine | Implemented | [ethics_alignment.py](file:///c:/Users/volke/Vo3lk3r/02_PROJECTS/vo3lkr-setup-check/src/agents/ethics_alignment.py) |
| SharedStateManager | Implemented | [shared_state.py](file:///c:/Users/volke/Vo3lk3r/02_PROJECTS/vo3lkr-setup-check/src/shared_state.py) |
| MemoryManager (ChromaDB) | Implemented | [src/memory/manager.py](file:///c:/Users/volke/Vo3lk3r/02_PROJECTS/vo3lkr-setup-check/src/memory/manager.py) |
| MCP Server | Implemented | [vo3lkr_mcp_meta_governor_server_v1/](file:///c:/Users/volke/Vo3lk3r/02_PROJECTS/vo3lkr-setup-check/vo3lkr_mcp_meta_governor_server_v1/) |
| Dashboard (Streamlit) | Implemented | [eval/dashboard.py](file:///c:/Users/volke/Vo3lk3r/02_PROJECTS/vo3lkr-setup-check/eval/dashboard.py) |
| OptimizationEngine | Implemented | [src/optimization/engine.py](file:///c:/Users/volke/Vo3lk3r/02_PROJECTS/vo3lkr-setup-check/src/optimization/engine.py) |

---

## 6) Governance & Stop-Regeln
- **Harte Stopps**: Rechtsrisiko, Finanzrisiko, unautorisierte Außenwirkung (Personen/Marken).
- **Warn-only**: P95 Latenz-Regressionen (>1.5x), Token-Budget-Überschreitung (>80%), Flaky Tests.

---

## 7) Minimal-Fragen (max. 10)
1. Sollen die `PORTFOLIO_SCAN` Ergebnisse automatisch nach `05_OUTPUT` synchronisiert werden?
2. Ist die `EthicsAlignmentEngine` für spezifische rechtliche Domänen (z.B. Steuerrecht) bereits kalibriert?
3. Welche externen APIs (außer OpenAI/Azure) sind aktuell für den SSOT-Betrieb zwingend erforderlich?

---

## 8) ChangeLog
- **2026-01-24**: Initial SSOT Build (v1.0) - Alle Kernkomponenten und Pfade verifiziert.
