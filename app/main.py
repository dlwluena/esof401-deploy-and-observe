"""Notes API: a small FastAPI service used to demonstrate deployment and observability.

Endpoints
    GET    /health          status of the application
    GET    /notes           list notes (?delay_ms=... and ?fail=true are demo switches)
    POST   /notes           create a note
    GET    /notes/{id}      get one note
    DELETE /notes/{id}      delete a note
    GET    /metrics         Prometheus metrics
"""
import asyncio
import logging
import os
import time
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from itertools import count
from threading import Lock

from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.responses import JSONResponse
from prometheus_client import CONTENT_TYPE_LATEST, generate_latest
from pydantic import BaseModel, Field

from app.logging_config import STUDENT_ID, STUDENT_NAME, setup_logging
from app.metrics import NOTES_STORED, REQUEST_COUNT, REQUEST_LATENCY

setup_logging()
logger = logging.getLogger("notes-api")

APP_VERSION = os.getenv("APP_VERSION", "dev")
STARTED_AT = time.time()

@asynccontextmanager
async def lifespan(_app: FastAPI):
    logger.info("application started", extra={"version": APP_VERSION})
    yield
    logger.info("application stopping")


app = FastAPI(title="Notes API", version=APP_VERSION, lifespan=lifespan)


# --- storage (in memory, enough for this project) -----------------------------

class NoteIn(BaseModel):
    title: str = Field(min_length=1, max_length=100)
    content: str = Field(default="", max_length=2000)


class Note(NoteIn):
    id: int
    created_at: str


_notes: dict[int, Note] = {}
_ids = count(1)
_lock = Lock()


def reset_store() -> None:
    """Empty the store; used by the tests."""
    global _ids
    with _lock:
        _notes.clear()
        _ids = count(1)
        NOTES_STORED.set(0)


# --- middleware: one log line and metrics for every request -------------------

@app.middleware("http")
async def observe_requests(request: Request, call_next):
    start = time.perf_counter()
    try:
        response = await call_next(request)
        status = response.status_code
    except Exception:
        status = 500
        logger.exception(
            "unhandled error",
            extra={"method": request.method, "path": request.url.path},
        )
        response = JSONResponse({"detail": "internal server error"}, status_code=500)

    duration = time.perf_counter() - start
    # Use the route template (/notes/{note_id}) so every id does not become a new metric.
    route = request.scope.get("route")
    path = route.path if route else "unmatched"

    if path != "/metrics":
        REQUEST_COUNT.labels(request.method, path, str(status)).inc()
        REQUEST_LATENCY.labels(request.method, path).observe(duration)

        level = logging.ERROR if status >= 500 else logging.WARNING if status >= 400 else logging.INFO
        logger.log(
            level,
            "request handled",
            extra={
                "method": request.method,
                "path": request.url.path,
                "route": path,
                "status": status,
                "duration_ms": round(duration * 1000, 2),
            },
        )
    return response


# --- endpoints ----------------------------------------------------------------

@app.get("/health")
def health():
    return {
        "status": "ok",
        "version": APP_VERSION,
        "uptime_seconds": round(time.time() - STARTED_AT, 1),
        "notes": len(_notes),
        "student": {"name": STUDENT_NAME, "id": STUDENT_ID},
    }


@app.get("/notes")
async def list_notes(delay_ms: int = 0, fail: bool = False):
    # Demo switches so we can produce slow requests and server errors on purpose.
    if delay_ms > 0:
        logger.warning("artificial delay requested", extra={"delay_ms": delay_ms})
        await asyncio.sleep(min(delay_ms, 5000) / 1000)
    if fail:
        raise RuntimeError("simulated failure requested with ?fail=true")
    return list(_notes.values())


@app.post("/notes", status_code=201)
def create_note(note_in: NoteIn):
    with _lock:
        note = Note(
            id=next(_ids),
            created_at=datetime.now(timezone.utc).isoformat(),
            **note_in.model_dump(),
        )
        _notes[note.id] = note
        NOTES_STORED.set(len(_notes))
    logger.info("note created", extra={"note_id": note.id})
    return note


@app.get("/notes/{note_id}")
def get_note(note_id: int):
    note = _notes.get(note_id)
    if note is None:
        logger.warning("note not found", extra={"note_id": note_id})
        raise HTTPException(status_code=404, detail="note not found")
    return note


@app.delete("/notes/{note_id}", status_code=204)
def delete_note(note_id: int):
    with _lock:
        note = _notes.pop(note_id, None)
        NOTES_STORED.set(len(_notes))
    if note is None:
        logger.warning("delete of missing note", extra={"note_id": note_id})
        raise HTTPException(status_code=404, detail="note not found")
    logger.info("note deleted", extra={"note_id": note_id})
    return Response(status_code=204)


@app.get("/metrics")
def metrics():
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)

