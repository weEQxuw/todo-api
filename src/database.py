import os
import sqlite3
from typing import List, Optional


def get_connection():
    conn = sqlite3.connect(os.environ.get("DB_PATH", "todos.db"))
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_connection()
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS todos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            description TEXT DEFAULT '',
            completed BOOLEAN DEFAULT 0
        )
        """
    )
    conn.commit()
    conn.close()


def create_todo(title: str, description: str = "") -> dict:
    conn = get_connection()
    cursor = conn.execute(
        "INSERT INTO todos (title, description) VALUES (?, ?)",
        (title, description),
    )
    conn.commit()
    todo_id = cursor.lastrowid
    conn.close()
    return {
        "id": todo_id,
        "title": title,
        "description": description,
        "completed": False,
    }


def list_todos(completed: Optional[bool] = None) -> List[dict]:
    conn = get_connection()
    if completed is None:
        rows = conn.execute("SELECT * FROM todos").fetchall()
    else:
        rows = conn.execute(
            "SELECT * FROM todos WHERE completed = ?", (int(completed),)
        ).fetchall()
    conn.close()
    return [dict(row) for row in rows]


def get_todo(todo_id: int) -> Optional[dict]:
    conn = get_connection()
    row = conn.execute(
        "SELECT * FROM todos WHERE id = ?", (todo_id,)
    ).fetchone()
    conn.close()
    return dict(row) if row else None


def update_todo(todo_id: int, title: str, description: str, completed: bool):
    conn = get_connection()
    cursor = conn.execute(
        "UPDATE todos SET title = ?, description = ?, completed = ? WHERE id = ?",
        (title, description, int(completed), todo_id),
    )
    conn.commit()
    conn.close()
    if cursor.rowcount == 0:
        return None
    return get_todo(todo_id)


def delete_todo(todo_id: int) -> bool:
    conn = get_connection()
    cursor = conn.execute("DELETE FROM todos WHERE id = ?", (todo_id,))
    conn.commit()
    conn.close()
    return cursor.rowcount > 0
