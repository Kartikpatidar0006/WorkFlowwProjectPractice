import logging
from uuid import UUID

import httpx
from fastapi import Depends, FastAPI, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.database import SUPABASE_KEY, SUPABASE_URL, get_client
from app.schemas import AuthCredentials, ProjectCreate, ProjectUpdate, TaskCreate, TaskUpdate

logger = logging.getLogger("uvicorn.error")

app = FastAPI(title="Task Manager API")
bearer = HTTPBearer()


@app.get("/health")
def health():
    try:
        response = httpx.get(
            f"{SUPABASE_URL}/auth/v1/health",
            headers={"apikey": SUPABASE_KEY},
            timeout=5,
        )
        response.raise_for_status()
        return {"status": "ok"}
    except httpx.HTTPError:
        logger.exception("Health check failed")
        raise HTTPException(status_code=503, detail="Database unreachable")


@app.post("/auth/signup", status_code=201)
def signup(credentials: AuthCredentials):
    try:
        response = get_client().auth.sign_up({
            "email": credentials.email,
            "password": credentials.password,
        })
    except Exception as exc:
        logger.exception("Signup failed")
        raise HTTPException(
            status_code=400,
            detail="Signup failed. Check the email and Supabase Auth settings.",
        ) from exc

    return {
        "message": "Signup submitted. Check your email if confirmation is enabled.",
        "user_id": str(response.user.id) if response.user else None,
    }


@app.post("/auth/login")
def login(credentials: AuthCredentials):
    try:
        response = get_client().auth.sign_in_with_password({
            "email": credentials.email,
            "password": credentials.password,
        })
    except Exception as exc:
        logger.exception("Login failed")
        raise HTTPException(
            status_code=401,
            detail="Invalid email or password.",
        ) from exc

    if response.session is None:
        raise HTTPException(
            status_code=401,
            detail="No session returned. Confirm your email, then try again.",
        )

    return {
        "access_token": response.session.access_token,
        "token_type": "bearer",
    }


def get_user_client(
    credentials: HTTPAuthorizationCredentials = Depends(bearer),
):
    client = get_client()
    token = credentials.credentials

    try:
        user = client.auth.get_user(token)
        if not user or not user.user:
            raise HTTPException(status_code=401, detail="Invalid or expired token.")
        client.postgrest.auth(token)
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=401, detail="Invalid or expired token.") from exc

    return client


@app.get("/projects")
def list_projects(client=Depends(get_user_client)):
    try:
        response = (
            client.table("projects")
            .select("*")
            .order("created_at", desc=True)
            .execute()
        )
        return response.data
    except Exception as exc:
        logger.exception("Project list failed")
        raise HTTPException(status_code=500, detail="Could not load projects.") from exc


@app.post("/projects", status_code=201)
def create_project(
    project: ProjectCreate,
    client=Depends(get_user_client),
):
    try:
        response = (
            client.table("projects")
            .insert({"name": project.name})
            .execute()
        )
        return response.data[0]
    except Exception as exc:
        logger.exception("Project creation failed")
        raise HTTPException(
            status_code=500,
            detail="Could not create project.",
        ) from exc

@app.get("/projects/{project_id}")
def get_project(project_id: UUID, client=Depends(get_user_client)):
    try:
        response = (
            client.table("projects")
            .select("*")
            .eq("id", str(project_id))
            .execute()
        )
        if not response.data:
            raise HTTPException(status_code=404, detail="Project not found.")
        return response.data[0]
    except HTTPException:
        raise
    except Exception as exc:
        logger.exception("Project fetch failed")
        raise HTTPException(
            status_code=500,
            detail="Could not load project.",
        ) from exc

@app.put("/projects/{project_id}")
def update_project(
    project_id: UUID,
    project: ProjectUpdate,
    client=Depends(get_user_client),
):
    try:
        response = (
            client.table("projects")
            .update({"name": project.name})
            .eq("id", str(project_id))
            .execute()
        )
        if not response.data:
            raise HTTPException(status_code=404, detail="Project not found.")
        return response.data[0]
    except HTTPException:
        raise
    except Exception as exc:
        logger.exception("Project update failed")
        raise HTTPException(
            status_code=500,
            detail="Could not update project.",
        ) from exc
    
