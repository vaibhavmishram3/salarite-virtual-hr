from datetime import datetime
from typing import Optional
from pydantic import BaseModel, EmailStr, Field, ConfigDict

class UserOut(BaseModel):
    id: int
    name: str
    email: EmailStr
    role: str
    model_config = ConfigDict(from_attributes=True)

class RegisterIn(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    email: EmailStr
    password: str = Field(min_length=8)
    role: str = "hr"

class LoginIn(BaseModel):
    email: EmailStr
    password: str

class TaskIn(BaseModel):
    title: str = Field(min_length=2, max_length=180)
    description: str = ""
    priority: str = "Medium"
    status: str = "Pending"
    progress: int = Field(default=0, ge=0, le=100)
    deadline: Optional[datetime] = None
    assignee_id: Optional[int] = None

class TaskStatusIn(BaseModel):
    status: str
    progress: int = Field(ge=0, le=100)

class UpdateIn(BaseModel):
    comment: str = ""
    status: Optional[str] = None
    progress: Optional[int] = Field(default=None, ge=0, le=100)

class InterviewIn(BaseModel):
    candidate_name: str
    candidate_email: EmailStr
    position: str
    scheduled_at: datetime
    mode: str
    notes: str = ""
    status: str = "Scheduled"
