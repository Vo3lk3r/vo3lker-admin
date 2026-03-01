# Quality Gate Rollout

## Ziel
Steuert den Übergang von `warn-only` Checks zu `required` Checks ohne harte Brüche.

## Profile
- `baseline`: Nur Kernchecks sind blocking.
- `hardened`: Security/Test/Release-Checks sind zusätzlich blocking.

## Lokal umschalten
```powershell
python tools/apply_check_profile.py --profile baseline
python tools/apply_check_profile.py --profile hardened
```

## Gate lokal ausführen
```powershell
python tools/quality_gate.py --config config/check_rollout.json --base HEAD --head HEAD --out reports/quality_gate
python tools/quality_gate.py --config config/check_rollout.json --base HEAD --head HEAD --out reports/quality_gate --strict
```

## Workflow
`Quality Gate Unified` unterstützt:
- `profile`: `baseline` oder `hardened`
- `strict`: `true`/`false`

Empfehlung:
1. Woche: `profile=baseline`, `strict=false`
2. Woche: `profile=hardened`, `strict=false`
3. Stabil: `profile=hardened`, `strict=true`
