from sqlalchemy import Column, Date, Integer, String

from .database import Base


class Task(Base):
    __tablename__ = "tasks"

    id = Column(Integer, primary_key=True, index=True)
    description = Column(String, index=True)
    status = Column(String, default="open")  # open, completed
    priority = Column(String, default="medium")  # low, medium, high
    due_date = Column(Date, nullable=True)
    assignee = Column(String, nullable=True)
