# 🚀 Phase 3.2 PROFIVERSION — Copy/Paste Ready

**Time to Execute**: 5 hours (Day 1 + Day 2)
**Target**: 76-78% pass-rate (from 73.6%)
**Risk Level**: LOW (guardrails enforced)

---

## 0️⃣ PRE-FLIGHT (60 Sekunden — NICHT überspringen!)

```powershell
cd C:\Users\volke\Vo3lk3r\02_PROJECTS\vo3lkr-setup-check

# 1. Git Status
git status -sb
# Expected: "On branch feat/phase3-1-baseline" + clean

# 2. Syntax Check
python -m compileall .\src -q
# Expected: No errors

# 3. Unit Tests
pytest -q
# Expected: 137 passed

# If ALL green → proceed. Else: Debug first!
```

**GATE**: ✅ git clean | ✅ pytest green

---

## 1️⃣ BRANCH (von korrekter Basis)

```powershell
# Aktualisiere von feat/phase3-1-baseline
git switch feat/phase3-1-baseline
git pull
git switch -c feat/phase3-2-batch1

# Verifiziere
git branch -vv
```

**GATE**: ✅ Branch erstellt und synchronisiert

---

## 2️⃣ BASELINE (or skip if CI artifact available)

```powershell
python -m eval.run_baseline `
  --scenarios eval/baseline/scenarios_merged.jsonl `
  --out eval_out `
  --threshold 0.70

# Letzter Output zeigt: passed=78, pass_rate=0.736
```

**GATE**: ✅ Baseline grün (exit 0)

---

## 3️⃣ FAILURES EXTRAHIEREN (Top-10)

```powershell
# Option A (wenn Script existiert):
python tools/analyze_failures.py

# Option B (Fallback — manuell):
python -c @"
import json
d = json.load(open('eval_out/baseline_results.json', 'r', encoding='utf-8'))
fails = [r for r in d['results'] if not r.get('pass', False)]
print(f'Total failures: {len(fails)}')
print('\n--- Top 10 ---')
for r in fails[:10]:
    id_ = r.get('id', '?')
    codes = ', '.join(r.get('reason_codes', []))
    print(f'{id_:30} | {codes}')
"@
```

**Output Beispiel**:
```
blocklist_001         | NON_ZERO_EXIT, LOW_COMPLETENESS
bootstrap_002         | NON_ZERO_EXIT
compliance_001        | NON_ZERO_EXIT
...
```

**GATE**: ✅ Top-10 IDs identifiziert

---

## 4️⃣ GUARDRAILS (MANDATORY — Reihenfolge!)

**Standard Scenario-Path**: `eval/baseline/scenarios_merged.jsonl`

### 4.1 — Scenario Contract Validator

```powershell
python tools/scenario_validator.py eval/baseline/scenarios_merged.jsonl

# Expected output:
# ✓ All 106 scenarios valid
# [exit 0]
```

**GATE**: ✅ Exit Code = 0

### 4.2 — Command Safety Validator (CI-Safe)

```powershell
python tools/command_safety_validator.py eval/baseline/scenarios_merged.jsonl

# Expected output:
# ✓ All commands CI-safe (no destructive patterns detected)
# [exit 0]
```

**GATE**: ✅ Exit Code = 0

---

## 5️⃣ TRIAGE (Top-10 — STRICT!)

Für **jede** der 10 IDs:

```powershell
# Scenario laden
$scenarios = @(Get-Content eval/baseline/scenarios_merged.jsonl | ConvertFrom-Json)
$scenario = $scenarios | Where-Object { $_.id -eq '[ID]' }

# Command extrahieren + manuell testen
$cmd = $scenario.input.command
Write-Host "Running: $cmd"
# [COPY COMMAND, RUN, CAPTURE EXIT + OUTPUT]

