from fastapi import FastAPI, HTTPException, Header
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from typing import Optional, List, Dict
import os

app = FastAPI(title="Tiny Full Stack Demo")

# ---- pretend "database" in memory ----
users = {"hayder": {"password_hash": "1234", "id": 7}}
tasks: List[Dict] = []   # rows: {"id": int, "task": str, "user_id": int}
next_task_id = 1

# ---- helpers ----
def make_token(user_id: int) -> str:
    return f"token:{user_id}"

def parse_token(token: str) -> int:
    if not token.startswith("token:"):
        raise ValueError("bad token")
    return int(token.split(":", 1)[1])

# ---- schemas ----
class LoginIn(BaseModel):
    username: str
    password: str

class AddTaskIn(BaseModel):
    task: str

# ---- API routes (the "doors") ----
@app.post("/login")
def login(payload: LoginIn):
    user = users.get(payload.username.lower())
    if not user or payload.password != user["password_hash"]:
        raise HTTPException(status_code=401, detail="invalid credentials")
    return {"status": "ok", "token": make_token(user["id"])}

@app.post("/addTask")
def add_task(payload: AddTaskIn, authorization: Optional[str] = Header(None)):
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(status_code=401, detail="missing bearer token")
    raw = authorization.split(" ", 1)[1].strip()
    try:
        user_id = parse_token(raw)
    except Exception:
        raise HTTPException(status_code=401, detail="invalid token")

    global next_task_id
    row = {"id": next_task_id, "task": payload.task, "user_id": user_id}
    tasks.append(row)
    next_task_id += 1
    return {"id": row["id"], "task": row["task"]}

@app.get("/getTasks")
def get_tasks(authorization: Optional[str] = Header(None)):
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(status_code=401, detail="missing bearer token")
    raw = authorization.split(" ", 1)[1].strip()
    try:
        user_id = parse_token(raw)
    except Exception:
        raise HTTPException(status_code=401, detail="invalid token")

    mine = [{"id": t["id"], "task": t["task"]} for t in tasks if t["user_id"] == user_id]
    return {"tasks": mine}

# ---- serve the frontend (index.html) ----
@app.get("/", response_class=HTMLResponse)
def home():
    # read the static file and send it
    with open("index.html", "r", encoding="utf-8") as f:
        return f.read()
