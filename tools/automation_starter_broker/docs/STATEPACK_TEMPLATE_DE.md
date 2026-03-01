# STATEPACK.md (Entwurf)

> Zweck: Context Recovery. Dieses Dokument ist die **einzige Quelle**, um nach Pausen sofort weiterzumachen.

## 0) Meta
- Datum: {{DATE}}
- Modus: Umsetzung
- Gerät: Laptop/Handy (A/B)
- Repo/Workspace: {{REPO_PATH}}
- Letzter Commit: {{GIT_HEAD}}

## 1) Zielbild (SSOT)
- North Star: Vollautonomes KI-System (Vo3lk3r) für Einnahmen + rechtssichere Prozesse.
- Aktiver Fokus: {{ACTIVE_FOCUS}}

## 2) Aktive Automationen (Status)
| Automation | Trigger | Status | Letzte Ausführung | Ergebnis |
|---|---|---:|---|---|
| GH→TG Alerts | GitHub Webhook | {{ON/OFF}} | {{TS}} | {{OK/FAIL}} |
| Secret Scan | Cron | {{ON/OFF}} | {{TS}} | {{OK/FAIL}} |
| Context Recovery | Telegram | {{ON/OFF}} | {{TS}} | {{OK/FAIL}} |

## 3) Offene Blocker (Top 5)
1. {{BLOCKER_1}}
2. {{BLOCKER_2}}
3. {{BLOCKER_3}}
4. {{BLOCKER_4}}
5. {{BLOCKER_5}}

## 4) Letzte Findings
### 4.1 GitHub / CI
- Email-Flut: {{FIX_STATUS}}
- Workflows: {{NOTES}}

### 4.2 Secrets / Keys
- Funde: {{COUNT_TOTAL}}
- Hochrisiko: {{COUNT_HIGH}}
- Kritische Pfade:
  - {{PATH_1}}
  - {{PATH_2}}

## 5) Nächste 3 Aktionen (konkret)
1. {{NEXT_1}}
2. {{NEXT_2}}
3. {{NEXT_3}}

## 6) Artefakte
- KEY_INVENTORY.md: {{PATH}}
- KEY_HEALTH_REPORT.md: {{PATH}}
- CI Logs: {{PATH}}
