# Phase12 Cross-Agent SLO Burnrate Tracking

- Generated (UTC): `2026-11-23T16:26:33.020199+00:00`
- Status: `warn`
- Agent Count: `3`
- Critical: `0`
- Warn: `2`
- Errors: `0`

## Agent Levels

| Agent | Owner | Overall | Duration | Retry | Trend | Burn |
|---|---|---|---|---|---|---|
| compliance | Ops Compliance | ok | ok | ok | ok | ok (0.680) |
| content_build | Ops Content | warn | warn | warn | warn | warn (1.000) |
| autopilot | Ops Autopilot | warn | warn | ok | ok | warn (0.842) |

## Escalations

- `content_build` [warn] -> `ops-content` (duration=warn, retry=warn, trend=warn, burn=warn)
- `autopilot` [warn] -> `ops-autopilot` (duration=warn, retry=ok, trend=ok, burn=warn)
