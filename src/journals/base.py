from __future__ import annotations

import asyncio
import re
import time
from abc import ABC, abstractmethod
from pathlib import Path
from typing import List, Optional

import requests
from requests.exceptions import ReadTimeout
from bs4 import BeautifulSoup

from src.config.settings import get_env
from src.logger import get_logger
from src.models import Article
from src.tools.playright_client import PlaywrightClient

_log = get_logger(__name__)
_cfg = get_env()


class BaseScraper(ABC):
    SOURCE: str = ""
    BASE_URL: str = ""
    RESULTS_SELECTOR: Optional[str] = None  # CSS selector to wait for before parsing

    # Common consent/cookie popup accept buttons across journals
    POPUP_SELECTORS: List[str] = [
        "#onetrust-accept-btn-handler",
        "#accept-all-cookies",
        ".cc-accept",
        "button[id*='accept'][id*='cookie']",
        "button[class*='accept'][class*='cookie']",
        "button[aria-label*='Accept all']",
        "button[aria-label*='accept all']",
        "[data-testid='cookie-accept']",
        "[data-action='accept-all']",
        "button.cookie-accept",
        ".gdpr-accept",
        "#cookieAccept",
        "button:has-text('Accept all')",
        "button:has-text('Accept All')",
        "button:has-text('I Accept')",
        "button:has-text('Agree')",
    ]

    def __init__(
        self,
        query: str,
        year_from: Optional[int] = None,
        year_to: Optional[int] = None,
        sort_by: str = "relevance",
    ):
        self.query = query
        self.year_from = year_from
        self.year_to = year_to
        self.sort_by = sort_by
        slug = re.sub(r"[^\w]+", "_", query).strip("_")
        self.output_file = Path(f"{_cfg.DATA_DIR}/{self.SOURCE}_{slug}.jsonl")
        self.output_file.parent.mkdir(parents=True, exist_ok=True)

    @abstractmethod
    def build_url(self, page: int = 1) -> str:
        raise NotImplementedError

    @abstractmethod
    def parse_results(self, soup: BeautifulSoup) -> List[Article]:
        raise NotImplementedError

    @staticmethod
    def extract_doi_from_link(link: str) -> Optional[str]:
        """Extract DOI from various link formats."""
        if not link:
            return None

        # Standard DOI pattern: 10.xxxx/xxxxx
        doi_match = re.search(r"10\.\d+/[^\s\"']+", link)
        if doi_match:
            doi = doi_match.group(0)
            # Clean up any trailing punctuation
            doi = re.sub(r"['\")]$", "", doi)
            return doi

        return None

    async def _dismiss_popups(self, page) -> None:
        """Try to click common consent/cookie popups."""
        for selector in self.POPUP_SELECTORS:
            try:
                element = await page.query_selector(selector)
                if element:
                    await element.click()
                    await asyncio.sleep(0.5)
                    _log.debug(
                        "[%s] Cookie popup dismissed via selector: %s",
                        self.SOURCE,
                        selector,
                    )
                    break
            except Exception:
                continue

    async def scrape_page(self, page_num: int = 1) -> List[Article]:
        url = self.build_url(page_num)
        _log.info("[%s] Scraping page %d — %s", self.SOURCE, page_num, url)
        client = PlaywrightClient()
        try:
            await client.start()
            await client.goto(url)
            await asyncio.sleep(2)

            await self._dismiss_popups(client.page)

            if self.RESULTS_SELECTOR:
                try:
                    await client.page.wait_for_selector(
                        self.RESULTS_SELECTOR,
                        timeout=30000,  # Increased from 15s to 30s
                    )
                    _log.debug(
                        "[%s] Results selector found: %s",
                        self.SOURCE,
                        self.RESULTS_SELECTOR,
                    )
                except Exception:
                    _log.warning(
                        "[%s] Results selector '%s' not found on page %d — page may be empty or structure changed",
                        self.SOURCE,
                        self.RESULTS_SELECTOR,
                        page_num,
                    )

            # Handle reCAPTCHA if present
            await client._resolve_captcha()
            await asyncio.sleep(1)

            soup = await client.get_content()
            articles = self.parse_results(soup)
            _log.info(
                "[%s] Page %d — %d articles parsed",
                self.SOURCE,
                page_num,
                len(articles),
            )
            if not articles:
                _log.warning(
                    "[%s] Page %d returned 0 articles — possible login wall, CAPTCHA, or HTML structure change",
                    self.SOURCE,
                    page_num,
                )
            return articles
        except Exception as exc:
            _log.error(
                "[%s] Failed to scrape page %d: %s",
                self.SOURCE,
                page_num,
                exc,
                exc_info=True,
            )
            return []
        finally:
            await client.close()

    def save(self, articles: List[Article]) -> None:
        """Append articles to data/<source>_<query>.jsonl."""
        try:
            with open(self.output_file, "a", encoding="utf-8") as f:
                for article in articles:
                    f.write(article.model_dump_json() + "\n")
            _log.debug(
                "[%s] Saved %d articles to %s",
                self.SOURCE,
                len(articles),
                self.output_file,
            )
        except OSError as exc:
            _log.error(
                "[%s] Could not write to %s: %s", self.SOURCE, self.output_file, exc
            )

    async def run(self, pages: int = 1) -> List[Article]:
        """Scrape `pages` pages, save each, and return all articles."""
        _log.info(
            "[%s] Starting run — query=%r pages=%d", self.SOURCE, self.query, pages
        )
        all_articles: List[Article] = []
        for p in range(1, pages + 1):
            articles = await self.scrape_page(p)
            self.save(articles)
            all_articles.extend(articles)
            if p < pages:
                await asyncio.sleep(_cfg.DELAY_SECONDS)
        _log.info(
            "[%s] Run complete — total articles: %d", self.SOURCE, len(all_articles)
        )
        return all_articles


