from fastapi import APIRouter, Query, HTTPException
from pydantic import BaseModel
from typing import Optional
from datetime import datetime
from backend.database import get_conn
from backend.scheduler import run_job_search
import json
import threading

router = APIRouter()

class StatusUpdate(BaseModel):
    status: str
    notes: Optional[str] = None

class NotesUpdate(BaseModel):
    notes: str

@router.get("")
def list_jobs(
    status: Optional[str] = None,
    search_mode: Optional[str] = None,
    source: Optional[str] = None,
    min_score: int = 0,
    date: Optional[str] = None,
    limit: int = 50,
):
    conn = get_conn()
    query = "SELECT * FROM jobs WHERE match_score >= ?"
    params = [min_score]

    if status:
        query += " AND status = ?"
        params.append(status)
    if search_mode:
        query += " AND search_mode = ?"
        params.append(search_mode)
    if source:
        query += " AND source = ?"
        params.append(source)
    if date:
        query += " AND DATE(found_at) = ?"
        params.append(date)

    query += " ORDER BY match_score DESC, found_at DESC LIMIT ?"
    params.append(limit)

    rows = conn.execute(query, params).fetchall()
    conn.close()

    jobs = []
    for row in rows:
        job = dict(row)
        try:
            job["match_reasons"] = json.loads(job.get("match_reasons") or "[]")
        except Exception:
            job["match_reasons"] = []
        jobs.append(job)

    return jobs

@router.get("/stats")
def get_stats():
    conn = get_conn()
    total = conn.execute("SELECT COUNT(*) as c FROM jobs").fetchone()["c"]
    today = conn.execute("SELECT COUNT(*) as c FROM jobs WHERE DATE(found_at) = DATE('now')").fetchone()["c"]
    applied = conn.execute("SELECT COUNT(*) as c FROM jobs WHERE status = 'applied'").fetchone()["c"]
    new = conn.execute("SELECT COUNT(*) as c FROM jobs WHERE status = 'new'").fetchone()["c"]
    avg_score = conn.execute("SELECT AVG(match_score) as a FROM jobs").fetchone()["a"]
    conn.close()
    return {
        "total": total,
        "today": today,
        "applied": applied,
        "new": new,
        "avg_score": round(avg_score or 0, 1),
    }

@router.get("/{job_id}")
def get_job(job_id: int):
    conn = get_conn()
    row = conn.execute("SELECT * FROM jobs WHERE id = ?", (job_id,)).fetchone()
    conn.close()
    if not row:
        raise HTTPException(status_code=404, detail="Job not found")
    job = dict(row)
    try:
        job["match_reasons"] = json.loads(job.get("match_reasons") or "[]")
    except Exception:
        job["match_reasons"] = []
    return job

@router.patch("/{job_id}/status")
def update_status(job_id: int, body: StatusUpdate):
    conn = get_conn()
    applied_at = datetime.utcnow().isoformat() if body.status == "applied" else None
    conn.execute("""
        UPDATE jobs SET status = ?, notes = COALESCE(?, notes),
        applied_at = COALESCE(?, applied_at)
        WHERE id = ?
    """, (body.status, body.notes, applied_at, job_id))
    conn.commit()
    conn.close()
    return {"ok": True}

@router.patch("/{job_id}/notes")
def update_notes(job_id: int, body: NotesUpdate):
    conn = get_conn()
    conn.execute("UPDATE jobs SET notes = ? WHERE id = ?", (body.notes, job_id))
    conn.commit()
    conn.close()
    return {"ok": True}

@router.post("/trigger-search")
def trigger_search():
    thread = threading.Thread(target=run_job_search, daemon=True)
    thread.start()
    return {"ok": True, "message": "Job search triggered"}
