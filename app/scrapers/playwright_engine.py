import os
import time
import asyncio
from typing import Optional, Dict, List, Any
from pathlib import Path
from playwright.async_api import async_playwright
from app.scrapers.base import BaseScraper, ScrapedResult

SCREENSHOTS_DIR = Path("./static/screenshots")
SCREENSHOTS_DIR.mkdir(parents=True, exist_ok=True)


class PlaywrightScraperEngine(BaseScraper):
    """Playwright engine for dynamic JavaScript-rendered web pages."""

    async def scrape(
        self,
        url: str,
        selectors: Optional[Dict[str, str]] = None,
        wait_seconds: int = 2,
        take_screenshot: bool = True
    ) -> ScrapedResult:
        start_time = time.time()
        logs = [f"[Playwright] Navigating to {url}"]
        selectors = selectors or {}
        item_selector = selectors.get("item_selector", "").strip()
        title_selector = selectors.get("title_selector", "").strip()
        price_selector = selectors.get("price_selector", "").strip()
        link_selector = selectors.get("link_selector", "").strip()

        screenshot_rel_path = None
        extracted_items: List[Dict[str, Any]] = []

        try:
            async with async_playwright() as p:
                browser = await p.chromium.launch(headless=True)
                context = await browser.new_context(
                    user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
                )
                page = await context.new_page()

                # Navigate and wait for DOM load & dynamic scripts
                await page.goto(url, wait_until="domcontentloaded", timeout=30000)
                logs.append(f"[Playwright] Page loaded. Waiting {wait_seconds}s for dynamic JS execution...")
                await page.wait_for_timeout(wait_seconds * 1000)

                # Capture screenshot
                if take_screenshot:
                    filename = f"playwright_{int(time.time())}.png"
                    filepath = SCREENSHOTS_DIR / filename
                    await page.screenshot(path=str(filepath), full_page=False)
                    screenshot_rel_path = f"/static/screenshots/{filename}"
                    logs.append(f"[Playwright] Screenshot captured: {screenshot_rel_path}")

                # Extract content using rules or automatic container detection
                if item_selector:
                    logs.append(f"[Playwright] Querying container selector '{item_selector}'...")
                    elements = await page.query_selector_all(item_selector)
                    logs.append(f"[Playwright] Found {len(elements)} matching container elements.")

                    for idx, el in enumerate(elements):
                        title = None
                        price = None
                        item_url = None

                        if title_selector:
                            title_el = await el.query_selector(title_selector)
                            if title_el:
                                title = (await title_el.inner_text()).strip()

                        if price_selector:
                            price_el = await el.query_selector(price_selector)
                            if price_el:
                                price = (await price_el.inner_text()).strip()

                        if link_selector:
                            link_el = await el.query_selector(link_selector)
                            if link_el:
                                item_url = await link_el.get_attribute("href")

                        # Fallback title if empty
                        if not title:
                            full_text = (await el.inner_text()).strip()
                            title = full_text[:120].replace("\n", " ") if full_text else f"Item #{idx + 1}"

                        extracted_items.append({
                            "title": title,
                            "price_or_value": price or "N/A",
                            "url": item_url or url,
                            "content": (await el.inner_text()).strip() if el else "",
                            "raw_payload": {"index": idx, "selector_used": item_selector}
                        })
                else:
                    # Auto fallback extraction: parse headings, links, or text blocks
                    logs.append("[Playwright] No container selector provided. Executing smart element auto-detection...")
                    headings = await page.query_selector_all("h1, h2, h3, .title, article, .item, li")
                    logs.append(f"[Playwright] Found {len(headings)} potential structured blocks.")

                    for idx, h in enumerate(headings[:25]):
                        text = (await h.inner_text()).strip()
                        if text:
                            # Try to find sub link
                            sub_link = await h.query_selector("a")
                            href = await sub_link.get_attribute("href") if sub_link else url
                            extracted_items.append({
                                "title": text[:150].replace("\n", " "),
                                "price_or_value": "N/A",
                                "url": href,
                                "content": text,
                                "raw_payload": {"auto_detected": True, "index": idx}
                            })

                await browser.close()

            exec_time = time.time() - start_time
            logs.append(f"[Playwright] Scraping completed successfully in {exec_time:.2f}s. Total items: {len(extracted_items)}")
            return ScrapedResult(
                success=True,
                items=extracted_items,
                screenshot_path=screenshot_rel_path,
                execution_time=exec_time,
                logs=logs
            )

        except Exception as e:
            exec_time = time.time() - start_time
            logs.append(f"[Playwright Error] Failed scraping {url}: {str(e)}")
            return ScrapedResult(
                success=False,
                items=[],
                screenshot_path=screenshot_rel_path,
                execution_time=exec_time,
                error_message=str(e),
                logs=logs
            )
