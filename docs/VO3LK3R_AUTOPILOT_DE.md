# VO3LK3R AUTOPILOT (DE) - Governance & Telemetry

## Kernlogik
- Deterministisches Routing mit exakt 1 Owner + Support-Array.
- Risk Engine liefert `{ risk, reasons, flags }`.
- Mode C mit Trust-Schwellen aus Policy.
- HIGH nur via Approval-Token und Allowlist.

## Approval
```powershell
pwsh -NoProfile -ExecutionPolicy Bypass -File C:\Users\volke\Vo3lk3r\system_core\router_v2\approve.ps1 -InputText "<input>" -Reason "high-risk request" -ApprovedBy "USER"
```

## Verifikation
- `output\\router_logs\\...\\run.json`
- `output\\trust\\trust_state.json`
- `output\\approvals\\approvals.json`
- `output\\dashboard\\dashboard.html`
