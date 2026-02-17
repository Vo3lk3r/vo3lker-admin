# CODEX_RUNBOOK — VO3LK3R Ultra

## 1) Einmalig installieren (Repo root)
1) Kopiere die Inhalte dieses ZIP ins Repo-Root (merge/overwrite nur wenn du weißt was du tust).
2) Optional: Inhalte aus `.gitignore.additions.txt` in deine `.gitignore` übernehmen.

## 2) Bootstrap
```bash
chmod +x scripts/bootstrap_vo3lkr_ultra.sh
./scripts/bootstrap_vo3lkr_ultra.sh
```

## 3) Codex Prompt (kurz)
"Folge GLOBAL_WORK_INSTRUCTION.md. Starte mit NEXT_TASK__phase1_observability.md. Implementiere /healthz und /metrics. Passe monitoring/prometheus.yml an. Validieren mit curl. Dokumentiere Changelog."

## 4) Output-Ordner
- reports/  (jede Runde ein Report)
- state/    (task/run state)
- memory/   (snapshots)
