from fastapi import FastAPI, HTTPException, Query, Body
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from typing import List, Optional
import os

from models import Task, TaskManager
from storage import JSONStorage

app = FastAPI(title="To-Do List API Server")

# File storage setup
DB_FILE = "todo.json"

def get_db_context():
    """Helper to reload the database state from file dynamically on each request."""
    storage = JSONStorage(DB_FILE)
    manager = TaskManager()
    manager.load_from_list_of_dicts(storage.load())
    return manager, storage

# Request Schemas
class TaskCreateSchema(BaseModel):
    title: str = Field(..., min_length=1, description="Task title")
    description: str = Field("", description="Optional details")
    priority: str = Field("medium", pattern="^(low|medium|high)$", description="Priority level")
    due_date: Optional[str] = Field(None, pattern=r"^(\d{4}-\d{2}-\d{2})?$", description="YYYY-MM-DD or null")
    tags: List[str] = Field(default_factory=list, description="Tags list")

class TaskUpdateSchema(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    status: Optional[str] = Field(None, pattern="^(pending|in-progress|completed)$")
    priority: Optional[str] = Field(None, pattern="^(low|medium|high)$")
    due_date: Optional[str] = None # can be clear/none/date string
    tags: Optional[List[str]] = None

# --- API ENDPOINTS ---

@app.get("/api/tasks")
def get_tasks(
    status: Optional[str] = None,
    priority: Optional[str] = None,
    tag: Optional[str] = None,
    search: Optional[str] = None,
    sort_by: Optional[str] = None
):
    manager, _ = get_db_context()
    try:
        tasks = manager.list_tasks(
            status=status,
            priority=priority,
            tag=tag,
            search=search,
            sort_by=sort_by
        )
        return [t.to_dict() for t in tasks]
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.post("/api/tasks", status_code=201)
def create_task(data: TaskCreateSchema):
    manager, storage = get_db_context()
    try:
        task = manager.add_task(
            title=data.title,
            description=data.description,
            priority=data.priority,
            due_date=data.due_date,
            tags=data.tags
        )
        storage.save(manager.to_list_of_dicts())
        return task.to_dict()
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))

@app.put("/api/tasks/{task_id}")
def update_task(task_id: int, data: TaskUpdateSchema):
    manager, storage = get_db_context()
    task = manager.get_task(task_id)
    if not task:
        raise HTTPException(status_code=404, detail=f"Task #{task_id} not found")
    
    # Process updates
    updates = {}
    if data.title is not None:
        updates["title"] = data.title
    if data.description is not None:
        updates["description"] = data.description
    if data.status is not None:
        updates["status"] = data.status
    if data.priority is not None:
        updates["priority"] = data.priority
    if data.due_date is not None:
        if data.due_date.lower() in ("clear", "none", ""):
            updates["due_date"] = None
        else:
            updates["due_date"] = data.due_date
    if data.tags is not None:
        updates["tags"] = data.tags

    try:
        manager.update_task(task_id, **updates)
        storage.save(manager.to_list_of_dicts())
        return manager.get_task(task_id).to_dict()
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))

@app.delete("/api/tasks/{task_id}")
def delete_task(task_id: int):
    manager, storage = get_db_context()
    if not manager.get_task(task_id):
        raise HTTPException(status_code=404, detail=f"Task #{task_id} not found")
    
    manager.delete_task(task_id)
    storage.save(manager.to_list_of_dicts())
    return {"status": "success", "message": f"Task #{task_id} deleted"}

@app.post("/api/tasks/clear")
def clear_completed_tasks():
    manager, storage = get_db_context()
    count = manager.clear_completed()
    storage.save(manager.to_list_of_dicts())
    return {"status": "success", "cleared_count": count}

@app.get("/api/stats")
def get_stats():
    manager, _ = get_db_context()
    return manager.get_stats()

# --- STATIC CONTENT ROUTING ---

# Ensure static folder exists
os.makedirs("static", exist_ok=True)

@app.get("/")
def read_root():
    """Serves the main application page."""
    index_path = os.path.join("static", "index.html")
    if os.path.exists(index_path):
        return FileResponse(index_path)
    return {"message": "Server started successfully. Please create index.html in the static folder."}

app.mount("/", StaticFiles(directory="static"), name="static_mount")
