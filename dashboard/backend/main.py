import os
from datetime import datetime
from pathlib import Path

import structlog
import yaml
from fastapi import Depends, FastAPI, HTTPException, Security, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import APIKeyHeader
from prometheus_fastapi_instrumentator import Instrumentator
from sqlalchemy.orm import Session

from src.tracing import setup_tracing

from . import crud, models, schemas
from .database import SessionLocal, engine

# Setup Logging
logger = structlog.get_logger("dashboard-backend")

# Setup Tracing
setup_tracing(service_name="dashboard-backend")

models.Base.metadata.create_all(bind=engine)

app = FastAPI(title="Task Dashboard API")

# Instrument Prometheus
Instrumentator().instrument(app).expose(app)

# Security
api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)


async def verify_api_key(api_key: str = Security(api_key_header)):
    expected_key = os.getenv("VO3LKR_API_KEY")
    if not expected_key:
        return None  # Open access if not configured
    if api_key == expected_key:
        return api_key
    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail="Invalid or missing API Key",
    )


# Allow CORS for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],  # Vite default port
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Dependency
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@app.get("/health")
def health_check():
    """Health check endpoint to verify system status."""
    return {"status": "healthy", "timestamp": datetime.now().isoformat(), "service": "dashboard-backend"}


@app.get("/agents/")
def get_agents():
    """Get list of configured agents and their status."""
    try:
        # dashboard/backend/main.py -> ../../meta_governor_config.yaml
        config_path = Path(__file__).parents[2] / "meta_governor_config.yaml"
        if not config_path.exists():
            return {"error": "Config not found", "path": str(config_path)}

        with open(config_path, encoding="utf-8") as f:
            config = yaml.safe_load(f)

        agents = set()
        routing_map = config.get("routing", {}).get("map", {})
        fallback = config.get("routing", {}).get("fallback", [])

        for _cat, agent_list in routing_map.items():
            for agent in agent_list:
                agents.add(agent)

        for agent in fallback:
            agents.add(agent)

        agent_list = []
        for agent_name in sorted(agents):
            agent_list.append(
                {
                    "name": agent_name,
                    "status": "active",  # Mock status, assuming all configured are active
                    "last_active": datetime.now().isoformat(),
                }
            )

        return agent_list

    except Exception as e:
        logger.error("failed_to_load_agents", error=str(e))
        raise HTTPException(status_code=500, detail=str(e)) from e


@app.post("/tasks/", response_model=schemas.Task)
def create_task(task: schemas.TaskCreate, db: Session = Depends(get_db)):
    return crud.create_task(db=db, task=task)


@app.get("/tasks/", response_model=list[schemas.Task], dependencies=[Depends(verify_api_key)])
def read_tasks(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    tasks = crud.get_tasks(db, skip=skip, limit=limit)
    return tasks


@app.post("/tasks/{task_id}/approve", response_model=schemas.Task, dependencies=[Depends(verify_api_key)])
def approve_task(task_id: int, db: Session = Depends(get_db)):
    task = crud.get_task(db, task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")

    # Transition from pending_approval to open (or in_progress)
    # For now, we assume approval means it's ready to be worked on -> 'open'
    # Or if it was a completed task needing approval?
    # Let's assume the flow is: pending_approval -> open
    return crud.update_task_status(db, task_id, status="open")


@app.get("/profile/", response_model=schemas.UserProfile)
def get_profile(db: Session = Depends(get_db)):
    """Return the current user profile with task statistics."""
    total_tasks = db.query(models.Task).count()
    open_tasks = db.query(models.Task).filter(models.Task.status == "open").count()
    completed_tasks = db.query(models.Task).filter(models.Task.status == "completed").count()

    # Resolve active agent count from config
    active_agents = 0
    try:
        config_path = Path(__file__).parents[2] / "meta_governor_config.yaml"
        if config_path.exists():
            with open(config_path, encoding="utf-8") as f:
                config = yaml.safe_load(f)
            agents: set[str] = set()
            for _cat, agent_list in config.get("routing", {}).get("map", {}).items():
                agents.update(agent_list)
            agents.update(config.get("routing", {}).get("fallback", []))
            active_agents = len(agents)
    except Exception as e:
        logger.warning("failed_to_load_agent_config", error=str(e))

    # Profile data is read from environment variables when available, with
    # sensible defaults for local/single-user deployments.
    username = os.getenv("VO3LKR_PROFILE_USERNAME", "vo3lkr-admin")
    email = os.getenv("VO3LKR_PROFILE_EMAIL", "admin@vo3lkr.local")
    role = os.getenv("VO3LKR_PROFILE_ROLE", "Administrator")

    return schemas.UserProfile(
        username=username,
        email=email,
        role=role,
        last_login=datetime.now().isoformat(),
        stats=schemas.UserProfileStats(
            total_tasks=total_tasks,
            open_tasks=open_tasks,
            completed_tasks=completed_tasks,
            active_agents=active_agents,
        ),
    )


@app.get("/tasks/{task_id}", response_model=schemas.Task)
def read_task(task_id: int, db: Session = Depends(get_db)):
    db_task = crud.get_task(db, task_id=task_id)
    if db_task is None:
        raise HTTPException(status_code=404, detail="Task not found")
    return db_task


@app.put("/tasks/{task_id}", response_model=schemas.Task)
def update_task(task_id: int, task: schemas.TaskCreate, db: Session = Depends(get_db)):
    return crud.update_task(db=db, task_id=task_id, task=task)


@app.delete("/tasks/{task_id}", response_model=schemas.Task)
def delete_task(task_id: int, db: Session = Depends(get_db)):
    return crud.delete_task(db=db, task_id=task_id)
