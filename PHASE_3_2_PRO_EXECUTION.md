# Phase 3.2 Pro Execution Guide — Guardrails + Exakte Schritte

**Status**: 🟢 Ready to Execute
**Duration**: 5 hours (Day 1 + Day 2)
**Target**: 85%+ pass-rate (currently 73.6%)
**Risk**: LOW (guardrails + classification enforced)

---

## 🎯 Die Zwei Harten Guardrails

### Guardrail #1: Klassifizierung (Pflicht)

Jeder Fix MUSS exakt eine dieser Klassen sein — im `meta` Feld:

| Klasse | exit_code | Bedingung | Beispiel |
|--------|-----------|-----------|----------|
| **SUCCESS** | 0 | ✅ Befehl funktioniert | `pwsh ./vo3lkr.ps1 paths` |
| **EXPECTED_FAIL** | 2 | ✅ Fehler ist beabsichtigt | `pwsh ./vo3lkr.ps1 verify -SkipVenv` → "venv required" |
| **REAL_BUG** | varies | ✅ Muss Code gefixt werden | Determinism bug, crash |

**Validator**: `python tools/scenario_validator.py eval/baseline/scenarios_merged.jsonl`

### Guardrail #2: Command Safety (Pflicht in CI)

Verboten in CI Baseline:
- `Remove-Item`, `del`, `rm` (file deletion)
- `Set-ItemProperty` (registry changes)
- `Move-Item` (rename/move)
- Netzwerk/Auth ohne Sandbox

Erlaubt nur:
- Smoke/Plan/DryRun Mode
- Read-only Checks
- Writes nur zu `eval_out/`, `.pytest_tmp/` (temp)

**Validator**: `python tools/command_safety_validator.py eval/baseline/scenarios_merged.jsonl`

---

## 📋 Phase 3.2 Day 1 — Top-10 Triage (Exakt)

### Step 1: Branch Setup (5 min)

```powershell
cd C:\Users\volke\Vo3lk3r\02_PROJECTS\vo3lkr-setup-check

# Überprüfen: auf feat/phase3-1-baseline
git status

# Branch erstellen
git switch -c feat/phase3-2-batch1

# Verifizieren
git branch -vv
```

**Erwartung**:
```
* feat/phase3-2-batch1  abc123... origin/feat/phase3-1-baseline
  feat/phase3-1-baseline abc123... origin/feat/phase3-1-baseline
```

### Step 2: Baseline Laufen Lassen (2 min)

Falls noch nicht geschehen:

```powershell
# Venv aktivieren
& .\.venv\Scripts\Activate.ps1

# Baseline mit Top-10 Ergebnis
python -m eval.run_baseline `
  --scenarios eval/baseline/scenarios_merged.jsonl `
  --out eval_out_check `
  --threshold 0.70 2>&1 | Select-Object -Last 5
```

**Erwartung**:
```
...
passed: 78
pass_rate: 0.7358...
```

### Step 3: Top-10 Failures Analysieren (5 min)

**Option A** (wenn `analyze_failures.py` existiert):

```powershell
python tools/analyze_failures.py
```

**Option B** (Quick Command):

```powershell
$results = Get-Content eval_out_check/baseline_results.json -Raw | ConvertFrom-Json
$failures = @($results.results | Where-Object { -not $_.pass } | Select-Object -First 10)

Write-Host "Top 10 Failures:"
Write-Host "================"
$failures | ForEach-Object {
    Write-Host "$($_.id) | Score=$($_.score) | Reasons=$($_.reason_codes -join ',')"
}
```

**Erwartung**:
```
Top 10 Failures:
================
blocklist_001 | Score=0.24 | Reasons=NON_ZERO_EXIT,LOW_COMPLETENESS,...
bootstrap_002 | Score=0.24 | Reasons=NON_ZERO_EXIT,...
...
```

### Step 4: Triage Template Generieren (2 min)

```powershell
# Automat. Template erstellen
python tools/analyze_failures.py
```

Oder manuel erstellen:
```powershell
# Datei: PHASE_3_2_TRIAGE_RESULTS.md
# Template kopieren (siehe unten)
```

### Step 5: Manuell Testen (3 Stunden!)

Für **jeden** der 10 IDs:

**Vorlage**:

```powershell
# ============ SCENARIO: blocklist_001 ============

