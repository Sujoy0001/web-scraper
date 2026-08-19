from typing import Optional
from pydantic import BaseModel, ConfigDict, Field


class ScrapeJobCreate(BaseModel):
    target_url: str = Field(..., json_schema_extra={"example": "https://quotes.toscrape.com/js/"})
    engine: str = Field("playwright", description="Rendering engine: 'playwright' or 'selenium'")
    item_selector: Optional[str] = Field(".quote", description="CSS selector for repeated container items")
    title_selector: Optional[str] = Field(".text", description="CSS selector relative to container for item title")
    price_selector: Optional[str] = Field(".author", description="CSS selector relative to container for price/author/meta")
    link_selector: Optional[str] = Field("a", description="CSS selector relative to container for link")
    wait_time_seconds: Optional[int] = Field(2, description="Time in seconds to wait for dynamic JS execution")


class ScheduleCreate(BaseModel):
    name: str = Field(..., json_schema_extra={"example": "Hourly Quote Sync"})
    target_url: str = Field(..., json_schema_extra={"example": "https://quotes.toscrape.com/js/"})
    engine: str = Field("playwright", description="'playwright' or 'selenium'")
    interval_minutes: int = Field(60, ge=1, description="Interval between re-scrapes in minutes")
    item_selector: Optional[str] = Field(".quote")
    title_selector: Optional[str] = Field(".text")
    price_selector: Optional[str] = Field(".author")
    link_selector: Optional[str] = Field("a")


class ScrapeJobResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    target_url: str
    engine: str
    status: str
    items_count: int
    execution_time: float
    error_log: Optional[str] = None
    screenshot_path: Optional[str] = None
    created_at: Optional[str] = None
    completed_at: Optional[str] = None


class ScrapedItemResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    job_id: int
    title: Optional[str] = None
    url: Optional[str] = None
    price_or_value: Optional[str] = None
    content: Optional[str] = None
    created_at: Optional[str] = None
