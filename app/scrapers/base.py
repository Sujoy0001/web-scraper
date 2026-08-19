from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional


@dataclass
class ScrapedResult:
    success: bool
    items: List[Dict[str, Any]] = field(default_factory=list)
    screenshot_path: Optional[str] = None
    execution_time: float = 0.0
    error_message: Optional[str] = None
    logs: List[str] = field(default_factory=list)


class BaseScraper(ABC):

    @abstractmethod
    async def scrape(
        self,
        url: str,
        selectors: Optional[Dict[str, str]] = None,
        wait_seconds: int = 2,
        take_screenshot: bool = True
    ) -> ScrapedResult:
        """Execute web scraping on target URL with given CSS/XPath selectors."""
        pass