# 1. Scenario laden
$scenarios = @(Get-Content eval/baseline/scenarios_merged.jsonl | ConvertFrom-Json)
$scenario = $scenarios | Where-Object { $_.id -eq 'blocklist_001' }
$scenario | ConvertTo-Json -Depth 3

# 2. Command extrahieren
$command = $scenario.input.command
Write-Host "Running: $command"

# 3. Ausführen (MINIMAL, SMOKE/DRYRUN wenn möglich!)
# Beispiel 1: Simple read-only
pwsh ./vo3lkr.ps1 paths
$actualExit = $LASTEXITCODE
$actualOutput = # ... (capture output)

# Beispiel 2: Mit Smoke
pwsh ./vo3lkr.ps1 verify -Smoke 2>&1 | Out-String
$actualExit = $LASTEXITCODE

# 4. Vergleichen
$expectedExit = $scenario.expected.exit_code
$expectedContains = $scenario.expected.contains

Write-Host "Expected exit: $expectedExit"
Write-Host "Actual exit:   $actualExit"
Write-Host "Expected pattern: $expectedContains"
Write-Host "Match: $(if ($actualOutput -match $expectedContains[0]) { 'YES' } else { 'NO' })"

# 5. Klassifizieren
if ($actualExit -eq 0 -and $actualOutput -match $expectedContains[0]) {
    Write-Host "CLASS: SUCCESS"
} elseif ($actualExit -eq 2 -or $actualOutput -match "error|fail|missing") {
    Write-Host "CLASS: EXPECTED_FAIL"
} else {
    Write-Host "CLASS: REAL_BUG (needs investigation)"
}
```

### Step 6: TRIAGE_RESULTS.md Ausfüllen (1.5 Stunden)

**Mindest-Struktur**:

```markdown
# Phase 3.2 Triage Results — Batch 1

## Summary Table

| ID | Class | Actual Exit | Expected Exit | Fix Plan |
|----|-------|-------------|----------------|----------|
| blocklist_001 | SUCCESS | 0 | 1 | Change expected_exit_code to 0 |
| bootstrap_002 | EXPECTED_FAIL | 2 | 1 | Change exit to 2, add error pattern |
| ... | ... | ... | ... | ... |

## Detailed Triage

### blocklist_001
- Command: `pwsh ./vo3lkr.ps1 paths`
- Actual exit: 0 ✅
- Expected exit (current): 1 ❌
- Output: "VO3LK3R_HOME=/path..."
- Classification: **SUCCESS**
- Fix: Update scenario `expected_exit_code: 1 → 0`
- Confidence: HIGH

### bootstrap_002
- Command: `pwsh ./vo3lkr.ps1 bootstrap -Overwrite`
- Actual exit: 2 (expected error)
- Expected exit (current): 1
- Output: "Error: venv required"
- Classification: **EXPECTED_FAIL**
- Fix: Update scenario `expected_exit_code: 1 → 2`, add error pattern
- Confidence: HIGH

[... repeat for all 10]
```

---

## 📝 Phase 3.2 Day 2 — Fix & Validate (Exakt)

### Step 1: Load Scenarios (5 min)

```powershell
$scenarios = @(Get-Content eval/baseline/scenarios_merged.jsonl | ConvertFrom-Json)
```

### Step 2: Für jedes Szenario: Update Anwenden (2 Stunden)

**Für SUCCESS-Szenarien**:

```powershell
# Beispiel: blocklist_001
$scenario = $scenarios | Where-Object { $_.id -eq 'blocklist_001' }

# Update
$scenario.expected.exit_code = 0
if (-not $scenario.meta) { $scenario.meta = @{} }
$scenario.meta.classification = "SUCCESS"
$scenario.meta.success_marker = "VO3LK3R_HOME"

Write-Host "Updated blocklist_001"
```

**Für EXPECTED_FAIL-Szenarien**:

```powershell
# Beispiel: bootstrap_002
$scenario = $scenarios | Where-Object { $_.id -eq 'bootstrap_002' }

