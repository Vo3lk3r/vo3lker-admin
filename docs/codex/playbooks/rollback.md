# Playbook: Rollback

1. Inspect `git diff` for touched files.
2. Revert specific hunks/files manually.
3. Re-run FAST validation.
4. Document rollback in `00_RUNLOG.md` and `DECISIONS.md`.

Never use destructive git reset/clean commands.
