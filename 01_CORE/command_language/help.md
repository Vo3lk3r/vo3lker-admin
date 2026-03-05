# VO3LK3R Command Language (XOmega12)

## Usage

```text
python .\01_CORE\command_language\vo3lkr_cli.py <command> [target] [--token APPROVE_DESTRUCTIVE_STEP]
```

## Commands

- `status`
  - `vo3lkr status`
  - Shows consolidated system health.
- `run <target>`
  - `vo3lkr run autopilot`
  - Starts a module or engine.
- `stop <target>`
  - `vo3lkr stop dashboard --token APPROVE_DESTRUCTIVE_STEP`
  - Stops a module. Approval token required.
- `restart <target>`
  - `vo3lkr restart dashboard --token APPROVE_DESTRUCTIVE_STEP`
  - Restarts a module. Approval token required.
- `analyze <target>`
  - `vo3lkr analyze system`
  - Routes analysis to System Brain / World / Reality.
- `repair <target>`
  - `vo3lkr repair system`
  - Triggers repair flow for system components.
- `optimize <target>`
  - `vo3lkr optimize system`
  - Triggers optimization recommendations.
- `help`
  - `vo3lkr help`
  - Prints this command list.

## Interactive Mode

```text
python .\01_CORE\command_language\vo3lkr_cli.py
```

Type commands line-by-line (for example `vo3lkr status`), type `exit` to quit.
