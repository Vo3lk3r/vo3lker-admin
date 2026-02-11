"""FastAPI control API for lightweight health checks."""

from __future__ import annotations

from fastapi import FastAPI

from src.config import settings

app = FastAPI(title="Vo3lk3r Control API", version=settings.mcp_server_version)


@app.get("/health")
def health() -> dict:
    return {
        "status": "ok",
        "service": "vo3lkr-control-api",
        "version": settings.mcp_server_version,
        "env": settings.app_env,
    }


@app.get("/ready")
def ready() -> dict:
    repo_root = str(settings.repo_root)
    ssot_root = str(settings.ssot_root)
    return {
        "status": "ready",
        "repo_root": repo_root,
        "ssot_root": ssot_root,
    }
