import json
import asyncio
from typing import Optional
from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import FastAPI, Depends, Request, Form, HTTPException
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from app.database import get_db, init_db, SessionLocal
from app.models import ScrapeJob, ScrapedItem, ScrapeSchedule
from app.schemas import ScrapeJobCreate, ScheduleCreate
from app.tasks.scheduler import run_scrape_job, check_and_run_schedules
from app.exporters.csv_exporter import generate_csv_response, generate_json_response

# Ensure static directories exist
STATIC_DIR = Path("./static")
SCREENSHOTS_DIR = STATIC_DIR / "screenshots"
SCREENSHOTS_DIR.mkdir(parents=True, exist_ok=True)

# Background scheduler loop task
scheduler_task = None


async def periodic_scheduler_loop():
    """Background loop checking schedules every 30 seconds."""
    while True:
        try:
            await check_and_run_schedules()
        except Exception as e:
            print(f"[Periodic Loop Error] {e}")
        await asyncio.sleep(30)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup actions
    init_db()
    global scheduler_task
    scheduler_task = asyncio.create_task(periodic_scheduler_loop())
    yield
    # Shutdown actions
    if scheduler_task:
        scheduler_task.cancel()


app = FastAPI(
    title="Automated Web Scraping Platform API",
    description="Full-stack Web Scraper with FastAPI UI, Playwright, Selenium, Celery, and SQLite Exporter.",
    version="1.0.0",
    lifespan=lifespan
)

# Mount static files & Jinja templates
app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="app/templates")


# ==========================================
# WEB DASHBOARD ROUTES
# ==========================================

@app.get("/", response_class=HTMLResponse)
async def dashboard(request: Request, db: Session = Depends(get_db)):
    """Render main web scraper dashboard."""
    total_jobs = db.query(ScrapeJob).count()
    total_items = db.query(ScrapedItem).count()
    active_schedules = db.query(ScrapeSchedule).filter(ScrapeSchedule.is_active == True).count()
    
    # Calculate average execution time
    jobs = db.query(ScrapeJob).filter(ScrapeJob.status == "completed").all()
    avg_time = round(sum(j.execution_time for j in jobs) / len(jobs), 2) if jobs else 0.0

    recent_jobs = db.query(ScrapeJob).order_by(ScrapeJob.id.desc()).limit(10).all()
    all_jobs = db.query(ScrapeJob).order_by(ScrapeJob.id.desc()).all()
    all_items = db.query(ScrapedItem).order_by(ScrapedItem.id.desc()).limit(50).all()
    all_schedules = db.query(ScrapeSchedule).order_by(ScrapeSchedule.id.desc()).all()

    metrics = {
        "total_jobs": total_jobs,
        "total_items": total_items,
        "active_schedules": active_schedules,
        "avg_time": avg_time,
    }

    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={
            "metrics": metrics,
            "recent_jobs": recent_jobs,
            "all_jobs": all_jobs,
            "all_items": all_items,
            "all_schedules": all_schedules,
        }
    )


# ==========================================
# API ENDPOINTS FOR SCRAPE JOBS & EXPORTS
# ==========================================

@app.post("/api/jobs/trigger")
async def trigger_job(
    target_url: str = Form(...),
    engine: str = Form("playwright"),
    item_selector: Optional[str] = Form(None),
    title_selector: Optional[str] = Form(None),
    price_selector: Optional[str] = Form(None),
    link_selector: Optional[str] = Form(None),
    wait_time_seconds: int = Form(2),
    db: Session = Depends(get_db)
):
    """Trigger a new scrape job immediately via Form or REST API."""
    selector_config = {
        "item_selector": item_selector or "",
        "title_selector": title_selector or "",
        "price_selector": price_selector or "",
        "link_selector": link_selector or "",
        "wait_time_seconds": wait_time_seconds,
    }

    job = ScrapeJob(
        target_url=target_url,
        engine=engine,
        status="pending",
        selector_config=json.dumps(selector_config)
    )
    db.add(job)
    db.commit()
    db.refresh(job)

    # Launch scraping background task asynchronously
    asyncio.create_task(run_scrape_job(job.id))

    return RedirectResponse(url="/#jobs", status_code=303)


@app.post("/api/jobs/json")
async def trigger_job_json(payload: ScrapeJobCreate, db: Session = Depends(get_db)):
    """API endpoint to trigger scrape job via JSON payload."""
    selector_config = {
        "item_selector": payload.item_selector or "",
        "title_selector": payload.title_selector or "",
        "price_selector": payload.price_selector or "",
        "link_selector": payload.link_selector or "",
        "wait_time_seconds": payload.wait_time_seconds,
    }

    job = ScrapeJob(
        target_url=payload.target_url,
        engine=payload.engine,
        status="pending",
        selector_config=json.dumps(selector_config)
    )
    db.add(job)
    db.commit()
    db.refresh(job)

    asyncio.create_task(run_scrape_job(job.id))
    return {"message": "Job queued successfully", "job_id": job.id, "status": "pending"}


@app.get("/api/jobs")
def list_jobs(db: Session = Depends(get_db)):
    """Get list of all scrape jobs."""
    jobs = db.query(ScrapeJob).order_by(ScrapeJob.id.desc()).all()
    return [j.to_dict() for j in jobs]


@app.get("/api/jobs/{job_id}")
def get_job_detail(job_id: int, db: Session = Depends(get_db)):
    """Get detail of a specific job and its scraped items."""
    job = db.query(ScrapeJob).filter(ScrapeJob.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    
    items = db.query(ScrapedItem).filter(ScrapedItem.job_id == job_id).all()
    result = job.to_dict()
    result["items"] = [i.to_dict() for i in items]
    return result


@app.get("/api/items")
def list_items(db: Session = Depends(get_db)):
    """Get all scraped items."""
    items = db.query(ScrapedItem).order_by(ScrapedItem.id.desc()).all()
    return [i.to_dict() for i in items]


@app.get("/api/export/csv")
def export_csv(job_id: Optional[int] = None, db: Session = Depends(get_db)):
    """Download CSV file of scraped data (all items or by job_id)."""
    query = db.query(ScrapedItem)
    if job_id:
        query = query.filter(ScrapedItem.job_id == job_id)
        filename = f"scrape_job_{job_id}_export.csv"
    else:
        filename = "all_scraped_items_export.csv"

    items = query.all()
    return generate_csv_response(items, filename=filename)


@app.get("/api/export/json")
def export_json(job_id: Optional[int] = None, db: Session = Depends(get_db)):
    """Download JSON file of scraped data."""
    query = db.query(ScrapedItem)
    if job_id:
        query = query.filter(ScrapedItem.job_id == job_id)
        filename = f"scrape_job_{job_id}_export.json"
    else:
        filename = "all_scraped_items_export.json"

    items = query.all()
    return generate_json_response(items, filename=filename)


@app.post("/api/schedules/create")
def create_schedule(
    name: str = Form(...),
    target_url: str = Form(...),
    engine: str = Form("playwright"),
    interval_minutes: int = Form(60),
    db: Session = Depends(get_db)
):
    """Create periodic automated schedule rule."""
    schedule = ScrapeSchedule(
        name=name,
        target_url=target_url,
        engine=engine,
        interval_minutes=interval_minutes,
        is_active=True
    )
    db.add(schedule)
    db.commit()
    return RedirectResponse(url="/#schedules", status_code=303)
