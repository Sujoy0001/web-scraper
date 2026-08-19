import json
import asyncio
from datetime import datetime, timedelta
from typing import Optional
from sqlalchemy.orm import Session
from app.database import SessionLocal
from app.models import ScrapeJob, ScrapedItem, ScrapeSchedule
from app.scrapers.playwright_engine import PlaywrightScraperEngine
from app.scrapers.selenium_engine import SeleniumScraperEngine


async def run_scrape_job(job_id: int):
    """Execute a single scrape job by job_id asynchronously."""
    db: Session = SessionLocal()
    try:
        job = db.query(ScrapeJob).filter(ScrapeJob.id == job_id).first()
        if not job:
            return

        job.status = "running"
        db.commit()

        # Parse selector config
        selectors = json.loads(job.selector_config) if job.selector_config else {}
        wait_seconds = int(selectors.get("wait_time_seconds", 2))

        # Select engine
        if job.engine.lower() == "selenium":
            engine_impl = SeleniumScraperEngine()
        else:
            engine_impl = PlaywrightScraperEngine()

        result = await engine_impl.scrape(
            url=job.target_url,
            selectors=selectors,
            wait_seconds=wait_seconds,
            take_screenshot=True
        )

        job.execution_time = result.execution_time
        job.screenshot_path = result.screenshot_path
        job.error_log = "\n".join(result.logs) + (f"\nError: {result.error_message}" if result.error_message else "")

        if result.success:
            job.status = "completed"
            job.items_count = len(result.items)
            job.completed_at = datetime.utcnow()

            # Save items
            for item_data in result.items:
                db_item = ScrapedItem(
                    job_id=job.id,
                    title=item_data.get("title"),
                    url=item_data.get("url"),
                    price_or_value=item_data.get("price_or_value"),
                    content=item_data.get("content"),
                    raw_payload=json.dumps(item_data.get("raw_payload", {})),
                )
                db.add(db_item)
        else:
            job.status = "failed"
            job.completed_at = datetime.utcnow()

        db.commit()

    except Exception as e:
        if job:
            job.status = "failed"
            job.error_log = f"Unhandled pipeline exception: {str(e)}"
            job.completed_at = datetime.utcnow()
            db.commit()
    finally:
        db.close()


async def check_and_run_schedules():
    """Background task loop checking active periodic schedules."""
    db: Session = SessionLocal()
    try:
        schedules = db.query(ScrapeSchedule).filter(ScrapeSchedule.is_active == True).all()
        now = datetime.utcnow()

        for sched in schedules:
            is_due = False
            if not sched.last_run:
                is_due = True
            else:
                next_due = sched.last_run + timedelta(minutes=sched.interval_minutes)
                if now >= next_due:
                    is_due = True

            if is_due:
                # Create job
                new_job = ScrapeJob(
                    target_url=sched.target_url,
                    engine=sched.engine,
                    status="pending",
                    selector_config=sched.selector_config
                )
                db.add(new_job)
                sched.last_run = now
                db.commit()
                db.refresh(new_job)

                # Trigger background job task
                asyncio.create_task(run_scrape_job(new_job.id))

    except Exception as e:
        print(f"[Scheduler Error] {str(e)}")
    finally:
        db.close()
