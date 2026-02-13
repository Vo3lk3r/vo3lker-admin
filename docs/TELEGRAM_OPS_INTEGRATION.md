# Telegram Ops Integration

## Implemented Modules
- Ops Alerts:
  - `tools/docker_health_6h.ps1` sends Telegram completion status (`OK/FAIL`).
  - `tools/telegram_ops_alert.py` can send custom/summary-based ops alerts.
- Daily Digest:
  - `tools/telegram_daily_digest.ps1`
  - `tools/telegram_send_digest.py`
- Command Bot:
  - `tools/telegram_command_bot.py`
  - Commands: `/status`, `/digest`, `/run qa`, `/run batch`, `/help`
- Approval Workflow:
  - `tools/telegram_approval_request.py` creates request + Telegram prompt.
  - Bot accepts: `A <id>`, `B <id>`, `C <id>`.

## Scheduled Tasks
- `VO3LK3R\Autopilot\Telegram_Command_Bot` (every 5 minutes)
- `VO3LK3R\Autopilot\Telegram_Daily_Digest` (daily)
- Existing docker health tasks also notify automatically.

## Setup / Reinstall
```powershell
pwsh ./tools/setup_telegram_ops.ps1
```

## Remove Tasks
```powershell
pwsh ./tools/setup_telegram_ops.ps1 -Install:$false
```

## Manual Tests
```powershell
pwsh ./tools/telegram_daily_digest.ps1
python tools/telegram_approval_request.py --request-id test_001 --title "Test approval"
python tools/telegram_command_bot.py --once --poll-timeout 2
```

## Security Notes
- Do not print token values in logs.
- Keep `.env` local and untracked.
- Approval actions should remain allowlisted commands only.
- Command-Bot allowlist:
  - `TELEGRAM_ALLOWED_CHAT_IDS=123456789,987654321`
  - If unset, bot falls back to `TELEGRAM_CHAT_ID`.
  - Privileged commands (`/run ...`, `/digest`, `A/B/C <id>`) are blocked for non-allowlisted chats.