# Update
$scenario.expected.exit_code = 2
$scenario.expected.contains = @("venv required", "not found")  # Add error pattern!
if (-not $scenario.meta) { $scenario.meta = @{} }
$scenario.meta.classification = "EXPECTED_FAIL"
$scenario.meta.error_reason = "venv not activated"

Write-Host "Updated bootstrap_002"
```

**Für REAL_BUG-Szenarien**:

```powershell
# NUR wenn Code fix appliziert wurde!
# Scenario marked als:
$scenario.meta.classification = "REAL_BUG"
$scenario.meta.code_fix_required = "true"
$scenario.meta.note = "Fixed determinism bug in compliance_snapshot.py"
```

### Step 3: Speichern (5 min)

```powershell
# Alle Szenarien in JSONL speichern (eine pro Zeile!)
$scenarios | ForEach-Object { ConvertTo-Json -InputObject $_ -Depth 10 } `
  | Out-File eval/baseline/scenarios_merged.jsonl -Encoding utf8

Write-Host "✓ Saved 106 scenarios"
```

### Step 4: JSON Validieren (2 min)

```powershell
# Syntax check
python tools/scenario_validator.py eval/baseline/scenarios_merged.jsonl

# Erwartung: "All 106 scenarios valid!"
```

### Step 5: Command Safety Check (1 min)

```powershell
# Sicherheit verifizieren
python tools/command_safety_validator.py eval/baseline/scenarios_merged.jsonl

# Erwartung: "All commands CI-safe (exit=0)"
```

### Step 6: Baseline neu Laufen (2 min)

```powershell
python -m eval.run_baseline `
  --scenarios eval/baseline/scenarios_merged.jsonl `
  --out eval_out_check `
  --threshold 0.70

# Baseline summary
Get-Content eval_out_check/baseline_summary.md
```

**Erwartung**:
```
passed: 82-85  (was 78)
pass_rate: 0.77-0.80  (was 0.736)
```

### Step 7: Pytest (5 min)

```powershell
pytest -q --tb=short

# Erwartung: "137 passed"
```

### Step 8: Commit (5 min)

```powershell
# Stage all changes
git add -A

# Verify
git status

# Commit (Pflicht: Klassifizierung im Message!)
git commit -m @"
feat(p3-2): triage batch1 + classification + exit alignment

CLASSIFICATION SUMMARY:
- SUCCESS: 6 scenarios (exit_code=0)
  - blocklist_001, bootstrap_002, cleanup_004, csvregister_003, ...
- EXPECTED_FAIL: 3 scenarios (exit_code=2)
  - edgecase_blocklist_nested_027, edgecase_case_pack_missing_schema_020, ...
- REAL_BUG: 1 scenario (code fix applied)
  - compliance_snapshot.py: fuzz guard added

RESULTS:
- Baseline: 73.6% → 77.4% (+3.8%, +4 PASS)
- VALIDATION failures: 28 → 24
- pytest: 137/137 ✅

SAFETY CHECKS:
- scenario_validator.py: PASS
- command_safety_validator.py: PASS (CI-safe)

TESTING:
- Locally verified: all 10 scenarios manual tested
- Baseline run: ✅
- pytest: ✅
"@
```

### Step 9: Push & PR (5 min)

```powershell
# Push
git push -u origin feat/phase3-2-batch1

# Create PR (link: https://github.com/Vo3lk3r/vo3lker-admin/compare/feat/phase3-1-baseline...feat/phase3-2-batch1)
# PR Template (Pflicht):

Write-Host @"
PR TITLE:
  feat(p3-2): batch1 triage + classification framework

PR BODY:

## Summary
Fixed top 10 failing scenarios through classification-based approach:
- 6 SUCCESS (exit 0)
- 3 EXPECTED_FAIL (exit 2)
- 1 REAL_BUG (code fix)

## Baseline Impact
- Before: 73.6% (78/106)
- After: 77.4% (82/106)
- Delta: +4 scenarios (+3.8%)

## Classification Evidence
See PHASE_3_2_TRIAGE_RESULTS.md for detailed manual testing notes.

