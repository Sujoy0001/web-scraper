import pytest
import json
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.database import Base, get_db
from app.main import app
from app.models import ScrapeJob, ScrapedItem, ScrapeSchedule
from app.exporters.csv_exporter import generate_csv_response, generate_json_response

# Setup test DB
TEST_DB_URL = "sqlite:///./test_web_scraper.db"
engine = create_engine(TEST_DB_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db
client = TestClient(app)


@pytest.fixture(autouse=True)
def setup_test_db():
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


def test_dashboard_home_route():
    response = client.get("/")
    assert response.status_code == 200
    assert "ScrapePulse" in response.text


def test_api_jobs_list_empty():
    response = client.get("/api/jobs")
    assert response.status_code == 200
    assert response.json() == []


def test_trigger_job_via_json():
    payload = {
        "target_url": "https://quotes.toscrape.com/js/",
        "engine": "playwright",
        "item_selector": ".quote",
        "title_selector": ".text",
        "price_selector": ".author",
        "link_selector": "a",
        "wait_time_seconds": 1
    }
    response = client.post("/api/jobs/json", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["message"] == "Job queued successfully"
    assert "job_id" in data


def test_csv_export_endpoint():
    db = TestingSessionLocal()
    job = ScrapeJob(target_url="https://example.com", engine="playwright", status="completed", items_count=1)
    db.add(job)
    db.commit()
    db.refresh(job)

    item = ScrapedItem(job_id=job.id, title="Test Headline", price_or_value="$19.99", url="https://example.com/1", content="Sample content")
    db.add(item)
    db.commit()
    db.close()

    response = client.get("/api/export/csv")
    assert response.status_code == 200
    assert "text/csv" in response.headers["content-type"]
    assert "Test Headline" in response.text
    assert "$19.99" in response.text


def test_json_export_endpoint():
    db = TestingSessionLocal()
    job = ScrapeJob(target_url="https://example.com", engine="selenium", status="completed", items_count=1)
    db.add(job)
    db.commit()
    db.refresh(job)

    item = ScrapedItem(job_id=job.id, title="JSON Sample", price_or_value="Author X", url="https://example.com/2", content="JSON item content")
    db.add(item)
    db.commit()
    db.close()

    response = client.get("/api/export/json")
    assert response.status_code == 200
    assert "application/json" in response.headers["content-type"]
    data = response.json()
    assert len(data) == 1
    assert data[0]["title"] == "JSON Sample"
