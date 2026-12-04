from pydantic import BaseModel, Field
from typing import Literal
from uuid import UUID


class AuthCredentials(BaseModel):
    email: str = Field(min_length=3, max_length=254)
    password: str = Field(min_length=8, max_length=128)


class ProjectCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)


class ProjectUpdate(BaseModel):
    name: str = Field(min_length=1, max_length=120)


TaskStatus = Literal["todo", "in_progress", "done"]


class TaskCreate(BaseModel):
    project_id: UUID
    title: str = Field(min_length=1, max_length=200)
    status: TaskStatus = "todo"


class TaskUpdate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    status: TaskStatus