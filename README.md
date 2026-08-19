# ScrapePulse — Automated Web Scraping & Orchestration Platform

A production-grade, full-stack automated web scraping system featuring a modern **FastAPI** web dashboard, dual browser extraction engines (**Playwright** & **Selenium WebDriver**), **Celery** & async task queue orchestration, **SQLite** database persistence, and streaming **CSV/JSON** data export capabilities.

---

## 🌟 Resume Project Highlights & Bullet Points

> **Python Developer Intern — Codec Technologies** (Jul 2026 – Aug 2026)
> * **Engineered Dynamic Scraping Engines**: Developed high-performance web scrapers using **Playwright** and **Selenium WebDriver** to parse dynamic, JavaScript-rendered single-page applications (SPAs) and dynamic DOM structures inaccessible to traditional parsing libraries.
> * **Architected FastAPI Management Dashboard**: Designed an interactive **FastAPI** web frontend allowing users to initiate on-demand scrapes, inspect real-time job execution logs, configure CSS/XPath target selectors, and view data analytics.
> * **Built Asynchronous Task Pipeline**: Integrated **Celery** and async task scheduling to orchestrate periodic re-scraping jobs, eliminating manual refresh workflows and ensuring up-to-date data ingestion.
> * **Database Persistence & Data Exporter**: Structured data storage using **SQLite** with deduplication logic, building direct **CSV** and **JSON** export engines for downstream data reporting.
> * **Stack**: Python 3.11, FastAPI, Playwright, Selenium, Celery, SQLite, SQLAlchemy, Jinja2, Tailwind CSS, Git/GitHub

---

## 🏗️ System Architecture

```mermaid
graph TD
    User([User / API Client]) -->|Web Dashboard / REST API| FastAPI[FastAPI Server]
    FastAPI -->|Queue Job| TaskQueue[Async Task Scheduler / Celery]
    TaskQueue -->|Engine: Playwright| Playwright[Playwright Async Chromium]
    TaskQueue -->|Engine: Selenium| Selenium[Headless Chrome WebDriver]
    Playwright -->|Extracted Data + Screenshots| Processing[Data Parser & Deduplicator]
    Selenium -->|Extracted Data + Screenshots| Processing
    Processing -->|Store Records| SQLite[(SQLite Database)]
    SQLite -->|Stream File| Exporter[CSV / JSON Data Exporter]
    Exporter -->|Download Attachment| User
```

---

## 🚀 Quick Start Guide

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. Install Playwright Browsers (Required for Playwright Engine)
```bash
playwright install chromium
```

### 3. Run the Application
Launch the server with automatic SQLite database initialization:
```bash
python run.py
```

Access the interactive dashboard in your browser:
👉 **[http://127.0.0.1:8000](http://127.0.0.1:8000)**

---

## 📖 API Documentation

### Web Routes & Dashboard
* `GET /` — Interactive web dashboard (Overview, Scraper Studio, Jobs Queue, Data Explorer, Schedules).

### Job Execution & REST Endpoints
* `POST /api/jobs/trigger` — Trigger scrape job via Form submission (HTML UI).
* `POST /api/jobs/json` — Trigger scrape job via JSON body payload.
* `GET /api/jobs` — Retrieve list of all scrape job executions.
* `GET /api/jobs/{job_id}` — Retrieve detailed job metrics and scraped items.
* `GET /api/items` — List all extracted items from SQLite.

### Data Export Endpoints
* `GET /api/export/csv` — Stream and download CSV file containing all scraped items (or filtered by `?job_id=X`).
* `GET /api/export/json` — Download JSON payload of scraped items.

### Schedule Rules
* `POST /api/schedules/create` — Add automated periodic re-scraping schedule rule.

---

## 🧪 Running Automated Tests

Run the complete test suite with `pytest`:
```bash
pytest tests/test_scrapers.py -v
```

---

## 📂 Project Structure

```
├── app/
│   ├── main.py              # FastAPI server app, Web & REST routes
│   ├── database.py          # SQLAlchemy SQLite connection & session management
│   ├── models.py            # ORM models (ScrapeJob, ScrapedItem, ScrapeSchedule)
│   ├── schemas.py           # Pydantic validation schemas
│   ├── scrapers/            # Web scraping engines
│   │   ├── base.py          # Abstract BaseScraper interface
│   │   ├── playwright_engine.py # Playwright async browser automation
│   │   └── selenium_engine.py   # Selenium WebDriver engine
│   ├── exporters/           # File exporter modules
│   │   └── csv_exporter.py  # CSV & JSON streaming response generators
│   ├── tasks/               # Background task queue & periodic scheduler
│   │   ├── celery_app.py    # Celery app configuration
│   │   └── scheduler.py     # Async job execution & periodic loop
│   └── templates/           # Jinja2 HTML templates
│       ├── base.html        # Layout wrapper & Tailwind navigation
│       └── index.html       # Full interactive dashboard UI
├── tests/
│   └── test_scrapers.py     # Pytest automated test suite
├── run.py                   # Main CLI entrypoint script
├── requirements.txt         # Python project dependencies
└── README.md                # Documentation & Architecture
```
