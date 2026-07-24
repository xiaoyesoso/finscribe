#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Financial Research Report Assistant - Web Server

FastAPI backend with WebSocket streaming for real-time agent updates.
"""
import os
import sys
import uuid
import asyncio
from pathlib import Path

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import JSONResponse, HTMLResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

# Ensure project root is in sys.path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from agent import run_agent

# ---------------------------------------------------------------------------
# FastAPI app
# ---------------------------------------------------------------------------
app = FastAPI(title="Financial Research Report Assistant")

# Serve frontend static files
frontend_dir = Path(__file__).parent / "frontend"
if frontend_dir.exists():
    app.mount("/static", StaticFiles(directory=str(frontend_dir)), name="static")


# ---------------------------------------------------------------------------
# Task management
# ---------------------------------------------------------------------------
class TaskState:
    """Track the state of a research task."""
    def __init__(self, task_id: str, query: str):
        self.task_id = task_id
        self.query = query
        self.status = "pending"  # pending | running | completed | error
        self.messages: list[dict] = []
        self.error: str | None = None

    def add_message(self, msg: dict):
        self.messages.append(msg)
        # Auto-detect status from messages. Any "result" message means the
        # agent run has ended; mark completed unless it carries error text.
        if msg["type"] == "result":
            text_lower = msg["text"].lower()
            if "error" in text_lower or "failed" in text_lower:
                self.status = "error"
            else:
                self.status = "completed"
        elif msg["type"] == "error":
            self.status = "error"

    def to_dict(self) -> dict:
        return {
            "task_id": self.task_id,
            "query": self.query,
            "status": self.status,
            "message_count": len(self.messages),
            "error": self.error,
            "last_message": self.messages[-1] if self.messages else None,
        }


# In-memory task store (sufficient for single-user dev server)
_tasks: dict[str, TaskState] = {}


# ---------------------------------------------------------------------------
# API models
# ---------------------------------------------------------------------------
class ResearchRequest(BaseModel):
    stock_code: str = "SH600600"
    company_name: str = "青岛啤酒"
    analysis_years: str = "2023,2024,2025"
    custom_query: str | None = None


# ---------------------------------------------------------------------------
# API endpoints
# ---------------------------------------------------------------------------
@app.get("/api/health")
async def health():
    """Health check endpoint."""
    return {"status": "ok", "service": "Financial Research Report Assistant"}


@app.post("/api/research")
async def start_research(req: ResearchRequest):
    """Start a research task and return the task ID."""
    task_id = str(uuid.uuid4())[:8]

    if req.custom_query:
        query = req.custom_query
    else:
        query = f"生成{req.company_name}{req.stock_code}的金融研报，分析年份为{req.analysis_years}"

    task = TaskState(task_id, query)
    _tasks[task_id] = task

    # Start the agent in the background
    async def run_background():
        task.status = "running"
        try:
            async for msg in run_agent(query):
                task.add_message(msg)
            # Generator exhausted — the agent run has ended. If add_message()
            # hasn't already transitioned the status (e.g. no final ResultMessage
            # was yielded, or max_turns cut the stream short), mark it now so
            # the WebSocket loop and polling clients don't wait forever.
            if task.status == "running":
                task.status = "completed"
        except Exception as e:
            task.status = "error"
            task.error = str(e)
            task.add_message({"type": "error", "text": f"Agent error: {e}"})

    asyncio.create_task(run_background())

    return {"task_id": task_id, "query": query, "status": "pending"}


@app.get("/api/research/{task_id}")
async def get_task_status(task_id: str):
    """Get the current status and messages of a research task."""
    if task_id not in _tasks:
        return JSONResponse(status_code=404, content={"error": "Task not found"})
    task = _tasks[task_id]
    return {
        **task.to_dict(),
        "messages": task.messages[-20:],  # Last 20 messages
    }


@app.get("/api/research/{task_id}/report")
async def get_task_report(task_id: str):
    """Get the generated report content."""
    if task_id not in _tasks:
        return JSONResponse(status_code=404, content={"error": "Task not found"})

    task = _tasks[task_id]
    if task.status not in ("completed",):
        return JSONResponse(status_code=202, content={"status": task.status, "error": "Report not ready"})

    # Discover generated report files across known output locations.
    project_root = Path(__file__).parent
    reports = []
    seen_paths = set()
    # Search patterns ordered by priority: final reports first, then
    # interim/competitor reports, then legacy root-level reports.
    search_globs = [
        "data/final_output/*.md",   # primary report output location
        "data/report/*.md",         # competitor research / interim reports
        "*研报*.md",                 # reports saved to project root (fallback)
    ]
    for pattern in search_globs:
        for f in project_root.glob(pattern):
            if f.is_file() and f not in seen_paths:
                seen_paths.add(f)
                try:
                    reports.append({
                        "filename": f.name,
                        "path": str(f.relative_to(project_root)),
                        "content": f.read_text(encoding="utf-8"),
                        "size": f.stat().st_size,
                        "mtime": f.stat().st_mtime,
                    })
                except Exception:
                    pass

    # Newest reports first
    reports.sort(key=lambda r: r.get("mtime", 0), reverse=True)

    # Also check for CSV data files
    csv_dir = project_root / "data" / "financial_statements"
    csv_files = []
    if csv_dir.exists():
        for f in sorted(csv_dir.glob("*.csv")):
            csv_files.append(f.name)

    return {
        "task_id": task_id,
        "status": task.status,
        "reports": reports,
        "data_files": csv_files,
        "messages": task.messages[-50:],  # Last 50 messages
    }


@app.websocket("/ws/research/{task_id}")
async def ws_research(websocket: WebSocket, task_id: str):
    """
    WebSocket endpoint for real-time agent message streaming.
    """
    await websocket.accept()

    if task_id not in _tasks:
        await websocket.send_json({"type": "error", "text": "Task not found"})
        await websocket.close()
        return

    task = _tasks[task_id]
    sent_index = 0

    try:
        while True:
            # Send any new messages
            while sent_index < len(task.messages):
                msg = task.messages[sent_index]
                await websocket.send_json(msg)
                sent_index += 1

            # Check if task is done
            if task.status in ("completed", "error"):
                await websocket.send_json({
                    "type": "status",
                    "text": f"Task {task.status}",
                    "status": task.status,
                })
                break

            # Wait before polling again
            await asyncio.sleep(0.5)

    except WebSocketDisconnect:
        pass
    except Exception as e:
        await websocket.send_json({"type": "error", "text": str(e)})
    finally:
        try:
            await websocket.close()
        except Exception:
            pass


@app.get("/")
async def index():
    """Serve the main HTML page."""
    index_path = frontend_dir / "index.html"
    if index_path.exists():
        return FileResponse(str(index_path), media_type="text/html")
    return HTMLResponse("<h1>Frontend not found</h1>", status_code=404)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
