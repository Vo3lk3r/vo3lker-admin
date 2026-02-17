# AGENTS.md (Operational & Executable)

## 🔄 Quickstart
To launch the system or specific agents:
```powershell
# Start the system check
python src/setup_check.py

# Launch the MCP server
python src/mcp_server.py

# Run a specific workflow (Example)
python src/agent_orchestrator.py --workflow example_wf
```

## 🤖 Agent-Roster
| Name | Purpose | Inputs | Outputs | Dependencies | Status | Evidence-Link |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **AgentOrchestrator** | Parallel execution & DAG management | Workflow spec, Initial State | Final State, Traces | SharedStateManager | **Verified** | [EVID-001](docs/evidence/manifest.json) |
| **GoalDecompositionAgent** | Autonomous goal decomposition & DAG generation | High-level Goal | Executable Plan (JSON) | LLM, Capability Registry | **Verified** | [EVID-032](docs/evidence/manifest.json) |
| **LegalNavigatorAgent** | Regulatory & compliance guidance | Legal Query | Compliance Report | MemoryMesh, LLM | **Verified** | [EVID-033](docs/evidence/manifest.json) |
| **FinanceControllerAgent** | Financial oversight & budget auditing | Expense Request | Approval/Denial, Audit Notes | BudgetAuditor, LLM | **Verified** | [EVID-033](docs/evidence/manifest.json) |
| **DevOpsEngineerAgent** | Infrastructure & deployment automation | Tech Request | Deployment Logs, Diagnostics | ConnectorConfig, LLM | **Verified** | [EVID-033](docs/evidence/manifest.json) |
| **ContentProducerAgent** | Content creation & SEO optimization | Content Topic | Platform Drafts, SEO Score | LLM, PromptOps | **Verified** | [EVID-033](docs/evidence/manifest.json) |
| **FunnelBuilderAgent** | Sales funnel & conversion strategy | Marketing Goal | Strategy Plan, Projections | LLM | **Verified** | [EVID-033](docs/evidence/manifest.json) |
| **AdsManagerAgent** | Paid advertising campaign management | Ad Request, Budget | Campaigns, Creative | Google/Meta Connectors | **Verified** | [EVID-033](docs/evidence/manifest.json) |
| **CommunityManagerAgent** | Community engagement & social monitoring | Social Goal | Engagement Score, Replies | YouTube/TikTok Connectors | **Verified** | [EVID-033](docs/evidence/manifest.json) |
| **RevenueIntelligenceAgent** | ROI analysis & revenue forecasting | Metrics, Ad Data | ROI, Projected MRR | Shopify Connector | **Verified** | [EVID-033](docs/evidence/manifest.json) |
| **GeneralistAgent** | Triage & general assistance fallback | Unclassified Query | General Response | LLM | **Verified** | [EVID-033](docs/evidence/manifest.json) |
| **AutopilotAgent** | Automation pipeline execution | Input Path, Output Dir | Action Logs, Exit Code | src/automation.py | **Verified** | [EVID-033](docs/evidence/manifest.json) |
| **ComplianceAgent** | Compliance snapshot generation | Date Range, Output Dir | Audit Snapshot, Zip | src/compliance_snapshot.py | **Verified** | [EVID-033](docs/evidence/manifest.json) |
| **AutonomousToolDiagnosisAgent** | Root cause analysis for tool failures | Error/Log, Context | Diagnosis, Remediation | LLM, Diagnostics | **Verified** | [EVID-042](docs/evidence/manifest.json) |
| **DynamicReconfigAgent** | Dynamic agent reconfiguration | Performance Data | Config Updates | NeuralSynthesisAgent | **Verified** | [EVID-043](docs/evidence/manifest.json) |
| **PredictiveMaintenanceAgent** | System failure prediction | Metrics, Logs | Maintenance Plan | LLM, Monitoring | **Verified** | [EVID-044](docs/evidence/manifest.json) |
| **PurposeDiscoveryAgent** | Agent purpose discovery | Goal, Agent Config | Purpose Statement | LLM, EthicsAligner | **Verified** | [EVID-045](docs/evidence/manifest.json) |
| **SovereigntyAgent** | Sovereignty & autonomy management | Task, Rules | Autonomy Decision | OmegaInterlock | **Verified** | [EVID-046](docs/evidence/manifest.json) |
| **NeuralSynthesisAgent** | Recursive prompt & state synthesis | Agent DNA, Performance Data | Optimized Templates | LLM, SharedState | **Verified** | [EVID-040](docs/evidence/manifest.json) |
| **MultiSwarmOrchestrator** | Multi-swarm lifecycle coordination | Global Goal | Swarm Topologies | NeuralSynthesisAgent | **Verified** | [EVID-041](docs/evidence/manifest.json) |
| **MultiNeuralSynthesisAgent** | Autonomous multi-agent team synthesis | Complex Goal | Specialized Team | LLM, SwarmIntelligence | **Verified** | [EVID-036](docs/evidence/manifest.json) |
| **NASManager** | Neural Architecture Search for agent models | Performance Data | Optimized Model Configs | LLM, Metrics | **Verified** | [EVID-146](docs/evidence/manifest.json) |
| **SkillAcquisitionAgent** | Dynamic agent skill learning | Goal, Missing Skills | New Agent Capabilities | LLM, PromptOps | **Verified** | [EVID-050](docs/evidence/manifest.json) |
| **VerificationAgent** | Output validation & fact-checking | Agent Result | Validation Report | LLM, Search Tools | **Verified** | [EVID-051](docs/evidence/manifest.json) |
| **SmartRetryAgent** | Context-aware failure recovery | Error, Input Data | Corrected Input/Retry | LLM, failure_recovery | **Verified** | [EVID-052](docs/evidence/manifest.json) |
| **AdversarialRedTeamAgent** | Security & adversarial testing | System Target | Attack Vectors, Risks | LLM, Security Tools | **Verified** | [EVID-060](docs/evidence/manifest.json) |
| **AuctionEngine** | Resource & task bidding | Task, Agent Bids | Winning Bidder | EconomicEngine | **Verified** | [EVID-070](docs/evidence/manifest.json) |
| **SelfReflectionAgent** | Deep analysis of user activity & system history | Scope, Time Range | Actionable Insights, Patterns | BlackBox, LLM | **Verified** | [EVID-148](docs/evidence/manifest.json) |
| **DailySummaryAgent** | Holistic daily strategic synthesis & optimization | Time Range | Strategic Report, Next Steps | GitStoryteller, BlackBox | **Verified** | [EVID-152](docs/evidence/manifest.json) |
| **ProactiveOptimizerAgent** | Proactive workflow proposals based on patterns | Reflection Data | Workflow Plan, Proposed Goal | GoalDecompositionAgent | **Verified** | [EVID-155](docs/evidence/manifest.json) |