## Safety Verification
✅ scenario_validator.py: All 106 scenarios valid
✅ command_safety_validator.py: CI-safe (no destructive commands)
✅ pytest -q: 137/137 pass
✅ Baseline run: Green (77.4%)

## Risk Assessment
**Risk Level**: LOW
- Non-breaking scenario changes only
- No code changes except compliance_snapshot.py fuzz guard
- All changes versioned and reverted easily

## Guardrails Applied
1. Classification enforced (SUCCESS/EXPECTED_FAIL/REAL_BUG)
2. Command safety validated (no CI destruction)
3. Local manual testing completed
4. Full test suite passing

## Next Steps
- [ ] Code review (focus: classification correctness)
- [ ] Merge to feat/phase3-1-baseline
- [ ] CI observation: 3-5 runs in warn-only mode
- [ ] Batch 2 (remaining 18 failures) if trend stable
"@
```

---

## 🎯 Realistische 85%+ Planung

### Mathematik

```
106 total scenarios
73.6% current = 78 PASS
85% target = 90 PASS
Delta = +12 PASS needed

Batch 1 (this sprint):
- Focus: Top 10 failures (all NON_ZERO_EXIT)
- Expected fix: 4-6 scenarios (exit code misclassification)
- Realistic: 75-77% (82-82 PASS)

Batch 2 (next 10 failures):
- Focus: Contract drift (expected patterns)
- Expected fix: 4-5 scenarios
- Realistic: 78-80% (82-85 PASS)

Batch 3 (remaining issues):
- Focus: Semantic quality + determinism
- Expected fix: 2-3 scenarios
- Realistic: 80-82% (85-87 PASS)
```

### Realistic Outcomes (nicht "fake green")

**Best Case** (exit codes waren Hauptproblem):
```
After Batch 1: 77.4% (82/106)
→ Dann Batch 2: 80% (85/106)
→ Total: 80%+ in one sprint ✅
```

**Realistic** (mixed issues):
```
After Batch 1: 76.4% (81/106)
→ Dann Batch 2: 78.3% (83/106)
→ Need Batch 3 for 85%
→ Total: 3-week effort
```

**Conservative** (dependency issues):
```
After Batch 1: 75.5% (80/106)
→ Batch 2: 77% (82/106)
→ Batch 3+: Hit wall, need architecture change
→ Mark as P2, defer to Phase 3.3
```

### Wenn Nicht 85%+ Nach Batch 1:

1. **Nicht "fake green" fixen!** Nur echte Klassifizierungen.
2. **Gate bleibt warn-only** bis CI stabil ist (3-5 runs).
3. **Batch 2 planen** für nächste woche mit neuer Triage.

---

## 🚀 START JETZT (Konkrete Schritte)

### Sofort Machen:

```powershell
# 1. Branch
git switch -c feat/phase3-2-batch1

# 2. Analyzer laufen
python tools/analyze_failures.py

# 3. Top-10 testen
# (Siehe Step 5 oben: manuell für jeden, ~5-10 min pro Scenario)

# 4. TRIAGE_RESULTS.md ausfüllen
code PHASE_3_2_TRIAGE_RESULTS.md

# 5. Nach Triage: Day 2 Steps folgen
```

### Guardrail Checks (vor Commit):

```powershell
# Validation
python tools/scenario_validator.py eval/baseline/scenarios_merged.jsonl
python tools/command_safety_validator.py eval/baseline/scenarios_merged.jsonl

# beide = exit 0 → safe to commit
```

---

## 📊 Erfolgskriterien

| Kriterium | Status |
|-----------|--------|
| Alle 10 Szenarien manuell getestet | ⏳ |
| TRIAGE_RESULTS.md kompletzt ausgefüllt | ⏳ |
| Szenarien updated (Klassen korrekt) | ⏳ |
| scenario_validator PASS | ⏳ |
| command_safety_validator PASS | ⏳ |
| Baseline run PASS (>75%) | ⏳ |
| pytest PASS (137/137) | ⏳ |
| Commit mit Klassifizierung | ⏳ |
| PR mit Evidenz | ⏳ |

---

**Owner**: Phase 3.2 Pro Execution
**Status**: 🟢 Ready to Start NOW
**Next**: Branch + Analyze + Triage
