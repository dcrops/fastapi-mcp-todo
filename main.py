# FastAPI ToDo API: simple SQLite-backed CRUD service
from contextlib import closing
from typing import List, Optional
import sqlite3

from fastapi import FastAPI, HTTPException, status
from pydantic import BaseModel, Field

from fastapi_mcp import FastApiMCP


# Initialize FastAPI application and SQLite DB connection
app = FastAPI(title="FastAPI ToDo Service", description="Minimal ToDo CRUD API", version="1.0.0")
conn = sqlite3.connect("todos.db", check_same_thread=False)
conn.row_factory = sqlite3.Row


# Ensure the todos table exists before serving any requests
with closing(conn.cursor()) as cursor:
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS todos (
            todo_id INTEGER PRIMARY KEY AUTOINCREMENT,
            content TEXT NOT NULL,
            completed INTEGER NOT NULL DEFAULT 0
        )
        """
    )
    conn.commit()


# Pydantic models defining request/response payloads
class TodoBase(BaseModel):
    content: str = Field(..., min_length=1, max_length=255, description="Todo description")
    completed: bool = Field(False, description="Completion status flag")


class TodoCreate(TodoBase):
    pass


class TodoUpdate(BaseModel):
    content: Optional[str] = Field(None, min_length=1, max_length=255, description="Todo description")
    completed: Optional[bool] = Field(None, description="Completion status flag")


class Todo(TodoBase):
    todo_id: int = Field(..., description="Unique identifier")


def row_to_todo(row: sqlite3.Row) -> Todo:
    """Convert a database row to a Todo model."""
    return Todo(todo_id=row["todo_id"], content=row["content"], completed=bool(row["completed"]))


# @app.get("/", summary="Welcome route")
# async def root() -> dict:
#     """Return a friendly welcome message."""
#     return {"message": "Welcome to the FastAPI ToDo service"}
@app.get("/")
async def root():
    return "Welcome to the Todo API!"



@app.get("/todos", operation_id="get_all_todos", response_model=List[Todo], summary="List all todos")
async def get_todos() -> List[Todo]:
    """Retrieve every todo stored in the database."""
    with closing(conn.cursor()) as cursor:
        cursor.execute("SELECT * FROM todos ORDER BY todo_id")
        rows = cursor.fetchall()
    return [row_to_todo(row) for row in rows]


@app.get("/todos/{todo_id}", operation_id="get_todo", response_model=Todo, summary="Get todo by ID")
async def get_todo(todo_id: int) -> Todo:
    """Retrieve a single todo by its identifier."""
    with closing(conn.cursor()) as cursor:
        cursor.execute("SELECT * FROM todos WHERE todo_id = ?", (todo_id,))
        row = cursor.fetchone()
    if not row:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Todo not found")
    return row_to_todo(row)


@app.post("/todos", operation_id="create_todo", response_model=Todo, status_code=status.HTTP_201_CREATED, summary="Create a todo")
async def create_todo(todo: TodoCreate) -> Todo:
    """Insert a new todo into the database."""
    with closing(conn.cursor()) as cursor:
        cursor.execute(
            "INSERT INTO todos (content, completed) VALUES (?, ?)",
            (todo.content, int(todo.completed)),
        )
        conn.commit()
        todo_id = cursor.lastrowid
        cursor.execute("SELECT * FROM todos WHERE todo_id = ?", (todo_id,))
        row = cursor.fetchone()
    return row_to_todo(row)


@app.put("/todos/{todo_id}", operation_id="update_todo", response_model=Todo, summary="Update a todo")
async def update_todo(todo_id: int, todo: TodoUpdate) -> Todo:
    """Update the specified todo with new values."""
    with closing(conn.cursor()) as cursor:
        cursor.execute("SELECT * FROM todos WHERE todo_id = ?", (todo_id,))
        existing = cursor.fetchone()
        if not existing:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Todo not found")

        new_content = todo.content if todo.content is not None else existing["content"]
        new_completed = int(todo.completed) if todo.completed is not None else existing["completed"]
        cursor.execute(
            "UPDATE todos SET content = ?, completed = ? WHERE todo_id = ?",
            (new_content, new_completed, todo_id),
        )
        conn.commit()
        cursor.execute("SELECT * FROM todos WHERE todo_id = ?", (todo_id,))
        row = cursor.fetchone()
    return row_to_todo(row)


@app.delete("/todos/{todo_id}", operation_id="delete_todo",status_code=status.HTTP_204_NO_CONTENT, summary="Delete a todo")
async def delete_todo(todo_id: int) -> None:
    """Remove a todo from the database."""
    with closing(conn.cursor()) as cursor:
        cursor.execute("DELETE FROM todos WHERE todo_id = ?", (todo_id,))
        if cursor.rowcount == 0:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Todo not found")
        conn.commit()

# if __name__ == "__main__":
#     import uvicorn
mcp = FastApiMCP(app, include_operations=["get_all_todos", "get_todo", "create_todo", "update_todo", "delete_todo"])
mcp.mount()
# uvicorn.run(app, host="127.0.0.1", port=8000)