## 🛡️ Guardrails
- **Budget**: VO3LK3R_PATCH_MAX_MB: 25 MB.
- **Interlocks**: Omega Interlock triggers at drift > 0.70.
- **Throttling**: Active budget control at >80% consumption.

## 💾 IO Contracts & State
- **SSOT Location**: `docs/ssot/`
- **Locking**: Thread-safe via `asyncio.Lock` in `SharedStateManager`.
- **Persistence**: Atomic "Write-then-Move" pattern.
- **Rollback**: Versioned history with checkpoint support.

## 🔗 SSOT Pointers
- **Phase Registry**: [phase_registry.yml](docs/ssot/phase_registry.yml)
- **Capabilities**: [capabilities.csv](docs/ssot/capabilities.csv)
- **Evidence Manifest**: [manifest.json](docs/evidence/manifest.json)
- **Benchmarks**: [benchmarks.yml](docs/metrics/benchmarks.yml)

## 📖 Glossary
- **System-Integrity**: Structural and functional readiness of core modules (e.g., config valid, agents loadable, DB reachable). Measured via `setup_check.py`.
- **Pass-Rate**: Success percentage of specific tasks/evaluations in a given workflow run. Measured via `MasterTestSuite`.
- **Quantum-Resilience (Simulated)**: Experimental encryption layer using standard primitives (AES/SHA3) to simulate future-proof sync protocols. *Disclaimer: This is a simulation/experiment; no guarantee of quantum resistance in production.*
- **P95 Latency**: 95th percentile execution time. Differentiated by scope (Workflow vs Subsystem).

## 📊 Metriken (Operational Context)
- **System Integrity**: 100% (Functional readiness; source: benchmarks.yml)
- **Pass-Rate**: 46.4% (Baseline established; source: benchmarks.yml)
- **Latency (Workflow)**: Avg 31.90s, P95 46.78s (source: benchmarks.yml)
- **Latency (Subsystem)**: P95 0.48s (Mesh-Saves/Atomic Operations; source: benchmarks.yml)

## 🏗️ Singleton-Services
| Name | Purpose | Inputs | Outputs | Dependencies | Status | Evidence-Link |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **BudgetAuditor** | Pre-execution budget verification | Agent Request, Global Caps | Approval/Denial | ResourceArbitrageEngine | **Verified** | [EVID-003](docs/evidence/manifest.json) |
| **OmegaInterlock** | Safety shutdown on drift detection | Alignment Metrics | Kill Signal | ResonanceEngine | **Verified** | [EVID-001](docs/evidence/manifest.json) |
| **QuantumResilienceManager** | State encryption (Simulated) | SharedState | EncryptedState | AES-256-GCM, SHA3 | **Verified** | [EVID-004](docs/evidence/manifest.json) |
| **SubSwarmManager** | Autonomous sub-swarm synthesis | Task Description | Swarm Definition | LLM, NeuralSync | **Verified** | [EVID-132](docs/evidence/manifest.json) |
