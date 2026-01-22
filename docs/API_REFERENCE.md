# Dashboard API Reference

Base URL: `http://localhost:8000`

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
Returns a list of all configured agents and their current status.

**Response:**
```json
[
  {
    "name": "LegalNavigator",
    "type": "legal",
    "status": "idle",
    "capabilities": ["case_analysis", "deadline_tracking"]
  },
  {
    "name": "FinanceBot",
    "type": "finance",
    "status": "active",
    "capabilities": ["budget_check"]
  }
]
```

## 📋 Tasks (Future)
**GET** `/tasks/`
Returns a list of active tasks.

**POST** `/tasks/`
Create a new task for an agent.
```json
{
  "title": "Analyze Case 123",
  "agent_id": "legal_1",
  "payload": { ... }
}
```

---
*For full interactive documentation, visit `/docs` (Swagger UI) when the backend is running.*
