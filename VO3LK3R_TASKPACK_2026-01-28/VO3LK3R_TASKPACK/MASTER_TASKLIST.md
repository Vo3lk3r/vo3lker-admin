# VO3LK3R – Master Task List (All-In) – 2026-01-28
Ziel: Vollautonomes System für **Monetarisierung + Compliance + Betrieb + Content + Analytics** mit Evidence-First Governance.

---

## 0) Arbeitsmodus / Regeln (immer aktiv)
- [ ] **SSOT-Regel**: Phase/Capabilities/Benchmarks/Evidence sind Quelle der Wahrheit (keine “Verified”-Claims ohne Evidence).
- [ ] **Stop-Rule**: Unsicherheit → Status downgraden + TODO + Evidence-Anforderung (nie raten).
- [ ] **Secrets**: Keys nie in Logs/Prompts/Docs; Rotation + Least Privilege.
- [ ] **Release-Gates**: Keine Publikation/Monetarisierung ohne Compliance + Tracking + Rollback.

**DoD (Definition of Done) für jedes Task-Item:**
- Output/Datei/Artefakt existiert
- Evidence-Link (EVID-xxx) oder TODO “Evidence fehlt”
- Kurztest: “Kann Jan es in 30 Sek erklären & nutzen?”

---

## 1) System Foundation (P0)
### 1.1 Repo & Struktur
- [ ] Ordner-Standard finalisieren: `docs/`, `src/`, `scripts/`, `registers/`, `ops/`, `compliance/`, `revenue/`, `content/`
- [ ] `README.md` Quickstart (1 Seite) + “VO3LK3R in 5 Sätzen”
- [ ] `.env.example` + klare ENV-Variablenliste (ohne Secrets)
- [ ] `docs/quality/doc_integrity_checklist.md` an G0–G6 ausrichten

### 1.2 Evidence-First SSOT
- [ ] `docs/ssot/phase_registry.yml` normalisieren (Planned/Partial/Implemented/Verified)
- [ ] `docs/ssot/capabilities.csv` (Evidence-Spalte: EVID-IDs; Status konsistent)
- [ ] `docs/metrics/benchmarks.yml` Schema komplett (scope/env/N/date/avg/p95/threshold/source)
- [ ] `docs/evidence/manifest.json` (ISO dates, types, repo-relative paths)
- [ ] `docs/evidence/EVIDENCE_INDEX.md` (anklickbare Liste aller EVIDs)

### 1.3 Governance & Audit Trail
- [ ] `policies/` erstellen: `SECRETS_POLICY.md`, `RBAC_POLICY.md`, `DATA_POLICY.md`, `CONTENT_POLICY.md`
- [ ] `registers/audit_log.csv` (who/what/when/why/result/evidence)
- [ ] `registers/changes.md` (human-readable changelog)
- [ ] `registers/risk_register.md` (Risk → Mitigation → Owner → Status)

---

## 2) Security & Access Control (P0)
### 2.1 Secrets & Key Hygiene
- [ ] Secrets-Scanner (pre-commit + CI) aktivieren
- [ ] API-Keys getrennt nach Umgebungen (DEV/STAGE/PROD)
- [ ] Rotation-Plan (monatlich) + “emergency revoke” Ablauf
- [ ] Redaction: Logs/Reports dürfen keine Tokens enthalten

### 2.2 RBAC / Least Privilege
- [ ] `ops/rbac_matrix.csv` (Tool/API → Scope → Allowed actions → Owner)
- [ ] “Dangerous Ops” Liste: Deploy, Payments, Account changes → require human approval token
- [ ] “Read-only Keys” Standard für Abfragen

### 2.3 Threat Model & Incident
- [ ] `SECURITY.md` erweitern: Threat Model, Prompt-Injection, Exfiltration, Supply-Chain
- [ ] `ops/incident_response.md` (Severity, Steps, Contacts, Evidence capture)
- [ ] `ops/security_tests.md` (red-team prompts, dependency audit)

---

## 3) Ops / Betrieb / Stabilität (P0)
### 3.1 Runbooks
- [ ] `ops/runbook_start_stop.md`
- [ ] `ops/runbook_backup_restore.md` (Backup & Restore **TESTED**)
- [ ] `ops/runbook_key_rotation.md`
- [ ] `ops/runbook_incidents.md`

### 3.2 Monitoring & SLO
- [ ] `ops/slo.yml` (Jobs: content publish, checkout, report export)
- [ ] `ops/alerts.yml` (Fail/latency/queue backlog)
- [ ] Health Checks: CPU/RAM/Disk, queue depth, last successful run

### 3.3 Scheduling & Reliability
- [ ] Scheduler definieren (Windows Task Scheduler / cron / GitHub Actions / Cloud)
- [ ] Retry/Backoff + Dead-letter queue für failed jobs
- [ ] Idempotency: keine Doppelpostings / Doppel-Deliveries

---

## 4) Compliance (DE/EU) & Behördenfähigkeit (P0)
### 4.1 Pflichtseiten & Kennzeichnung
- [ ] Impressum (DE) Template + Generator
- [ ] Datenschutzerklärung (DSGVO) – modular (Website/Shop/Newsletter/Tracking)
- [ ] Affiliate-/Werbe-Kennzeichnung Regeln + Standardtexte
- [ ] Cookie/Consent Strategie (minimal & rechtskonform)

### 4.2 DSGVO Operativ
- [ ] VVT (Verzeichnis Verarbeitungstätigkeiten)
- [ ] TOMs (techn./org. Maßnahmen) – realistisch
- [ ] Löschkonzept / Retention Policy
- [ ] Auftragsverarbeiter-Liste (Hoster, Email, Analytics, Shopsystem)

