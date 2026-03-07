from datetime import date
from enum import Enum

from pydantic import BaseModel


class PriorityEnum(str, Enum):
    low = "low"
    medium = "medium"
    high = "high"


class TaskBase(BaseModel):
    description: str
    status: str = "open"
    priority: PriorityEnum = PriorityEnum.medium
    due_date: date | None = None
    assignee: str | None = None


class TaskCreate(TaskBase):
    pass


class Task(TaskBase):
    id: int

    class Config:
        orm_mode = True


class UserProfileStats(BaseModel):
    total_tasks: int = 0
    open_tasks: int = 0
    completed_tasks: int = 0
    active_agents: int = 0


class UserProfile(BaseModel):
    username: str
    email: str
    role: str
    last_login: str | None = None
    stats: UserProfileStats = UserProfileStats()
