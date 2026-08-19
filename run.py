import sys
import subprocess
import argparse
import uvicorn
from app.database import init_db


def main():
    parser = argparse.ArgumentParser(description="Automated Web Scraper & FastAPI Dashboard Runner")
    parser.add_argument("--host", default="127.0.0.1", help="Host address to bind (default: 127.0.0.1)")
    parser.add_argument("--port", type=int, default=8000, help="Port to bind (default: 8000)")
    parser.add_argument("--init-db-only", action="store_true", help="Initialize SQLite DB schema and exit")
    parser.add_argument("--reload", action="store_true", help="Enable Uvicorn auto-reload")
    args = parser.parse_args()

    print("==========================================================")
    print("  ScrapePulse — Web Scraping & Orchestration Platform    ")
    print("==========================================================")

    print("[1/2] Initializing SQLite database schema...")
    init_db()
    print("      -> SQLite Database Initialized.")

    if args.init_db_only:
        print("Done (--init-db-only flag set).")
        return

    print(f"[2/2] Starting FastAPI Uvicorn Server at http://{args.host}:{args.port}")
    print("      -> Open your browser to access the Interactive Dashboard!")
    print("----------------------------------------------------------")

    uvicorn.run("app.main:app", host=args.host, port=args.port, reload=args.reload)


if __name__ == "__main__":
    main()
