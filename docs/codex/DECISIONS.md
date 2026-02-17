# Decisions (ADR-lite)

## 20260211-1748-001
- Context: No `docs/codex` SSOT existed.
- Options: (A) ad-hoc notes, (B) full SSOT bootstrap now.
- Decision: Bootstrap full SSOT in `docs/codex`.
- Consequences: Improved auditability and reproducibility; no runtime behavior change.
- Rollback: Remove `docs/codex/*` files if not needed.

## 20260211-1748-002
- Context: Permissions undefined.
- Options: (A) broad autonomy, (B) strict offline with GO-gated code edits.
- Decision: `STRICT_OFFLINE` with GO gate.
- Consequences: Safer execution, slower autonomous fixing.
- Rollback: Update `docs/codex/permissions.md` with approved relaxed profile.