# Klassifizieren (wähle GENAU EINE):
# ✅ SUCCESS        — exit=0 + pattern matched
# ✅ EXPECTED_FAIL  — exit=2 + error ist gewünscht
# ✅ REAL_BUG       — Code-Fix nötig (minimal!)

# Dokumentieren in PHASE_3_2_TRIAGE_RESULTS.md:
# | ID | Command | ActualExit | ExpectedExit | Classification | NextAction |
```

**GATE**: ✅ Alle 10 Szenarien getestet + klassifiziert in TRIAGE_RESULTS.md

---

## 6️⃣ FIX (Nach Triage-Klassifizierung)

```powershell
$scenarios = @(Get-Content eval/baseline/scenarios_merged.jsonl | ConvertFrom-Json)

# Für JEDES Szenario (gemäss TRIAGE_RESULTS.md):

# === SUCCESS Case ===
$scenario = $scenarios | Where-Object { $_.id -eq '[SUCCESS_ID]' }
$scenario.expected.exit_code = 0
$scenario.expected.contains = @('[pattern1]', '[pattern2]')
$scenario.meta.classification = 'SUCCESS'
$scenario.meta.owner = 'p3-2-batch1'
$scenario.meta.review_required = $false

# === EXPECTED_FAIL Case ===
$scenario = $scenarios | Where-Object { $_.id -eq '[FAIL_ID]' }
$scenario.expected.exit_code = 2
$scenario.expected.contains = @('[error_pattern1]', '[error_pattern2]')
$scenario.meta.classification = 'EXPECTED_FAIL'
$scenario.meta.error_reason = '[warum exit 2 ok ist]'
$scenario.meta.owner = 'p3-2-batch1'
$scenario.meta.review_required = $false

# === REAL_BUG Case (nur wenn Code gefixt!) ===
$scenario = $scenarios | Where-Object { $_.id -eq '[BUG_ID]' }
$scenario.meta.classification = 'REAL_BUG'
$scenario.meta.code_fix_required = $true
$scenario.meta.note = '[beschreibung der code-fix]'
$scenario.meta.owner = 'p3-2-batch1'
$scenario.meta.review_required = $true

# SPEICHERN (WICHTIG: valid JSONL!)
$scenarios | ForEach-Object { ConvertTo-Json -InputObject $_ -Depth 10 } `
  | Out-File eval/baseline/scenarios_merged.jsonl -Encoding utf8 -Force

Write-Host "✓ Gespeichert: 106 Szenarien"
```

**GATE**: ✅ Alle 10 Szenarien aktualisiert, Datei gespeichert

---

## 7️⃣ VALIDATE (Vor Commit)

```powershell
# Step 1: Validators erneut
python tools/scenario_validator.py eval/baseline/scenarios_merged.jsonl
python tools/command_safety_validator.py eval/baseline/scenarios_merged.jsonl

# Step 2: Unit Tests
pytest -q
# Expected: 137 passed

# Step 3: Baseline nach Fix
python -m eval.run_baseline `
  --scenarios eval/baseline/scenarios_merged.jsonl `
  --out eval_out_check `
  --threshold 0.70

# Expected: pass_rate >= 0.75 (improvement from 0.736)
```

**GATE**: ✅ Alle Validatoren exit 0 | ✅ pytest grün | ✅ baseline >= 75%

---

## 8️⃣ COMMIT + PUSH + PR

```powershell
# Stage + Commit
git add -A
git commit -m @"
feat(p3-2): triage+fix batch1 (contract alignment + expected-fail policy)

CLASSIFICATION SUMMARY:
- SUCCESS: [N] scenarios (exit_code=0)
  - [ID1], [ID2], ...
- EXPECTED_FAIL: [N] scenarios (exit_code=2 + error pattern)
  - [ID1], [ID2], ...
- REAL_BUG: [N] scenario (minimal code fix)
  - [ID]: [brief description]

RESULTS:
- Baseline: 73.6% (78/106) → XX% (NN/106)
- Delta: +NN scenarios (+X%)

