from typing import Any

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from src.memory.manager import get_memory_manager

router = APIRouter(prefix="/memory", tags=["memory"])


class MemoryItem(BaseModel):
    id: str | None = None
    content: str
    metadata: dict[str, Any]
    score: float


@router.get("/search", response_model=list[MemoryItem])
def search_memory(q: str, limit: int = 5):
    """Search vector memory."""
    try:
        manager = get_memory_manager()
        results = manager.search(q, limit=limit)
        return [MemoryItem(id=res.id, content=res.content, metadata=res.metadata, score=res.score) for res in results]
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e)) from e


class AddMemoryRequest(BaseModel):
    text: str
    metadata: dict[str, Any] | None = None


@router.post("/add")
def add_memory(req: AddMemoryRequest):
    manager = get_memory_manager()
    mid = manager.add_memory(req.text, metadata=req.metadata or {"source": "manual_dashboard"})
    return {"id": mid, "status": "added"}