class BaseHttpScraper(ABC):
    """Base for scrapers that use plain HTTP requests (no Playwright)."""

    SOURCE: str = ""
    BASE_URL: str = ""

    @property
    def HEADERS(self) -> dict:
        return {"User-Agent": _cfg.USER_AGENT}

    def __init__(
        self,
        query: str,
        year_from: Optional[int] = None,
        year_to: Optional[int] = None,
        sort_by: str = "relevance",
    ):
        self.query = query
        self.year_from = year_from
        self.year_to = year_to
        self.sort_by = sort_by
        slug = re.sub(r"[^\w]+", "_", query).strip("_")
        self.output_file = Path(f"{_cfg.DATA_DIR}/{self.SOURCE}_{slug}.jsonl")
        self.output_file.parent.mkdir(parents=True, exist_ok=True)

    @abstractmethod
    def build_url(self, page: int = 1) -> str:
        raise NotImplementedError

    @abstractmethod
    def _fetch(self, page: int) -> requests.Response:
        """Perform the HTTP request and return a Response."""
        raise NotImplementedError

    @abstractmethod
    def parse_results(self, response: requests.Response) -> List[Article]:
        raise NotImplementedError

    def scrape_page(self, page: int = 1) -> List[Article]:
        url = self.build_url(page)
        _log.info("[%s] Requesting page %d — %s", self.SOURCE, page, url)
        retries = _cfg.NUM_RETRIES
        for attempt in range(retries):
            try:
                resp = self._fetch(page)
            except ReadTimeout:
                wait = 5 * (attempt + 1)
                _log.warning(
                    "[%s] Read timeout on page %d (attempt %d/%d) — retrying in %ds",
                    self.SOURCE,
                    page,
                    attempt + 1,
                    retries,
                    wait,
                )
                time.sleep(wait)
                continue

            if resp.status_code == 429:
                _log.error(
                    "[%s] Rate limited (429) on page %d — aborting", self.SOURCE, page
                )
                return []

            if not resp.ok:
                _log.error(
                    "[%s] Unexpected HTTP %d on page %d: %s",
                    self.SOURCE,
                    resp.status_code,
                    page,
                    resp.text[:300],
                )
                resp.raise_for_status()

            articles = self.parse_results(resp)
            _log.info(
                "[%s] Page %d — %d articles parsed", self.SOURCE, page, len(articles)
            )
            return articles

        _log.error(
            "[%s] All %d attempts failed for page %d", self.SOURCE, retries, page
        )
        raise ReadTimeout(
            f"{self.SOURCE} did not respond after {retries} attempts (page {page})"
        )

    def save(self, articles: List[Article]) -> None:
        try:
            with open(self.output_file, "a", encoding="utf-8") as f:
                for article in articles:
                    f.write(article.model_dump_json() + "\n")
            _log.debug(
                "[%s] Saved %d articles to %s",
                self.SOURCE,
                len(articles),
                self.output_file,
            )
        except OSError as exc:
            _log.error(
                "[%s] Could not write to %s: %s", self.SOURCE, self.output_file, exc
            )

    def run(self, pages: int = 1) -> List[Article]:
        _log.info(
            "[%s] Starting run — query=%r pages=%d", self.SOURCE, self.query, pages
        )
        all_articles: List[Article] = []
        for p in range(1, pages + 1):
            articles = self.scrape_page(p)
            self.save(articles)
            all_articles.extend(articles)
            if p < pages:
                time.sleep(_cfg.DELAY_SECONDS)
        _log.info(
            "[%s] Run complete — total articles: %d", self.SOURCE, len(all_articles)
        )
        return all_articles
