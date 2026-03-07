# Contributing to vo3lker-admin

## Explain changes clearly

Every pull request and commit must include a clear explanation of **what was changed** and **why**.

- **"Was wurde geändert und warum?" section**: Fill in both fields in the PR template. Describe what problem the change solves and which files/components were affected.
- **Commit messages**: Write concise but meaningful commit messages. Use the imperative form (e.g., "Fix audit path resolution") and add a short body when the change is non-trivial.
- **Code comments**: Leave inline comments for any logic that is not immediately obvious to a reviewer.

### PR template fields

| Field | Purpose |
|-------|---------|
| **Geändert** | A bullet list of what was modified (files, behavior, config). |
| **Grund** | Why the change is needed – link to an issue or describe the problem. |
| **Checkliste** | Mandatory checks before requesting review. |

## Development workflow

1. Branch from `main`.
2. Make focused, minimal changes.
3. Run `pwsh ./vo3lkr.ps1 verify` locally before pushing.
4. Open a draft PR early; mark ready for review once the checklist passes.

## Further reading

- [README.md](README.md) – project overview and quick-start
- [TESTING.md](TESTING.md) – how to run the test suite
- [ERROR_HANDLING.md](ERROR_HANDLING.md) – error classes and exit codes
- [docs/EVALUATORS.md](docs/EVALUATORS.md) – evaluation framework