### 4.3 Steuer / Belege / Nachweise
- [ ] Rechnungsworkflow (Eingang/Ausgang) + Belegablage-Standard
- [ ] Einnahmen/Ausgaben-Kategorien (Affiliate, Shop, Digitalprodukte, Ads)
- [ ] Export-Report (monatlich) inkl. Evidence (Belege) für Jobcenter/Steuer

### 4.4 Außenwirkung-Gates
- [ ] “Public Claims Policy”: keine Zusicherungen ohne Evidence
- [ ] “Legal Review Gate”: vor Livegang Shop/Ads/Tracking

---

## 5) Revenue Engine (Monetarisierung) (P0)
### 5.1 Offer Catalog (SSOT)
- [ ] `revenue/offer_catalog.yml`: Produkt, Preis, Zielgruppe, Delivery, Refund, Risiken
- [ ] “Tripwire → Core → Upsell” Mapping definieren
- [ ] Pricing Regeln + Promo Regeln

### 5.2 Funnel & Tracking
- [ ] Funnel-Definition: View → Click → Lead → Sale → Retention
- [ ] UTM Standard + Event Taxonomy (purchase, lead, checkout_start, etc.)
- [ ] KPI Schema (CTR, CVR, AOV, Refund rate, Profit)

### 5.3 Payments & Delivery
- [ ] Checkout-Stack festlegen + Webhooks
- [ ] Digitale Auslieferung (PDF/ZIP) automatisieren + Support-Ablauf
- [ ] Refund/Chargeback Handling Prozess

### 5.4 Experiment Loop
- [ ] A/B Framework (Hypothese → Test → Ergebnis → Decision)
- [ ] Stop/Go Regeln (min N, Zeitfenster, Confidence)
- [ ] `registers/experiments.csv` (Testlog)

---

## 6) Content Engine (P0→P1)
### 6.1 Content Compliance
- [ ] Asset License Registry (Musik/Bilder/Voices) + Quellenpflicht
- [ ] “No-Strike Policy” für YouTube/TikTok (safe assets + disclosure)
- [ ] Prompt Templates: “source-safe”, “no-copyright-risk”

### 6.2 Content Pipeline
- [ ] Nischen-Registry (Channel → niche → audience → offer)
- [ ] Content Calendar (autogen) + Queue (CSV/DB)
- [ ] Scripts → Voice → Video → Upload → Post-Analytics (automatisch)

### 6.3 Plattform-Module
- [ ] YouTube Upload/Meta generator
- [ ] TikTok Upload/Caption generator
- [ ] Shopify Product page generator
- [ ] Digistore24 Produkt/Checkout flows (falls genutzt)

---

## 7) Data/Analytics & Dashboard (P1)
### 7.1 Single KPI Dashboard
- [ ] Dashboard: Revenue, Funnel, Content performance, Ops health, Compliance status
- [ ] Ampeln: Tracking ok, Payment ok, Posting ok, Compliance ok
- [ ] Evidence Widget: letzte EVIDs + letzte Audit Runs

### 7.2 Data Store & ETL
- [ ] Datenspeicher entscheiden (CSV→SQLite→Postgres)
- [ ] ETL: daily metrics pull + normalization
- [ ] Data Quality Checks (missing days, outliers)

---

## 8) Integrationen & Automations (P1)
- [ ] Telegram Ops Bot: alerts, approvals, quick actions
- [ ] GitHub CI: doc integrity gate, tests, secret scan
- [ ] Payment Webhooks → order fulfilment
- [ ] Email provider integration (transactional + newsletter, DSGVO-ready)
- [ ] UTM builder / link shortener (optional)

---

## 9) QA / Testing / Evaluation (P1)
- [ ] Unit tests für SSOT parser & validators
- [ ] End-to-End: “create product → publish → sale → deliver → log evidence”
- [ ] Red-team: prompt injection, data exfiltration
- [ ] Performance: queue throughput, publish jobs

---

## 10) Scaling & Governance vNext (P2)
- [ ] Feature Flags / Release channels
- [ ] Multi-agent orchestration limits + budgets per job
- [ ] Caching / dedupe / batching
- [ ] Observability (tracing spans per workflow)
- [ ] Cost dashboard (LLM spend per channel/workflow)

---

## 11) Behörden- und Nachweis-Exports (P0→P1)
- [ ] Monatsreport Generator (PDF) inkl. Einnahmen/Ausgaben + Belegliste
- [ ] Evidence Pack Export (ZIP): docs + registers + selected EVIDs
- [ ] Aktivitätslog “Was ich gemacht habe” (prüfbar)
- [ ] Fristen-Kalender: Abgaben, Reports, Renewals

---

## 12) Release Plan (30/60/180 Tage)
### 12.1 30 Tage (P0 fertig)
- [ ] SSOT + Evidence + Link Fix + Doc Integrity Gate
- [ ] Secrets/RBAC + Incident/Runbooks
- [ ] Compliance Grundset (Impressum/DSGVO/Affiliate)
- [ ] Offer Catalog + Tracking Taxonomy

### 12.2 60 Tage (P1)
- [ ] Content Pipeline MVP + 1–2 Plattformmodule
- [ ] Dashboard MVP + ETL daily pull
- [ ] E2E sale→deliver→report

### 12.3 180 Tage (P2)
- [ ] Skalierung, Cost control, advanced experiments, multi-channel growth
