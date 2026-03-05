# VO3LK3R - Codex Brief (Thin)
Root: C:\Users\volke\Vo3lk3r

Execution pipeline:
Plan -> Guard -> Execute -> Telemetry -> Trust update

Hard rules:
- Root-only operations.
- Secrets folder is forbidden: 01_SYSTEM\SECRETS\*
- Network OFF unless explicit token.
- No destructive actions unless explicit allow + token.

SSOT:
Read: 01_SYSTEM/CONTEXT.md
Policy: 01_SYSTEM/POLICY.md
