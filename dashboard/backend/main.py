import os
from datetime import datetime

import structlog
from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from prometheus_fastapi_instrumentator import Instrumentator

from src.logging_config import configure_logging
from src.tracing import setup_tracing

from . import models
from .database import engine
from .routers import agents, auth, billing, governance, memory, metrics, tasks

# Setup Logging
configure_logging()
logger = structlog.get_logger("dashboard-backend")

# Setup Tracing
setup_tracing(service_name="dashboard-backend")

models.Base.metadata.create_all(bind=engine)

app = FastAPI(title="Task Dashboard API", dependencies=[Depends(auth.get_current_username)])

# Instrument Prometheus
Instrumentator().instrument(app).expose(app)

# Allow CORS for frontend
origins = os.getenv("VO3LKR_CORS_ORIGINS", "http://localhost:5173,http://localhost:5174").split(",")

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,  # Configurable origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include Routers
app.include_router(agents.router)
app.include_router(metrics.router, prefix="/api", tags=["metrics"])
app.include_router(tasks.router)
app.include_router(memory.router)
app.include_router(governance.router)
app.include_router(billing.router)


@app.get("/health")
def health_check():
    """Health check endpoint to verify system status."""
    return {"status": "healthy", "timestamp": datetime.now().isoformat(), "service": "dashboard-backend"}
