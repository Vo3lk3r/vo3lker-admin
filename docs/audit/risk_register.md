# Risk Register (Deep Audit)

## HIGH
- Risiko: Intermittente Mirror-Schreibsperren auf Desktop-Ziel.
  - Auswirkung: Unvollständige externe Spiegelung einzelner Status-/Report-Dateien.
  - Mitigation: Retry + Timestamp-Fallback + lokaler Repo-Fallback bereits aktiv.
  - Rest-Risiko: Mittel, solange Desktop-Ziel regelmäßig gelockt wird.

- Risiko: Runtime-Drift in `config/sovereign_mesh.json` bei gleichzeitiger Dirty-Worktree-Sicht.
  - Auswirkung: Operatives Rauschen, potenzielle Fehlinterpretation als manuelle Drift.
  - Mitigation: Runtime-Ignorierpfad aktiv in Guardian.
  - Rest-Risiko: Niedrig bis mittel.

## MED
- Risiko: Pack-Artefakte/Untracked-Verzeichnisse können periodisch Blocker auslösen.
  - Auswirkung: Task-Lauf kann temporär mit Code 1 enden.
  - Mitigation: lokale Excludes und klare Allowlist-Regeln.
  - Rest-Risiko: Niedrig.

- Risiko: Recovery-Prozess ist nicht vollständig als automatisierte Rollback-Kette formalisiert.
  - Auswirkung: Bei komplexen Incidents mehr manueller Aufwand.
  - Mitigation: Incident-Notizen, Audit-Trail, Fallbacks vorhanden.
  - Rest-Risiko: Mittel.

## LOW
- Risiko: Score/Trend-Signale sind teils dateibasiert und nicht zentral aggregiert.
  - Auswirkung: Zusätzliche Sichtprüfung durch Meta Codex nötig.
  - Mitigation: regelmäßige Progress-Reports und Observability-Snapshots.
