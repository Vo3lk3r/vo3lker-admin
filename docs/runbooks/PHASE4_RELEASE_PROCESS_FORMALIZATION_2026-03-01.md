# PHASE4_RELEASE_PROCESS_FORMALIZATION_2026-03-01.md

Status: ACTIVE  
Datum: 2026-03-01  
Scope: Phase-4 P4-07 (`Release-Prozess fuer v4.0.0-phase4-ready formalisieren`)

## Ziel

- Reproduzierbarer, governance-konformer Release-Ablauf fuer `v4.0.0-phase4-ready`.
- Klare Trennung zwischen Preflight-Gate, Tagging und Post-Release-Verifikation.

## Verbindlicher Ablauf

1. Preflight-Gate ausfuehren (manuell)
- Workflow: `.github/workflows/phase4-release-preflight.yml`
- Input:
  - `expected_tag = v4.0.0-phase4-ready`
  - `out_prefix = manual`
- Erwartung: Preflight `PASS`

2. Tag erstellen (nur nach PASS)
- Lokal:
  - `git checkout main`
  - `git pull --ff-only`
  - `git tag -a v4.0.0-phase4-ready -m "Phase 4 ready release"`
  - `git push origin v4.0.0-phase4-ready`

3. Release-Pipeline beobachten
- Trigger: `.github/workflows/release.yml` (`on.push.tags: v*`)
- Gate:
  - Tests muessen bestehen
  - Build + Checksums muessen erzeugt werden
  - GitHub Release muss erstellt werden

4. Post-Release-Verifikation
- Release-Asset-Pruefung in GitHub Releases
- Hash-Pruefung gegen `SHA256SUMS`
- Dokumentation:
  - `docs/RELEASE_NOTES_PHASE4_READY_2026-02-28.md`
  - `docs/runbooks/PHASE4_RELEASE_READINESS_2026-02-28.md`

## Governance-Mindestnachweise

- Phase-4 Readiness Report `Status: GO` und `10/10`
- GO-Entscheidung im Ledger (`DEC-2026-02-28-009`)
- Erfolgreicher Preflight-Report (JSON + MD)

## Artefaktpfade

- `reports/phase4/release_preflight/*.json`
- `reports/phase4/release_preflight/*.md`
- `docs/runbooks/PHASE4_RELEASE_READINESS_2026-02-28.md`
- `docs/RELEASE_NOTES_PHASE4_READY_2026-02-28.md`
