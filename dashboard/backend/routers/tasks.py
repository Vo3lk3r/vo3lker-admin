from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from .. import crud, schemas
from ..dependencies import get_db

router = APIRouter(prefix="/tasks", tags=["tasks"])


@router.post("/", response_model=schemas.Task)
def create_task(task: schemas.TaskCreate, db: Session = Depends(get_db)):
    return crud.create_task(db=db, task=task)


@router.get("/", response_model=list[schemas.Task])
def read_tasks(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    return crud.get_tasks(db, skip=skip, limit=limit)


@router.post("/{task_id}/approve", response_model=schemas.Task)
def approve_task(task_id: int, db: Session = Depends(get_db)):
    """Approve a task and signal the orchestrator."""
    task = crud.get_task(db, task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")

    # Update DB status
    updated_task = crud.update_task_status(db, task_id, status="approved")

    # Signal Orchestrator (if running in same process/memory space)
    # Note: In a real distributed system, this would use Redis/Queue.
    # Here we assume the Orchestrator is accessible via a singleton or similar mechanism
    # OR the orchestrator polls the DB.
    # For Phase 5 MVP, we'll assume the Orchestrator will poll or we rely on the DB update.

    return updated_task


@router.post("/{task_id}/reject", response_model=schemas.Task)
def reject_task(task_id: int, db: Session = Depends(get_db)):
    """Reject a task and signal the orchestrator."""
    task = crud.get_task(db, task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")

    return crud.update_task_status(db, task_id, status="rejected")


@router.get("/{task_id}", response_model=schemas.Task)
def read_task(task_id: int, db: Session = Depends(get_db)):
    db_task = crud.get_task(db, task_id=task_id)
    if db_task is None:
        raise HTTPException(status_code=404, detail="Task not found")
    return db_task


@router.put("/{task_id}", response_model=schemas.Task)
def update_task(task_id: int, task: schemas.TaskCreate, db: Session = Depends(get_db)):
    return crud.update_task(db=db, task_id=task_id, task=task)


@router.delete("/{task_id}", response_model=schemas.Task)
def delete_task(task_id: int, db: Session = Depends(get_db)):
    return crud.delete_task(db=db, task_id=task_id)
