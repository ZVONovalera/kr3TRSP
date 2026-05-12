from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional
from database import get_db_connection

app = FastAPI()
class TodoCreate(BaseModel):
    title: str
    description: str
class TodoResponse(BaseModel):
    id: int
    title: str
    description: str
    completed: bool
class TodoUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    completed: Optional[bool] = None
@app.post("/todos", response_model=TodoResponse, status_code=201)
def create_todo(todo: TodoCreate):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO todos (title, description) VALUES (?, ?)",
        (todo.title, todo.description)
    )
    conn.commit()
    todo_id = cursor.lastrowid
    cursor.execute("SELECT id, title, description, completed FROM todos WHERE id = ?", (todo_id,))
    new_todo = cursor.fetchone()
    conn.close()

    return dict(new_todo)

@app.get("/todos/{todo_id}", response_model=TodoResponse)
def get_todo(todo_id: int):
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT id, title, description, completed FROM todos WHERE id = ?", (todo_id,))
    todo = cursor.fetchone()
    conn.close()
    if todo is None:
        raise HTTPException(status_code=404, detail="Todo not found")
    return dict(todo)
@app.get("/todos", response_model=list[TodoResponse])
def get_all_todos():
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT id, title, description, completed FROM todos")
    todos = cursor.fetchall()
    conn.close()

    return [dict(todo) for todo in todos]

@app.put("/todos/{todo_id}", response_model=TodoResponse)
def update_todo(todo_id: int, todo_update: TodoUpdate):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT id, title, description, completed FROM todos WHERE id = ?", (todo_id,))
    existing = cursor.fetchone()
    if existing is None:
        conn.close()
        raise HTTPException(status_code=404, detail="Todo not found")

    updates = []
    values = []

    if todo_update.title is not None:
        updates.append("title = ?")
        values.append(todo_update.title)

    if todo_update.description is not None:
        updates.append("description = ?")
        values.append(todo_update.description)

    if todo_update.completed is not None:
        updates.append("completed = ?")
        values.append(1 if todo_update.completed else 0)

    if updates:
        query = f"UPDATE todos SET {', '.join(updates)} WHERE id = ?"
        values.append(todo_id)
        cursor.execute(query, values)
        conn.commit()

    cursor.execute("SELECT id, title, description, completed FROM todos WHERE id = ?", (todo_id,))
    updated_todo = cursor.fetchone()
    conn.close()
    return dict(updated_todo)
@app.delete("/todos/{todo_id}")
def delete_todo(todo_id: int):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT id FROM todos WHERE id = ?", (todo_id,))
    existing = cursor.fetchone()
    if existing is None:
        conn.close()
        raise HTTPException(status_code=404, detail="Todo not found")
    cursor.execute("DELETE FROM todos WHERE id = ?", (todo_id,))
    conn.commit()
    conn.close()
    return {"message": "Todo deleted successfully"}