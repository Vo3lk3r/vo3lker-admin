# Dashboard API Reference

Base URL: `http://localhost:8000`

## 🔐 Authentication
The API uses **Basic Authentication**.
- **User/Pass**: Configured via `VO3LKR_DASHBOARD_USER` and `VO3LKR_DASHBOARD_PASSWORD`.
- **Default**: `admin` / `admin` (Change in production!)
- **Exclusion**: The `/health` endpoint is publicly accessible.

## 🏥 Health Check
**GET** `/health`
Returns the system status.
```json
{
  "status": "healthy",
  "timestamp": "2026-01-22T10:00:00",
  "service": "dashboard-backend"
}
```

## 🤖 Agents
**GET** `/agents/`
Returns a list of all configured agents and their current status (idle, active, etc.) based on recent activity.

**Response:**
```json
[
  {
    "name": "LegalNavigator",
    "status": "idle",
    "last_active": "2026-01-22T09:45:00"
  },
  {
    "name": "FinanceController",
    "status": "active",
    "last_active": "2026-01-22T10:05:00"
  }
]
```

## 📊 Metrics & Monitoring
**GET** `/system/status`
Returns real-time system resource usage (CPU, RAM, Network).
```json
{
  "cpu_percent": 45.2,
  "ram_percent": 60.1,
  "net_mbps": 120.5,
  "uptime_seconds": 345600,
  "active_terminals": 3
}
```

**GET** `/system/logs`
Returns the last 50 log entries from `STARTUP_LOG.txt` and `vo3lkr.log`.
```json
[
  "[2026-01-22T10:00:01] [INFO] Server started",
  "[2026-01-22T10:00:02] [WARNING] Config missing, using defaults"
]
```

**GET** `/compliance/alerts`
Returns active compliance alerts from `output/alert_history.json`.
```json
[
  {
    "id": "alert-1769072400",
    "rule_id": "patch_size_limit",
    "severity": "high",
    "description": "Patch file exceeds 25MB limit",
    "timestamp": "2026-01-22T10:00:00"
  }
]
```

**GET** `/metrics/eval`
Returns current evaluation metrics (pass rate, mean duration, etc.).
```json
{
  "pass_rate": 85.5,
  "trend_pct": 0.0,
  "mean_duration_ms": 120.5,
  "p95_latency_ms": 0.0
}
```

**GET** `/traces/recent`
Returns the last 50 operation traces from `logs/traces.jsonl`.
```json
[
  {
    "span_id": "a1b2c3d4",
    "name": "run_agent",
    "duration_ms": 150,
    "status": "ok"
  }
]
```

## 📋 Tasks
**GET** `/tasks/`
Returns a list of tasks.
- **Parameters**: `skip` (int, default 0), `limit` (int, default 100)

**POST** `/tasks/`
Create a new task.
```json
{
  "title": "Analyze Case 123",
  "priority": "high",
  "status": "pending"
}
```

**GET** `/tasks/{task_id}`
Get details of a specific task.

**PUT** `/tasks/{task_id}`
Update a task.

**DELETE** `/tasks/{task_id}`
Delete a task.

**POST** `/tasks/{task_id}/approve`
Approve a task (sets status to "open").

---
*For full interactive documentation, visit `/docs` (Swagger UI) when the backend is running.*
