---
applyTo: "**/*.py"
---

# Python Engineering Rules (Vo3lk3r)

## 1) Compatibility & Style
- Target Python 3.12.
- Prefer type hints for public functions.
- Prefer standard library over new dependencies.

## 2) Automation and Artifacts
- Scripts must run non-interactively.
- Do not hardcode absolute paths. Use pathlib.Path and repository-relative logic.
- Generated files go into output/ or out/ as per existing conventions.

## 3) Error Handling
- Fail fast with clear error messages.
- Avoid silent exceptions.
- Return non-zero exit codes for CLI tools on failures.

## 4) Testing & Validation
- When changing core logic, add or update a minimal smoke test or validation routine.
- Provide exact commands to validate output (including expected files).
