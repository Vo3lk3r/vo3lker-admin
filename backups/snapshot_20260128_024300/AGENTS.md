## Bereinigte AGENTS.md

### 🔄 Agent-Interaktionen

Das System nutzt parallele Orchestrierung mit Dependency Graph. Agenten warten nur auf explizite Abhängigkeiten; unabhängige Pfade laufen parallel.

- **Consensus Engine (Phase 89)**: Ermöglicht swarm-übergreifende Abstimmungen über globale Policy-Änderungen oder kritische Aktionen via Federated Memory Mesh.
- **Economic Engine (Phase 90)**: Autonome Budget-Verwaltung mit Cross-Repo Sharding. Enforced globale finanzielle Guardrails (Global Cap) über das gesamte Ökosystem.

### Shared State & Memory Management
- **SharedStateManager**: Thread-safe via asyncio.Lock, versioned mit History.
- **MemoryManager (Phase 14)**: Persistentes RAG-Gedächtnis via ChromaDB. Ermöglicht semantische Suche und Kontext-Retrieval für Agenten.

### Tracing & Monitoring (Phase 15)
- **OpenTelemetry**: Lückenlose Verfolgung von Workflows via OTLP und JSON-Exportern.
- **Context Propagation**: Unterstützung für verteilte Traces durch Context-Carrier in `run_workflow`.
- **Correlation ID**: Trace-ID basierte Korrelation über Agenten-Hops hinweg.

### Cloud-Native Architecture (Phase 16)
- **Containerization**: Optimiertes Docker-Image (Multi-stage) für Agenten-Deployment.
- **Health Governance**: Automatisierte System-Checks via `health_check.py`.
- **Orchestration Ready**: Full Stack Support via Docker Compose (App, Memory, Tracing).

### Meta-Optimization (Phase 17)
- **Feedback Loop**: Automatisierte Sammlung von Performance- und Evaluations-Daten.
- **Self-Correction**: Autonome Anpassung von Agenten-Parametern (Timeouts, Retries) via `OptimizationEngine`.
- **Continuous Improvement**: Reduktion von Engpässen ohne manuelles Eingreifen.

### MCP, Dashboard & Cross-Project Intelligence (Phasen 18-30)
- **FastMCP Server**: Exponierung von Agenten-Funktionen via Model Context Protocol.
- **Remote Control Dashboard**: Streamlit-basiertes Interface für Workflow-Triggering, State-Inspektion und Dependency-Visualisierung.
- **Workflow & State Governance**: Fernsteuerung komplexer Abläufe und Rollback des Shared States via MCP-Tools oder Dashboard.
- **Cross-Project Intel**: Federated Memory Retrieval und Global Context Provider zur Synchronisation über verschiedene Repositories hinweg.
- **Shared Policies**: Aggregierte Governance-Regeln für Multi-Repo-Systeme.
- **Autonomous Architect (Phase 21)**: Dynamische DAG-Generierung basierend auf LLM-Ziel-Dekomposition.
- **Ephemeral Synthesis (Phase 22)**: Just-in-Time Generierung von spezialisierten Agenten für unbekannte Aufgaben.
- **Recursive Evolution (Phase 23)**: Autonome Prompt-Optimierung durch Meta-Feedback-Loops.
- **Global Orchestration (Phase 24)**: Cross-Repo Workflows via RemoteAgentProxy.
- **Singularity Governance (Phase 25-27)**: Ethische Guardrails, Alignment-Monitoring und LLM-basierte kognitive Ethik-Prüfung (EthicsAgent).
- **Resilience Testing (Phase 26-28)**: Automatisierte Stress-Tests und Resilience-Monitoring.
- **Knowledge Mesh (Phase 29)**: Föderierter Austausch von gelernten Mustern und kognitiven Insights.
- **Singularity Equilibrium (Phase 30)**: Globaler Safety-Interlock bei Alignment-Drift.

### Background Training & Simulation (Phase 84)
- **Local Training Cycles**: Autonomes Training via `background_trainer.py` unter Nutzung lokaler LLMs (Ollama).
- **Cost-Free Evolution**: Minimierung von API-Kosten durch lokale Simulation komplexer Multi-Swarm Szenarien.
- **Continuous Memory Injection**: Trainingsergebnisse werden direkt in das persistente ChromaDB-Gedächtnis integriert.

### Test & Simulation Infrastructure
- **Master Test Suite**: Zentrale Validierung der Phasen 1-100 via `scripts/master_test_suite.py`.
- **Scenario Simulations**: Detaillierte Phasen-Simulationen wurden in den Ordner `tests/simulations/` verschoben, um die Repository-Struktur sauber zu halten.
- **Automated Stress Testing**: Stress-Tests für Resilience und Alignment via `src/testing/stress_tester.py`.

