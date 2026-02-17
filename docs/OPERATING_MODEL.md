# Operating Model: vo3lkr-setup-check

Stand: 2026-02-11

## Ziel
Dieses Dokument definiert ein unternehmensaehnliches Betriebsmodell fuer das Agent-System mit klaren Verantwortungen, Kennzahlen und Freigaberegeln.

## Abteilungen

### 1) Geschaeftsfuehrung / PMO
- Zweck: Zielsteuerung, Priorisierung, Portfolio-Entscheide.
- Agenten: `AgentOrchestrator`, `GoalDecompositionAgent`, `GeneralistAgent`.
- KPIs: Zielerreichung %, Planabweichung, Alter offener Blocker.
- Pflicht-Workflow: Ziel -> Plan -> Ausfuehrung -> Review.
- Freigabe: Manuell bei Strategie-/Prioritaetswechsel.

### 2) Operations / COO
- Zweck: Stabiler Tagesbetrieb, SLA-Einhaltung.
- Agenten: `AutopilotAgent`, `SmartRetryAgent`, `DevOpsEngineerAgent`.
- KPIs: SLA-Quote, MTTR, Erfolgsrate automatischer Runs.
- Pflicht-Workflow: Intake -> Priorisierung -> Run -> Incident Review.
- Freigabe: Auto unter Guardrails, manuell bei kritischen Incidents.

### 3) Engineering / Platform
- Zweck: Codequalitaet, Release-Stabilitaet, Runtime-Haerte.
- Agenten: `DevOpsEngineerAgent`, `AutonomousToolDiagnosisAgent`.
- KPIs: Build-Stabilitaet, Defect-Rate, Deployment-Frequenz.
- Pflicht-Workflow: Change -> Test -> Deploy -> Verify.
- Freigabe: Auto bei Low Risk, manuell bei breaking changes.

### 4) Security / AppSec
- Zweck: Risiko-Reduktion, sichere Defaults.
- Agenten: `AdversarialRedTeamAgent`, `VerificationAgent`, `OmegaInterlock`.
- KPIs: Kritische Findings, Time-to-Fix, Policy-Verstoesse.
- Pflicht-Workflow: Scan -> Finding -> Fix -> Re-Scan.
- Freigabe: Manuell bei High/Critical Risk.

### 5) Legal & Regulatory
- Zweck: Rechts- und Regulierungskonformitaet.
- Agenten: `LegalNavigatorAgent`, `ComplianceAgent`.
- KPIs: Offene Rechtsrisiken, Durchlaufzeit Assessment, Auflagenquote.
- Pflicht-Workflow: Anfrage -> Pruefung -> Auflagen -> Freigabe.
- Freigabe: Immer manuell.

### 6) Finance & Controlling
- Zweck: Budgetkontrolle, Wirtschaftlichkeit, Mittelallokation.
- Agenten: `FinanceControllerAgent`, `RevenueIntelligenceAgent`, `BudgetAuditor`, `AuctionEngine`.
- KPIs: Burn-Rate, ROI, Budgetabweichung, Kosten pro Workflow.
- Pflicht-Workflow: Request -> Budgetcheck -> Execution -> Audit.
- Freigabe: Manuell bei Budgetueberschreitung.

### 7) Accounting & Closing
- Zweck: Buchungsqualitaet, Abschlusssicherheit, Nachweisfuehrung.
- Agenten: `FinanceControllerAgent`, `ComplianceAgent`.
- KPIs: Abschlussdauer, Buchungsfehlerquote, Revisionsfaehigkeit.
- Pflicht-Workflow: Beleg -> Buchung -> Abstimmung -> Monatsabschluss.
- Freigabe: Manuell beim Abschluss.

### 8) Sales & CRM
- Zweck: Pipeline-Aufbau, Forecast, Abschlussquote.
- Agenten: `FunnelBuilderAgent`, `RevenueIntelligenceAgent`, `GeneralistAgent`.
- KPIs: SQL-Rate, Win-Rate, Forecast-Genauigkeit.
- Pflicht-Workflow: Lead -> Qualifizierung -> Angebot -> Abschluss.
- Freigabe: Auto bei Standardangeboten, manuell bei Sonderkonditionen.

### 9) Marketing & Media
- Zweck: Reichweite, Nachfrage, Performance-Kampagnen.
- Agenten: `ContentProducerAgent`, `AdsManagerAgent`, `CommunityManagerAgent`.
- KPIs: CAC, CTR, Conversion-Rate, Engagement-Score.
- Pflicht-Workflow: Briefing -> Content -> Launch -> Performance-Review.
- Freigabe: Manuell bei Brand-/Legal-Risiko.

