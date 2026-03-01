from fastapi import FastAPI
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
import hashlib
import re
import datetime

app = FastAPI(title="Vo3lk3r Broker", version="0.1.0")

# --- Models ---
class JobRequest(BaseModel):
    correlation_id: str = Field(..., description="Client-side correlation id")
    intent: str = Field(..., description="github_alerts|secrets_audit|statepack_update|other")
    network: str = Field("OFF", description="OFF|ON")
    args: Dict[str, Any] = Field(default_factory=dict)

class Artifact(BaseModel):
    name: str
    path: str

class JobResult(BaseModel):
    correlation_id: str
    status: str  # ok|fail
    summary_de: str
    artifacts: List[Artifact] = Field(default_factory=list)

# --- Redaction ---
TOKEN_LIKE = re.compile(r"(?i)(api[_-]?key|secret|token|bearer)\s*[:=]\s*([A-Za-z0-9_\-]{12,})")

def redact(text: str) -> str:
    def _sub(m: re.Match) -> str:
        key = m.group(1)
        val = m.group(2)
        fp = hashlib.sha256(val.encode("utf-8")).hexdigest()[:12]
        return f"{key}=<REDACTED sha256:{fp}>"
    text = TOKEN_LIKE.sub(_sub, text)
    return text

@app.get("/health")
def health():
    return {"ok": True, "ts": datetime.datetime.utcnow().isoformat()}

@app.post("/jobs/run", response_model=JobResult)
def run_job(job: JobRequest):
    # NOTE: This is a template. Plug in your real executors here.
    intent = job.intent

    if intent == "github_alerts":
        summary = "GitHub Alerts: Template executed. Wire your GitHub webhook payload + filtering here."
        return JobResult(correlation_id=job.correlation_id, status="ok", summary_de=summary)

    if intent == "secrets_audit":
        summary = "Secrets Audit: Template executed. Call gitleaks/trufflehog locally, generate sanitized report."
        return JobResult(correlation_id=job.correlation_id, status="ok", summary_de=summary)

    if intent == "statepack_update":
        summary = "STATEPACK Update: Template executed. Update docs/STATEPACK.md with latest actions + blockers."
        return JobResult(correlation_id=job.correlation_id, status="ok", summary_de=summary)

    return JobResult(correlation_id=job.correlation_id, status="fail", summary_de=redact("Unknown intent"))
