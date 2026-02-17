# A) OMEGA Architecture Blueprint (Lab-Style, praxisnah)

## Ziel
Entscheidungsqualität über Zeit maximieren (Guided Autonomy).

## 1) 6-Layer Stack
1. Execution (Ausführung): Agenten + Runner
2. Safety (Leitplanken): Gates A/B/C, Not-Aus, Secrets, Change-Budget
3. Decision (Auswahl): Opportunity Score + Constraints + „Top-1 Task“
4. Reflection (Doppelloop): Operativ + Meta (nur Vorschläge)
5. Strategy (Zielhierarchie): North Star Tree + Kill-Switch für Low-Leverage
6. Meta (Selbstverbesserung): Drift/Blindspots + Governance PRs

## 2) Minimal-SSOT (Dateien statt Blackbox)
- state/supervisor_state.json
- reports/daily/* (Top-1, YT-Plan, Reflection)
- reports/weekly/* (Weekly)
- data/candidates.json (Opportunities)
- data/kpi.json (KPIs; später auto)
- policy/* (No-Go, Risk Matrix, Gates)

## 3) Mechaniken, die den Sprung machen
- Constraint-First Scheduling (Gates/Dependencies/Rollback/Telemetry)
- Change Budget (Anti-Chaos): max 5 Dateien/Task; max 2 Tasks/Tag
- Risk Ladder R0–R4; R3/R4 = Gate C
- Proof-of-Work: jeder Task braucht Messpunkt (Revenue/Traffic/Scale)

## 4) Minimal Autonomy Protocol (täglich)
Top-1 wählen → ausführen im Safe Corridor → Reflection → Drift? Kurs korrigieren → Weekly Review.
