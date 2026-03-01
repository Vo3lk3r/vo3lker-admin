# Quality Gate Incident Playbook

Zweck: Schnelle, kontrollierte Reaktion bei Störungen nach Aktivierung von `hardened + strict`.

## Trigger
- Mehrere PRs blockieren ohne fachlichen Fehler.
- Unerwartete Check-Ausfälle nach Regeländerung.
- Kritische Pipeline-Verzögerung durch Gate-Fehlverhalten.

## Rollen (pro Incident benennen)
- Incident Commander: `<name>`
- Platform Lead: `<name>`
- QA Lead: `<name>`
- Security/Compliance Lead: `<name>`
- Communications Owner: `<name>`

## Severity
- `SEV-1`: Delivery steht (Merge faktisch unmöglich).
- `SEV-2`: Starke Einschränkung, Workaround möglich.
- `SEV-3`: Einzelne Teams/PRs betroffen.

## 0-30 Minuten (Containment)
- [ ] Severity setzen und Incident eröffnen.
- [ ] Betroffene Checks identifizieren (required/warn/strict).
- [ ] Last-known-good Konfiguration erfassen.
- [ ] Kommunikations-Update 1 senden (Impact, Owner, nächstes Update).

## 30-60 Minuten (Stabilisierung)
- [ ] Entscheidung: Hotfix der Regel oder Rollback auf baseline.
- [ ] Bei `SEV-1`: sofort `profile=baseline`, `strict=false`.
- [ ] Reproduktion mit minimalem PR-Fall.
- [ ] Kurzfristigen Mitigation-Plan veröffentlichen.

## 60-120 Minuten (Wiederherstellung)
- [ ] Pipeline auf stabilen Zustand verifizieren.
- [ ] 2-3 Referenz-PRs erneut durchlaufen lassen.
- [ ] Offene False Positives dokumentieren.
- [ ] Kommunikations-Update 2 mit ETA für finalen Fix.

## Entscheidungslogik (Rollback vs Fix)
- Rollback wenn:
  - [ ] keine belastbare Ursache in 30 Min,
  - [ ] `SEV-1` aktiv,
  - [ ] >10% PR-Blockquote durch Gate-Fehler.
- Forward-Fix wenn:
  - [ ] Ursache klar reproduzierbar,
  - [ ] Fix in <30 Min validierbar,
  - [ ] keine kritischen Folgeeffekte.

## Technische Sofort-Kommandos
```powershell
# Profil zurück auf baseline
python tools/apply_check_profile.py --profile baseline

# Gate ohne strict (lokal)
python tools/quality_gate.py --config config/check_rollout.json --base HEAD --head HEAD --out reports/quality_gate

# Gate mit strict (Verifikation)
python tools/quality_gate.py --config config/check_rollout.json --base HEAD --head HEAD --out reports/quality_gate --strict
```

## Kommunikationsformat (intern)
- Status: `SEV-x`
- Impact: `<kurz>`
- Scope: `<betroffene pipelines/teams>`
- Owner: `<name>`
- Next update: `<time UTC>`

## Exit-Kriterien
- [ ] Gate stabil über 3 aufeinanderfolgende PR-Läufe.
- [ ] Keine kritischen False Positives offen.
- [ ] Incident-Review abgeschlossen.
- [ ] Re-Enable-Plan für hardened+strict freigegeben.

## Nachbereitung (48h)
- [ ] Root Cause dokumentiert.
- [ ] Guardrail/Regeltest ergänzt.
- [ ] Playbook angepasst.
- [ ] Entscheidungs-/Governance-Eintrag geloggt (falls erforderlich).
