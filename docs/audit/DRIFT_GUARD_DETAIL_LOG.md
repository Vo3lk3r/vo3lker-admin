# DRIFT_GUARD_DETAIL_LOG

Datum: 2026-02-22 18:09:02

## EingÃ¤nge
A  SKILL_AGGREGATION_RUN.md
A  SKILL_PERFORMANCE_DASHBOARD.md
 M config/sovereign_mesh.json
M  docs/audit/DRIFT_GUARD_DETAIL_LOG.md
M  docs/audit/DRIFT_GUARD_RISK.md
M  docs/audit/DRIFT_GUARD_SHORT_REPORT.md
 D input/thumb_topic_001.md


## Klassifikation

Path                                   Class       Reason                         Status
----                                   -----       ------                         ------
input/thumb_topic_001.md               blockierend Pfad auÃŸerhalb Root-Allowlist  D
SKILL_AGGREGATION_RUN.md               blockierend Pfad auÃŸerhalb Root-Allowlist A
SKILL_PERFORMANCE_DASHBOARD.md         blockierend Pfad auÃŸerhalb Root-Allowlist A
config/sovereign_mesh.json             harmlos     Innerhalb erwarteter Bereiche   M
docs/audit/DRIFT_GUARD_DETAIL_LOG.md   harmlos     Innerhalb erwarteter Bereiche  M
docs/audit/DRIFT_GUARD_RISK.md         harmlos     Innerhalb erwarteter Bereiche  M
docs/audit/DRIFT_GUARD_SHORT_REPORT.md harmlos     Innerhalb erwarteter Bereiche  M




## Hinweise/Warnungen
Keine


## Befehle
- git status --short
- (dry-run) git stash push -u -m <name> -- <blocking paths>

## QuarantÃ¤ne
- Stash-Name: -
- Pfade:
-


## Sicherheitsgarantien
- Keine Netzwerkaktion.
- Kein push/merge/rebase/reset/clean.
- Keine Secret-Dateien automatisch ge-stashed.