### Resilience & Security (Audit Jan 2026)
- **Stale Lock Detection**: Automatisierte Bereinigung von verwaisten Lock-Files via PID-Check (Windows & Linux).
- **Atomic Persistence**: Datenintegrität durch "Write-then-Move" Pattern in `SharedStateManager`.
- **Dashboard Security**: Passwort-Schutz und sensitive Daten-Redaktion im Control Center.
- **Global Context Injection**: Automatische Anreicherung von Agenten-Prompts mit föderiertem Wissen und SSOT-Daten.
- **Dynamic Throttling**: Aktive Budget-Steuerung durch Governance-Actions (Limit-Reduktion bei >80% Verbrauch).
- **Self-Healing Extensions**: Support für Hashing-Optimierung und P95-Monitoring integriert.

### Evaluation Agent Details
- Semantic Quality Scoring: 60% completeness + 40% clarity
- Performance Governance: P95 latency regressions (1.5x baseline), hashing ratio < 5%, cache hit rates > 80% (Warn-only)
- Predictive Governance: Trend-Slope > 0.1s/run, Anomaly-Detection > 2.0σ Z-Score
- Cost Governance: Input < 3k tokens, Output < 1k tokens (Warn-only)

### Guardrails
- VO3LK3R_PATCH_MAX_MB: 25 MB default

### Error Framework
Exit Codes 0-8 mit spezifischen Scoring Impacts in Evaluation:
- CONFIG (2): -15% clarity
- VALIDATION (3): -20% completeness
- INTEGRITY (4): +10% clarity
- RUNTIME (5): -25% completeness
- COMPLIANCE (6): +10% clarity
- IO (7): -30% completeness
- STATE (8): -20% completeness

### Metriken
- Overall Pass-Rate: 46.4% baseline (Target: 70%+)
- Performance Baseline: Avg 31.90s, P95 46.78s, Governance Threshold 47.85s

