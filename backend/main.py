from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from apscheduler.schedulers.background import BackgroundScheduler
from contextlib import asynccontextmanager
import logging
from backend.database import init_db
from backend.routers import jobs, settings
from backend.scheduler import run_job_search

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

scheduler = BackgroundScheduler()

@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    scheduler.add_job(run_job_search, "interval", minutes=30, id="job_search")
    scheduler.start()
    logger.info("Scheduler started — searching every 30 minutes")
    yield
    scheduler.shutdown()

app = FastAPI(title="Job Hunt Agent", lifespan=lifespan)

app.include_router(jobs.router, prefix="/api/jobs")
app.include_router(settings.router, prefix="/api/settings")

app.mount("/static", StaticFiles(directory="frontend/static"), name="static")

@app.get("/")
async def root():
    return FileResponse("frontend/index.html")

@app.get("/health")
async def health():
    return {"status": "ok"}
