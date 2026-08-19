from datetime import datetime
import json
from sqlalchemy import Column, Integer, String, Text, DateTime, Float, ForeignKey, Boolean
from sqlalchemy.orm import relationship
from app.database import Base


class ScrapeJob(Base):
    __tablename__ = "scrape_jobs"

    id = Column(Integer, primary_key=True, index=True)
    target_url = Column(String(500), nullable=False)
    engine = Column(String(50), nullable=False, default="playwright")  # 'playwright' or 'selenium'
    status = Column(String(50), nullable=False, default="pending")     # 'pending', 'running', 'completed', 'failed'
    items_count = Column(Integer, default=0)
    execution_time = Column(Float, default=0.0)
    error_log = Column(Text, nullable=True)
    screenshot_path = Column(String(500), nullable=True)
    selector_config = Column(Text, nullable=True)  # JSON string of selector rules
    created_at = Column(DateTime, default=datetime.utcnow)
    completed_at = Column(DateTime, nullable=True)

    items = relationship("ScrapedItem", back_populates="job", cascade="all, delete-orphan")

    def to_dict(self):
        return {
            "id": self.id,
            "target_url": self.target_url,
            "engine": self.engine,
            "status": self.status,
            "items_count": self.items_count,
            "execution_time": round(self.execution_time, 2) if self.execution_time else 0.0,
            "error_log": self.error_log,
            "screenshot_path": self.screenshot_path,
            "selector_config": json.loads(self.selector_config) if self.selector_config else {},
            "created_at": self.created_at.strftime("%Y-%m-%d %H:%M:%S") if self.created_at else None,
            "completed_at": self.completed_at.strftime("%Y-%m-%d %H:%M:%S") if self.completed_at else None,
        }


class ScrapedItem(Base):
    __tablename__ = "scraped_items"

    id = Column(Integer, primary_key=True, index=True)
    job_id = Column(Integer, ForeignKey("scrape_jobs.id"), nullable=False)
    title = Column(String(500), nullable=True)
    url = Column(String(500), nullable=True)
    price_or_value = Column(String(100), nullable=True)
    content = Column(Text, nullable=True)
    raw_payload = Column(Text, nullable=True)  # Stored JSON string
    created_at = Column(DateTime, default=datetime.utcnow)

    job = relationship("ScrapeJob", back_populates="items")

    def to_dict(self):
        return {
            "id": self.id,
            "job_id": self.job_id,
            "title": self.title,
            "url": self.url,
            "price_or_value": self.price_or_value,
            "content": self.content,
            "raw_payload": json.loads(self.raw_payload) if self.raw_payload else {},
            "created_at": self.created_at.strftime("%Y-%m-%d %H:%M:%S") if self.created_at else None,
        }


class ScrapeSchedule(Base):
    __tablename__ = "scrape_schedules"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(200), nullable=False)
    target_url = Column(String(500), nullable=False)
    engine = Column(String(50), nullable=False, default="playwright")
    selector_config = Column(Text, nullable=True)
    interval_minutes = Column(Integer, nullable=False, default=60)
    is_active = Column(Boolean, default=True)
    last_run = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "target_url": self.target_url,
            "engine": self.engine,
            "selector_config": json.loads(self.selector_config) if self.selector_config else {},
            "interval_minutes": self.interval_minutes,
            "is_active": self.is_active,
            "last_run": self.last_run.strftime("%Y-%m-%d %H:%M:%S") if self.last_run else "Never",
            "created_at": self.created_at.strftime("%Y-%m-%d %H:%M:%S") if self.created_at else None,
        }