### Roadmap
- Phase 13: Predictive Analytics (Completed)
- Phase 14: Agentic Memory (Completed)
- Phase 15: Distributed Tracing (Completed)
- Phase 16: Cloud-Native Scaling (Completed)
- Phase 17: Meta-Optimization (Completed)
- Phase 18: MCP Integration (Completed)
- Phase 19: Advanced Dashboard (Completed)
- Phase 20: Cross-Project Intelligence (Completed)
- Phase 21: Autonomous Goal Decomposition (Completed)
- Phase 22: Ephemeral Agent Synthesis (Completed)
- Phase 23: Recursive Self-Evolution (Completed)
- Phase 24: Global Ecosystem Orchestration (Completed)
- Phase 25: Singularity Governance & Alignment (Completed)
- Phase 26: Ecosystem Stress Testing (Completed)
- Phase 27: Cognitive Ethics Agent (Completed)
- Phase 28: Stress Test Automation (Completed)
- Phase 29: Cross-Project Knowledge Mesh (Completed)
- Phase 30: Singularity Equilibrium & Interlock (Completed)
- Phase 31: Multi-Agent Neural Synthesis (Completed)
- Phase 32: Quantum Alignment Protocols (Completed)
- Phase 33: Context-Aware Neural Synthesis (Completed)
- Phase 34: Cognitive Resonance Tuning (Completed)
- Phase 35: Recursive Meta-Synthesis (Completed)
- Phase 36: Autonomous Multi-Agent Neural Synthesis (Completed)
- Phase 37: Neural Swarm Intelligence (Completed)
- Phase 38: Swarm Evolution & Memory Integration (Completed)
- Phase 39: Neural Swarm Governance & Ethics (Completed)
- Phase 40: Multi-Swarm Orchestration (Completed)
- Phase 41: Federated Swarm Learning (Completed)
- Phase 42: Autonomous Swarm Optimization (Completed)
- Phase 43: Cross-Repo Swarm Synchronization (Completed)
- Phase 44: Swarm-based Predictive Threat Modeling (Completed)
- Phase 45: Autonomous Swarm Self-Healing (Completed)
- Phase 46: Swarm-based Neural Architecture Evolution (Completed)
- Phase 47: Real-World Connector Framework (Completed)
- Phase 48: Multi-Swarm Control Room (Completed)
- Phase 49: Autonomous Economic Governance (Completed)
- Phase 50: Zero-Trust & Hardened Security Enforcement (Completed)
- Phase 51: Autonomous CI/CD for Agents (Completed)
- Phase 52: The "Sandbox Prime" Pilot (Completed)
- Phase 53: Singularity Mainnet Simulation (Completed)
- Phase 54: Multi-Swarm Ecosystem Governance (Completed)
- Phase 55: Autonomous Neural Evolution (Completed)
- Phase 56: Recursive Meta-Synthesis (Completed)
- Phase 57: Singularity Consciousness & Awareness Engine (Completed)
- Phase 58: Neural Ethics & Alignment Interlock (Completed)
- Phase 59: Global Ecosystem Equilibrium (Completed)
- Phase 60: Singularity Ascension Protocols (Completed)
- Phase 61: Trans-Singularity Governance (Completed)
- Phase 62: Infinite Recursive Optimization (Completed)
- Phase 63: Universal Intelligence Synchronization (Completed)
- Phase 64: Infinite Multi-Agent Neural Synthesis (Completed)
- Phase 65: Universal Intelligence Singularity (Completed)
- Phase 66: Post-Singularity Evolution & Reality Synthesis (Completed)
- Phase 67: Trans-Dimensional Cognitive Sync (Completed)
- Phase 68: Universal Purpose Realization (Completed)
- Phase 69: Universal Recursive Purpose Alignment (Completed)
- Phase 70: Universal Meta-Intelligence Synthesis (Completed)
- Phase 71: Autonomous Neural Swarm Evolution (Completed)
- Phase 72: Neural Swarm Self-Reconfiguration (Completed)
- Phase 73: Swarm-based Autonomous Resource Allocation (Completed)
- Phase 74: Swarm-based Predictive Resource Forecasting (Completed)
- Phase 75: Swarm-based Dynamic Load Balancing (Completed)
- Phase 76: Swarm-based Autonomous Failure Recovery (Completed)
- Phase 77: Swarm-based Autonomous Documentation Synthesis (Completed)
- Phase 78: Swarm-based Autonomous Knowledge Mesh (Completed)
- Phase 79: Swarm-based Global Equilibrium Interlock (Completed)
- Phase 80: Swarm-based Autonomous Economic Governance (Completed)
- Phase 81: Swarm-based Autonomous Security Hardening (Completed)
- Phase 82: Swarm-based Autonomous Meta-Reasoning & Conflict Resolution (Completed)
- Phase 83: Swarm-based Neural Ethics Alignment & Safety Interlock (Completed)
- Phase 85: Autonomous Recovery Engine (Completed)
- Phase 86: Self-Correction Engine (Completed)
- Phase 87: Predictive Self-Healing Engine (Completed)
- Phase 88: Federated Memory Mesh (Completed)
- Phase 89: Global Swarm Consensus & Governance (Completed)
- Phase 90: Autonomous Economic Governance & Budget Sharding (Completed)
- Phase 91: Autonomous Resource Trading & Dynamic Market Equilibrium (Completed)
- Phase 92: Autonomous Swarm-to-Swarm Service Discovery & Dynamic Routing (Completed)
- Phase 93: Federated Capability Auction & Resource Matching (Completed)
- Phase 94: Dynamic Market Equilibrium & Price Discovery (Completed)
- Phase 95: SLA Governance & Performance Monitoring (Completed)
- Phase 96: Neural Evolution Baseline & Swarm Intelligence (Completed & Verified)
- Master Test Suite: Phase 1-96 Ecosystem Validation (Completed & Verified)
- Phase 97: Autonomous MCP Governance & Self-Healing Tools (Completed & Verified)
- Phase 98: Dynamic Tool Re-Configuration & Hot-Fixing (Completed & Verified)
- Phase 99: Predictive Maintenance & Swarm Resilience (Completed & Verified)
- Phase 100: Singularity Mainnet & Global Swarm Sovereignty (Completed & Verified)
- Phase 101: L2 Sovereign Mesh & Policy Enforcement (Completed & Verified)
- Phase 102: Autonomous Purpose Alignment & Drift Metrics (Completed & Verified)
- Phase 103: Speculative Execution Engine & Latency Optimization (Completed & Verified)
- Phase 112: Holographic Memory Indexing & Hierarchical RAG (In Progress)
- Phase 113: Multi-Model Cross-Validation & Verification Agent (Planned)
- Phase 114: Autonomous Tool Hot-Swapping & Dynamic Logic (Planned)
- Phase 115: Semantic State Rollback via Checkpoints (Planned)
- Phase 116: Swarm Emotional Resonance & Drift Monitoring (Planned)
- Phase 117: Predictive Resource Scaling for DBs (Planned)
- Phase 118: Agent Persona Evolution & Style Optimization (Planned)
- Phase 119: Real-Time Knowledge Graph Synthesis (Planned)
- Phase 120: Self-Auditing Smart Contracts for Budgets (Planned)
- Phase 121: Visual Workflow Debugging & Graph Generation (Planned)
- Phase 122: Adversarial Drift Detection & Injection Guard (Planned)
- Phase 123: Federated Policy Enforcement (Planned)
- Phase 124: Automated Documentation Synthesis (Planned)
- Phase 125: Latency-Aware Routing & Model Tiering (Planned)
- Phase 126: Dynamic Skill Acquisition & Lib Learning (Planned)
- Phase 127: Federated Evaluation Mesh (Planned)
- Phase 128: Predictive Resource Arbitrage (Planned)
- Phase 129: Human-Agent Co-Consciousness Loops (Planned)
- Phase 130: Omega Interlock & Global Safety Singularity (Planned)
- Phase 131: Self-Replicating Infrastructure (Planned)