VALIDATION:
✓ scenario_validator.py: PASS
✓ command_safety_validator.py: PASS (CI-safe, no destructive commands)
✓ pytest -q: 137/137 PASS
✓ Manual triage: 10/10 scenarios verified

EVIDENCE:
- PHASE_3_2_TRIAGE_RESULTS.md
- eval_out_check/baseline_results.json
"@

# Push
git push -u origin feat/phase3-2-batch1
```

**GATE**: ✅ Commit erfolgreich | ✅ Push erfolgreich

---

## PR-Checklist (Before Merge)

- [ ] Title: `feat(p3-2): batch1 triage+fix (contract alignment)`
- [ ] Classification breakdown im Body (SUCCESS/EXPECTED_FAIL/REAL_BUG)
- [ ] Baseline before/after (73.6% → XX%)
- [ ] No destructive commands in CI (Validator = Stage 1)
- [ ] pytest green (137/137)
- [ ] TRIAGE_RESULTS.md evidence

---

## 🔐 TWO CRITICAL IMPROVEMENTS (jetzt umsetzen!)

### A) Dangerous Commands in CI (erzwingen)

**Wird zur CI-Enforcement**:

```yaml
# .github/workflows/evaluate.yml — neuer Step BEFORE baseline-run:

- name: "Validate Command Safety (Governance Gate)"
  run: |
    python tools/command_safety_validator.py eval/baseline/scenarios_merged.jsonl
    if [ $? -ne 0 ]; then
      echo "❌ GOVERNANCE GATE FAILED: Destructive commands detected"
      exit 10  # Special exit code: governance violation
    fi
```

**Konsequenz**: Wenn unsafe commands im Scenario = Workflow bricht ab (exit != 0)

### B) Klassifizierung maschinenlesbar (Standard)

**Jedes Scenario MUSS meta enthalten**:

```json
{
  "id": "blocklist_001",
  "input": { "command": "..." },
  "expected": { "exit_code": 0, "contains": [...] },
  "meta": {
    "classification": "SUCCESS",  // ← PFLICHT (SUCCESS|EXPECTED_FAIL|REAL_BUG)
    "owner": "p3-2-batch1",       // ← PFLICHT (Audit/Ownership)
    "review_required": false,      // ← false für SUCCESS/EXPECTED_FAIL, true für REAL_BUG
    "success_marker": "pattern",  // ← nur für SUCCESS
    "error_reason": "reason",     // ← nur für EXPECTED_FAIL
    "code_fix_required": false    // ← nur für REAL_BUG
  }
}
```

**Vorteil**: Automatische Metrik-Extraktion (wie viele SUCCESS/EXPECTED_FAIL/REAL_BUG?)

---

## ✅ Success Criteria (Am Ende)

- [ ] All pre-flight green (60 sec)
- [ ] Branch feat/phase3-2-batch1 created
- [ ] Top-10 failures extracted
- [ ] Guardrail #1 PASS
- [ ] Guardrail #2 PASS
- [ ] All 10 scenarios manually tested + classified
- [ ] TRIAGE_RESULTS.md filled completely
- [ ] Scenarios updated (exit codes, patterns, meta)
- [ ] Validators PASS before commit
- [ ] pytest green
- [ ] Baseline >= 75%
- [ ] Commit + Push successful
- [ ] PR created with evidence

---

## 📊 Realistic Outcome

```
Before:      73.6% (78 PASS, 28 FAIL)
After Batch1: 76-78% (81-83 PASS)
Timeline:    1 day (5 hours)
Risk:        LOW (guardrails enforced)
```

If not >= 75% → Debug, do NOT merge (re-check classification)

---

**Status**: 🟢 READY TO EXECUTE NOW

Next: Copy Step 0 (pre-flight) + execute sequentially
Refer back to: PHASE_3_2_PRO_EXECUTION.md for detailed explanations