@app.delete("/projects/{project_id}")
def delete_project(project_id: UUID, client=Depends(get_user_client)):
    try:
        existing = (
            client.table("projects")
            .select("id")
            .eq("id", str(project_id))
            .execute()
        )
        if not existing.data:
            raise HTTPException(status_code=404, detail="Project not found.")

        client.table("projects").delete().eq("id", str(project_id)).execute()
        return {"message": "Project deleted successfully."}
    except HTTPException:
        raise
    except Exception as exc:
        logger.exception("Project deletion failed")
        raise HTTPException(
            status_code=500,
            detail="Could not delete project.",
        ) from exc

@app.post("/tasks", status_code=201)
def create_task(task: TaskCreate, client=Depends(get_user_client)):
    try:
        project = (
            client.table("projects")
            .select("id")
            .eq("id", str(task.project_id))
            .execute()
        )
        if not project.data:
            raise HTTPException(status_code=404, detail="Project not found.")

        response = (
            client.table("tasks")
            .insert({
                "project_id": str(task.project_id),
                "title": task.title,
                "status": task.status,
            })
            .execute()
        )
        return response.data[0]
    except HTTPException:
        raise
    except Exception as exc:
        logger.exception("Task creation failed")
        raise HTTPException(status_code=500, detail="Could not create task.") from exc


@app.get("/projects/{project_id}/tasks")
def list_project_tasks(project_id: UUID, client=Depends(get_user_client)):
    try:
        project = (
            client.table("projects")
            .select("id")
            .eq("id", str(project_id))
            .execute()
        )
        if not project.data:
            raise HTTPException(status_code=404, detail="Project not found.")

        response = (
            client.table("tasks")
            .select("*")
            .eq("project_id", str(project_id))
            .order("created_at")
            .execute()
        )
        return response.data
    except HTTPException:
        raise
    except Exception as exc:
        logger.exception("Task list failed")
        raise HTTPException(status_code=500, detail="Could not load tasks.") from exc

@app.get("/tasks/{task_id}")
def get_task(task_id: UUID, client=Depends(get_user_client)):
    try:
        response = (
            client.table("tasks")
            .select("*")
            .eq("id", str(task_id))
            .execute()
        )
        if not response.data:
            raise HTTPException(status_code=404, detail="Task not found.")
        return response.data[0]
    except HTTPException:
        raise
    except Exception as exc:
        logger.exception("Task fetch failed")
        raise HTTPException(status_code=500, detail="Could not load task.") from exc

@app.put("/tasks/{task_id}")
def update_task(
    task_id: UUID,
    task: TaskUpdate,
    client=Depends(get_user_client),
):
    try:
        response = (
            client.table("tasks")
            .update({
                "title": task.title,
                "status": task.status,
            })
            .eq("id", str(task_id))
            .execute()
        )
        if not response.data:
            raise HTTPException(status_code=404, detail="Task not found.")
        return response.data[0]
    except HTTPException:
        raise
    except Exception as exc:
        logger.exception("Task update failed")
        raise HTTPException(status_code=500, detail="Could not update task.") from exc
    
@app.delete("/tasks/{task_id}")
def delete_task(task_id: UUID, client=Depends(get_user_client)):
    try:
        existing = (
            client.table("tasks")
            .select("id")
            .eq("id", str(task_id))
            .execute()
        )
        if not existing.data:
            raise HTTPException(status_code=404, detail="Task not found.")

        client.table("tasks").delete().eq("id", str(task_id)).execute()
        return {"message": "Task deleted successfully."}
    except HTTPException:
        raise
    except Exception as exc:
        logger.exception("Task deletion failed")
        raise HTTPException(status_code=500, detail="Could not delete task.") from exc