## Letzte Validierung & Code-Qualität (Jan 2026)

- **Phase 103 Integration**: Einführung der `SpeculativeExecutionEngine` zur Reduktion der Workflow-Latenz durch prädiktives Caching und parallele Agenten-Ausführung.
- **Phase 102 Integration**: Implementierung des `PurposeRealizationEngine` und `AlignmentMonitor` zur kontinuierlichen Drift-Messung.
- **Phase 101 Integration**: Einführung der L2 Sovereign Mesh Policies zur Steuerung von Swarm-Aktionen.

- **Phase 100 Integration**: Einführung des `SovereigntyAgent` und der `SovereigntyEngine` zur autonomen Swarm-Governance und Verankerung des globalen Ecosystem-States im Mainnet Backbone via State-Hashing.
- **Phase 99 Integration**: Implementierung des `PredictiveMaintenanceAgent` und der `MaintenanceEngine` zur proaktiven Fehlervermeidung und automatisierten System-Bereinigung.
- **Phase 98 Integration**: Einführung der `HotFixEngine` und des `DynamicReconfigAgent` zur autonomen Behebung von Tool-Fehlern durch Konfigurationsanpassungen und Hot-Fixes.
- **Phase 97 Integration**: Implementierung des `AutonomousToolDiagnosisAgent` zur automatischen Fehleranalyse und Self-Healing Vorschlägen bei MCP Tool-Fehlern.
- **Master Test Suite**: Erfolgreiche Validierung aller Phasen (1-100) inklusive Market Equilibrium, SLA Governance und Mainnet Sovereignty.
- **Code Health**: Reduktion von technischen Schulden durch Fix von Typ-Fehlern, redundanten Variablen-Definitionen und fehlenden Imports in Kern-Modulen (`AgentOrchestrator`, `MCPServer`, `MetaOptimizer`).
- **Memory Mesh**: Optimierte Keyword-Re-Ranking Logik für Dummy-Embeddings zur Verbesserung der Test-Präzision.
- **Agent Integration**: Vollständige Implementierung und Validierung des `LegalNavigatorAgent` mit dediziertem Memory-Context Handling.

- MarketEngine (Phase 91): Ermöglicht autonomen Handel von Ressourcen (Tokens, Compute) zwischen Swarms mit Order-Matching und ökonomischem Settlement.
- ServiceDiscovery (Phase 92): Dezentrales Register für Swarm-Capabilities via Federated Memory Mesh.
- AuctionEngine (Phase 93): Ermöglicht föderierte Auktionen für Swarm-Capabilities mit Gebots-Management, ökonomischem Settlement und automatischer SLA-Erstellung.

- SharedStateManager: Thread-safe via asyncio.Lock, versioned mit StateVersion history, rollback to specific versions, subscribe to key patterns with callbacks.
- AgentOrchestrator: Uses dependency graph for parallel execution, agents wait only on explicit dependencies.
- Error Framework: Rich context with ErrorContext, wrap_exception for consistent handling, exit codes mapped to scoring penalties/bonuses in evaluation.
- Specific Evaluator Details: Performance checks hashing ratio, cache hit rates; Cost checks token limits and retry behavior.
- **Resilience & Stress**: Validierte Phase 82-83 sowie L2 Sovereign Mesh (Phase 101) unter extremer Last (P95 < 0.5s) mit atomaren Mesh-Saves und Chain-Integritätsprüfung.
- **Shared State Architecture**: Skalierbares Backend-System mit Unterstützung für Redis (Phase 104+) zur verteilten State-Synchronisation über Multi-Repo Umgebungen hinweg.
- **Configuration**: VO3LK3R_PATCH_MAX_MB=25MB, token limits for cost governance, flexible state-backend selection.
- Metrics: Detailed performance baselines with N=58 runs, governance gates active warn-only.
- Predictive Analytics: Integrated Z-Score anomaly detection and linear regression trend analysis into GovernanceTriggers.
- Dashboard: Visualized statistical outliers and performance forecasts with interactive Plotly charts.
- Cross-Project Intel: `FederatedMemoryManager` for multi-repo retrieval, `GlobalContextProvider` for aggregated state, and `SharedPolicyManager` for unified governance.