### 10) Customer Success / Support
- Zweck: Kundenbindung, schnelle Loesung von Problemen.
- Agenten: `GeneralistAgent`, `SmartRetryAgent`, `VerificationAgent`.
- KPIs: First Response Time, Loesungsquote, CSAT.
- Pflicht-Workflow: Ticket -> Triage -> Loesung -> Feedback.
- Freigabe: Auto innerhalb SLA/Runbook, sonst Eskalation manuell.

### 11) Data & BI Governance
- Zweck: Datenqualitaet und verlaessliche Entscheidungsgrundlagen.
- Agenten: `RevenueIntelligenceAgent`, `PredictiveMaintenanceAgent`, `VerificationAgent`.
- KPIs: Datenqualitaetsindex, Report-Latenz, Anomaliequote.
- Pflicht-Workflow: Ingest -> Validierung -> Modell -> Reporting.
- Freigabe: Auto bei validen Daten, manuell bei Anomalien.

### 12) R&D / Autonomy Lab
- Zweck: Neue Faehigkeiten, Experimentation, Optimierung.
- Agenten: `NeuralSynthesisAgent`, `MultiSwarmOrchestrator`, `MultiNeuralSynthesisAgent`, `NASManager`, `SkillAcquisitionAgent`, `PurposeDiscoveryAgent`.
- KPIs: Experiment-Erfolgsquote, Performance-Gewinn, Rollout-Qualitaet.
- Pflicht-Workflow: Hypothese -> Experiment -> Eval -> Rollout.
- Freigabe: Manuell vor produktiver Aktivierung.

## RACI (Kompakt)
Legende: R = Responsible, A = Accountable, C = Consulted, I = Informed

| Bereich | R | A | C | I |
|---|---|---|---|---|
| PMO | AgentOrchestrator | GoalDecompositionAgent | FinanceControllerAgent, LegalNavigatorAgent | Alle Bereiche |
| COO | AutopilotAgent | DevOpsEngineerAgent | SmartRetryAgent, VerificationAgent | PMO |
| Engineering | DevOpsEngineerAgent | AgentOrchestrator | AutonomousToolDiagnosisAgent | COO |
| Security | AdversarialRedTeamAgent | OmegaInterlock | VerificationAgent | PMO, Engineering |
| Legal | LegalNavigatorAgent | ComplianceAgent | VerificationAgent | PMO, Marketing, Finance |
| Finance | FinanceControllerAgent | BudgetAuditor | RevenueIntelligenceAgent, AuctionEngine | PMO |
| Accounting | FinanceControllerAgent | ComplianceAgent | VerificationAgent | Finance |
| Sales | FunnelBuilderAgent | RevenueIntelligenceAgent | GeneralistAgent | PMO, Finance |
| Marketing | ContentProducerAgent | AdsManagerAgent | CommunityManagerAgent, LegalNavigatorAgent | PMO, Sales |
| Support | GeneralistAgent | SmartRetryAgent | VerificationAgent | COO, PMO |
| Data/BI | RevenueIntelligenceAgent | VerificationAgent | PredictiveMaintenanceAgent | PMO, Finance |
| R&D | NeuralSynthesisAgent | MultiSwarmOrchestrator | NASManager, SkillAcquisitionAgent | PMO, Engineering |

## KPI-Definitionen (Mindeststandard)
- SLA-Quote: Anteil erfolgreich innerhalb SLA abgeschlossener Tasks.
- MTTR: Mittlere Zeit von Incident-Erkennung bis Wiederherstellung.
- Burn-Rate: Budgetverbrauch pro Zeitfenster.
- ROI: (Ertrag - Kosten) / Kosten.
- Defect-Rate: Fehler pro Release oder pro 100 Changes.
- Forecast-Genauigkeit: Abweichung Ist vs. Prognose.
- CSAT: Durchschnittliche Kundenzufriedenheit nach Ticketabschluss.
- Datenqualitaetsindex: Vollstaendigkeit, Korrektheit, Aktualitaet als Score.

## Freigabematrix (auto vs. manuell)
- Auto erlaubt:
  - Low-Risk Standardoperationen innerhalb Budget/Policy/SLA.
  - Reproduzierbare Routinejobs ohne externe Rechtswirkung.
- Manuell verpflichtend:
  - Budgetueberschreitungen oder Governance-Drift > definierter Schwelle.
  - Security Findings High/Critical.
  - Rechtliche Bewertungen und verbindliche Compliance-Entscheide.
  - Produktive Aktivierung neuer R&D-Faehigkeiten.

## Erweiterungen (empfohlene naechste Schritte)
1. Abteilungs-spezifische SOP-Dateien in `docs/runbooks/` anlegen.
2. KPI-Dashboard pro Bereich mit einheitlichem Zeitfenster (Tag/Woche/Monat).
3. Eskalationspfade mit klaren Schwellwerten in Policies codieren.
4. Monatsreport-Template fuer PMO/Finance/Legal automatisch generieren.
5. Quartalsweise RACI-Review gegen reale Agent-Leistung etablieren.
