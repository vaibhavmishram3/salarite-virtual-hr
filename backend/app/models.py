from datetime import datetime
from sqlalchemy import Boolean, Column, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship
from .database import Base

class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(120), nullable=False)
    email = Column(String(255), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    role = Column(String(20), nullable=False, default="hr")
    active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    assigned_tasks = relationship("Task", back_populates="assignee", foreign_keys="Task.assignee_id")

class Task(Base):
    __tablename__ = "tasks"
    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(180), nullable=False)
    description = Column(Text, default="")
    priority = Column(String(12), default="Medium", nullable=False)
    status = Column(String(20), default="Pending", nullable=False)
    progress = Column(Integer, default=0, nullable=False)
    deadline = Column(DateTime, nullable=True)
    assignee_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    created_by_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    assignee = relationship("User", back_populates="assigned_tasks", foreign_keys=[assignee_id])
    updates = relationship("TaskUpdate", back_populates="task", cascade="all, delete-orphan", order_by="TaskUpdate.created_at.desc()")

class TaskUpdate(Base):
    __tablename__ = "task_updates"
    id = Column(Integer, primary_key=True, index=True)
    task_id = Column(Integer, ForeignKey("tasks.id"), nullable=False)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    status = Column(String(20), nullable=True)
    progress = Column(Integer, nullable=True)
    comment = Column(Text, default="")
    created_at = Column(DateTime, default=datetime.utcnow)
    task = relationship("Task", back_populates="updates")
    user = relationship("User")

class Interview(Base):
    __tablename__ = "interviews"
    id = Column(Integer, primary_key=True, index=True)
    candidate_name = Column(String(120), nullable=False)
    candidate_email = Column(String(255), nullable=False)
    position = Column(String(160), nullable=False)
    scheduled_at = Column(DateTime, nullable=False)
    mode = Column(String(12), nullable=False)
    notes = Column(Text, default="")
    status = Column(String(20), default="Scheduled")
    created_by_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
