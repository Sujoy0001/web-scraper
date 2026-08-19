import os
import time
import asyncio
from typing import Optional, Dict, List, Any
from pathlib import Path
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.chrome.service import Service
from app.scrapers.base import BaseScraper, ScrapedResult

SCREENSHOTS_DIR = Path("./static/screenshots")
SCREENSHOTS_DIR.mkdir(parents=True, exist_ok=True)


class SeleniumScraperEngine(BaseScraper):
    """Selenium WebDriver engine for dynamic JavaScript-rendered web pages."""

    async def scrape(
        self,
        url: str,
        selectors: Optional[Dict[str, str]] = None,
        wait_seconds: int = 2,
        take_screenshot: bool = True
    ) -> ScrapedResult:
        # Run blocking Selenium commands in a separate executor thread
        return await asyncio.to_thread(
            self._scrape_sync, url, selectors, wait_seconds, take_screenshot
        )

    def _scrape_sync(
        self,
        url: str,
        selectors: Optional[Dict[str, str]] = None,
        wait_seconds: int = 2,
        take_screenshot: bool = True
    ) -> ScrapedResult:
        start_time = time.time()
        logs = [f"[Selenium] Launching Chrome WebDriver for {url}"]
        selectors = selectors or {}
        item_selector = selectors.get("item_selector", "").strip()
        title_selector = selectors.get("title_selector", "").strip()
        price_selector = selectors.get("price_selector", "").strip()
        link_selector = selectors.get("link_selector", "").strip()

        screenshot_rel_path = None
        extracted_items: List[Dict[str, Any]] = []
        driver = None

        try:
            chrome_options = Options()
            chrome_options.add_argument("--headless=new")
            chrome_options.add_argument("--disable-gpu")
            chrome_options.add_argument("--no-sandbox")
            chrome_options.add_argument("--disable-dev-shm-usage")
            chrome_options.add_argument("--window-size=1920,1080")
            chrome_options.add_argument(
                "user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
            )

            try:
                service = Service(ChromeDriverManager().install())
                driver = webdriver.Chrome(service=service, options=chrome_options)
            except Exception as driver_err:
                logs.append(f"[Selenium] Standard ChromeDriverManager failed ({driver_err}), attempting direct Chrome driver...")
                driver = webdriver.Chrome(options=chrome_options)

            driver.get(url)
            logs.append(f"[Selenium] Page loaded. Sleeping {wait_seconds}s for dynamic scripts...")
            time.sleep(wait_seconds)

            if take_screenshot:
                filename = f"selenium_{int(time.time())}.png"
                filepath = SCREENSHOTS_DIR / filename
                driver.save_screenshot(str(filepath))
                screenshot_rel_path = f"/static/screenshots/{filename}"
                logs.append(f"[Selenium] Screenshot saved to {screenshot_rel_path}")

            if item_selector:
                logs.append(f"[Selenium] Finding elements matching CSS '{item_selector}'...")
                elements = driver.find_elements(By.CSS_SELECTOR, item_selector)
                logs.append(f"[Selenium] Found {len(elements)} container elements.")

                for idx, el in enumerate(elements):
                    title = None
                    price = None
                    item_url = None

                    if title_selector:
                        try:
                            title_el = el.find_element(By.CSS_SELECTOR, title_selector)
                            title = title_el.text.strip()
                        except Exception:
                            pass

                    if price_selector:
                        try:
                            price_el = el.find_element(By.CSS_SELECTOR, price_selector)
                            price = price_el.text.strip()
                        except Exception:
                            pass

                    if link_selector:
                        try:
                            link_el = el.find_element(By.CSS_SELECTOR, link_selector)
                            item_url = link_el.get_attribute("href")
                        except Exception:
                            pass

                    if not title:
                        raw_text = el.text.strip()
                        title = raw_text[:120].replace("\n", " ") if raw_text else f"Item #{idx + 1}"

                    extracted_items.append({
                        "title": title,
                        "price_or_value": price or "N/A",
                        "url": item_url or url,
                        "content": el.text.strip() if el else "",
                        "raw_payload": {"index": idx, "engine": "selenium"}
                    })
            else:
                logs.append("[Selenium] Auto-detecting heading blocks...")
                elements = driver.find_elements(By.CSS_SELECTOR, "h1, h2, h3, article, .quote, li")
                for idx, el in enumerate(elements[:25]):
                    text = el.text.strip()
                    if text:
                        extracted_items.append({
                            "title": text[:150].replace("\n", " "),
                            "price_or_value": "N/A",
                            "url": url,
                            "content": text,
                            "raw_payload": {"auto_detected": True, "index": idx}
                        })

            exec_time = time.time() - start_time
            logs.append(f"[Selenium] Scraping complete in {exec_time:.2f}s. Total items: {len(extracted_items)}")
            return ScrapedResult(
                success=True,
                items=extracted_items,
                screenshot_path=screenshot_rel_path,
                execution_time=exec_time,
                logs=logs
            )

        except Exception as e:
            exec_time = time.time() - start_time
            logs.append(f"[Selenium Error] Failed scraping {url}: {str(e)}")
            return ScrapedResult(
                success=False,
                items=[],
                screenshot_path=screenshot_rel_path,
                execution_time=exec_time,
                error_message=str(e),
                logs=logs
            )
        finally:
            if driver:
                try:
                    driver.quit()
                except Exception:
                    pass
