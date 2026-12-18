import os
from contextlib import asynccontextmanager
from typing import Optional

from fastapi import FastAPI, HTTPException, Query

from . import database
from .models import Todo, TodoCreate

APP_VERSION = os.environ.get("APP_VERSION", "0.0.0-dev")


@asynccontextmanager
async def lifespan(app: FastAPI):
    database.init_db()
    yield


app = FastAPI(title="Todo API", version=APP_VERSION, lifespan=lifespan)


@app.get("/health")
def health():
    return {"status": "ok", "version": APP_VERSION}


@app.post("/todos", response_model=Todo, status_code=201)
def create_todo(todo: TodoCreate):
    return database.create_todo(todo.title, todo.description)


@app.get("/todos", response_model=list[Todo])
def list_todos(completed: Optional[bool] = Query(default=None)):
    return database.list_todos(completed)


@app.get("/todos/{todo_id}", response_model=Todo)
def get_todo(todo_id: int):
    todo = database.get_todo(todo_id)
    if todo is None:
        raise HTTPException(status_code=404, detail="Todo not found")
    return todo


@app.put("/todos/{todo_id}", response_model=Todo)
def update_todo(todo_id: int, todo: TodoCreate, completed: bool = False):
    updated = database.update_todo(
        todo_id, todo.title, todo.description, completed
    )
    if updated is None:
        raise HTTPException(status_code=404, detail="Todo not found")
    return updated


@app.delete("/todos/{todo_id}")
def delete_todo(todo_id: int):
    if not database.delete_todo(todo_id):
        raise HTTPException(status_code=404, detail="Todo not found")
    return {"message": "Deleted"}


@app.get("/stats")
def stats():
    """Возвращает статистику по задачам."""
    todos = database.list_todos()
    total = len(todos)
    completed = sum(1 for t in todos if t["completed"])
    return {"total": total, "completed": completed, "active": total - completed}

cat >> src/main.py << 'EOF'


def experimental_report_a(todos):
    lines = []
    for todo in todos:
        status = "done" if todo["completed"] else "open"
        lines.append(f"- [{status}] {todo['title']}")
    return lines


def experimental_report_b(todos):
    result = {}
    for todo in todos:
        key = todo["title"].split(" ")[0]
        result[key] = result.get(key, 0) + 1
    return result


def experimental_report_c(todos):
    best = ""
    for todo in todos:
        if len(todo["title"]) > len(best):
            best = todo["title"]
    return best


def experimental_report_d(todos):
    out = []
    for todo in todos:
        out.append(len(todo["title"]))
    total = 0
    for value in out:
        total += value
    return total
