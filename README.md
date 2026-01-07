# Vo3lk3r Meta-Governor Pack (v1.0)

Dieses Paket liefert dir eine **drop-in** Grundlage für einen Meta-Governor:
- Spezifikation
- Config (YAML)
- JSON-Schemas
- Prompts
- Minimal-Runner (Python)
- Beispiele

## Quickstart (lokal)
1) Entpacken
2) Konfig liegt in: `meta_governor_config.yaml`
3) Demo ausführen (Python 3.10+):

```bash
python src/meta_governor_runner.py --demo --out ./_out --config meta_governor_config.yaml
```

Dann findest du Reports in:
- `./_out/demo_runs/<case_id>/`

## Integration-Idee
- Lass deinen Orchestrator vor jedem Agent-Run `intake.json` erzeugen
- Dann Meta-Governor laufen lassen → classification/routing/gate
- Wenn gate=true → Review-Paket erzeugen und auf Freigabe warten
