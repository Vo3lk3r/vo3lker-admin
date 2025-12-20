---
applyTo: "**/*.ps1,**/*.psm1"
---

# PowerShell Engineering Rules (Vo3lk3r)

## 1) Compatibility
- Target PowerShell 7+.
- Avoid Windows-only assumptions unless required.

## 2) CLI UX Contract
- All public commands must support:
  - -DryRun (no state changes)
  - -Verbose for diagnostics
  - A stable exit code convention (0 success, non-zero failure)
- Do not require interactive prompts by default. If needed, guard behind -Confirm or explicit flags.

## 3) Safety
- Never Remove-Item or overwrite files without:
  - explicit user intent OR a dedicated flag (e.g., -ForceDelete, -Overwrite)
  - a clear warning message
- Validate all paths. Never assume current directory.

## 4) Structure
- Use advanced functions where appropriate.
- Prefer Set-StrictMode -Version Latest for new modules/scripts unless it breaks existing patterns.
- Use try/catch with meaningful error messages. Bubble up failures with throw.

## 5) Logging
- Prefer structured output that can be parsed (key=value lines or JSON where appropriate).
- When producing artifacts, always print the final artifact path(s).
