"""IEEE Xplore scraper using Playwright."""

from __future__ import annotations

import asyncio
import re
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import List, Optional
from urllib.parse import quote

from bs4 import BeautifulSoup
from playwright.async_api import async_playwright

from src.journals.base import BaseScraper
from src.logger import get_logger
from src.models import Article

_log = get_logger(__name__)

# IEEE-compatible user agents (modern browsers only)
IEEE_USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:121.0) Gecko/20100101 Firefox/121.0",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10.15; rv:121.0) Gecko/20100101 Firefox/121.0",
    "Mozilla/5.0 (X11; Linux x86_64; rv:121.0) Gecko/20100101 Firefox/121.0",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.1 Safari/605.1.15",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36 Edg/120.0.0.0",
]

# IEEE-compatible headers
IEEE_HEADERS = {
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8",
    "Accept-Encoding": "gzip, deflate, br",
    "Accept-Language": "en-US,en;q=0.9",
    "Cache-Control": "max-age=0",
    "DNT": "1",
    "Referer": "https://ieeexplore.ieee.org/",
    "Sec-Ch-Ua": '"Not_A Brand";v="8", "Chromium";v="120"',
    "Sec-Ch-Ua-Mobile": "?0",
    "Sec-Ch-Ua-Platform": '"Windows"',
    "Sec-Fetch-Dest": "document",
    "Sec-Fetch-Mode": "navigate",
    "Sec-Fetch-Site": "same-origin",
    "Upgrade-Insecure-Requests": "1",
}


class IEEEScraper(BaseScraper):
    """
    Search parameters
    -----------------
    query            : search terms
    year_from        : earliest publication year
    year_to          : latest  publication year
    sort_by          : "relevance" | "newest" | "oldest" | "most_cited"
    content_type     : "" | "Conferences" | "Journals" | "Books" | "Standards"
    results_per_page : 10 | 25 | 50 | 100
    max_workers      : number of threads for parallel fetching (default: 5)
    """

    SOURCE = "ieee"
    BASE_URL = "https://ieeexplore.ieee.org/search/searchresult.jsp"
    RESULTS_SELECTOR = "xpl-results-item, .List-results-items"

    _SORT_MAP = {
        "relevance": "relevance",
        "newest": "newest",
        "oldest": "oldest",
        "most_cited": "citations",
    }

    def __init__(
        self,
        query: str,
        year_from: Optional[int] = None,
        year_to: Optional[int] = None,
        sort_by: str = "relevance",
        content_type: str = "",
        results_per_page: int = 25,
        max_workers: int = 5,
    ):
        super().__init__(query, year_from, year_to, sort_by)
        self.content_type = content_type
        self.results_per_page = results_per_page
        self.max_workers = max_workers

    def build_url(self, page: int = 1) -> str:
        encoded_query = quote(f'("All Metadata":{self.query})')
        url = f"{self.BASE_URL}?action=search&newsearch=true&matchBoolean=true&queryText={encoded_query}&pageNumber={page}&rowsPerPage={self.results_per_page}"
        if self.year_from or self.year_to:
            yf = self.year_from or 1950
            yt = self.year_to or 2099
            url += f"&ranges={yf}_{yt}_Year"
        sort = self._SORT_MAP.get(self.sort_by, "relevance")
        url += f"&sortType={sort}"
        if self.content_type:
            url += f"&newsearch=true&contentType={self.content_type}"
        return url

    async def _fetch_page_playwright(
        self, page_num: int
    ) -> tuple[int, BeautifulSoup | None]:
        """Fetch single page with IEEE-specific headers and user agent."""
        url = self.build_url(page_num)
        import random

        user_agent = random.choice(IEEE_USER_AGENTS)

        try:
            playwright = await async_playwright().start()
            browser = await playwright.chromium.launch(headless=True)

            # Add custom headers via context
            context = await browser.new_context(user_agent=user_agent)

            # Set extra HTTP headers
            await context.set_extra_http_headers(IEEE_HEADERS)

            page = await context.new_page()

            _log.info(
                "[%s] Fetching page %d with UA: %s",
                self.SOURCE,
                page_num,
                user_agent[:50],
            )

            await page.goto(url, timeout=15000, wait_until="networkidle")
            await asyncio.sleep(2)  # Wait for JS to render

            # Get page content
            html = await page.content()
            soup = BeautifulSoup(html, "html.parser")

            await page.close()
            await context.close()
            await browser.close()
            await playwright.stop()

            return page_num, soup

        except Exception as e:
            _log.error("[%s] Error fetching page %d: %s", self.SOURCE, page_num, e)
            return page_num, None

    def parse_results(self, soup: BeautifulSoup) -> List[Article]:
        articles: List[Article] = []

        # IEEE renders via web components — try multiple selectors
        results = soup.find_all("div", {"class": re.compile(r"List-results-items")})
        if not results:
            results = soup.find_all("xpl-results-item")
        _log.debug("[%s] Found %d raw result elements", self.SOURCE, len(results))
        if not results:
            _log.warning(
                "[%s] No result elements found — page may not have rendered (JS-heavy SPA)",
                self.SOURCE,
            )

        for result in results:
            try:
                title_elem = result.find("h3") or result.find("h2")
                link_elem = title_elem.find("a") if title_elem else None

                title = title_elem.get_text(strip=True) if title_elem else None
                href = link_elem.get("href", "") if link_elem else ""
                link = (
                    f"https://ieeexplore.ieee.org{href}"
                    if href.startswith("/")
                    else href
                )

                if not title or not link:
                    continue

                authors_elem = result.find(
                    "p", {"class": re.compile(r"author")}
                ) or result.find("span", {"class": re.compile(r"author")})
                authors: List[str] = []
                if authors_elem:
                    authors = [
                        a.strip()
                        for a in authors_elem.get_text().split(";")
                        if a.strip()
                    ]

                abstract_elem = result.find("div", {"class": re.compile(r"abstract")})
                description = (
                    abstract_elem.get_text(strip=True) if abstract_elem else None
                )

                date_elem = result.find(
                    "div", {"class": re.compile(r"publisher-info|pub-info")}
                ) or result.find("span", {"class": re.compile(r"year")})
                date = None
                if date_elem:
                    m = re.search(r"\b(19|20)\d{2}\b", date_elem.get_text())
                    date = m.group(0) if m else None

                doi_elem = result.find("a", {"href": re.compile(r"doi\.org")})
                doi = None
                if doi_elem:
                    doi = re.sub(r"https?://doi\.org/", "", doi_elem.get("href", ""))

                # If still no DOI, try to extract from link
                if not doi:
                    doi = self.extract_doi_from_link(link)

                articles.append(
                    Article(
                        title=title,
                        link=link,
                        description=description,
                        date=date,
                        authors=authors or None,
                        doi=doi,
                        source=self.SOURCE,
                    )
                )
            except Exception as exc:
                _log.warning(
                    "[%s] Skipping malformed result element: %s", self.SOURCE, exc
                )
                continue
        return articles

    async def run(self, pages: int = 1) -> List[Article]:
        """Scrape multiple pages using thread pool for parallel requests (max 5 workers)."""
        _log.info(
            "[%s] Starting scrape with %d workers — query=%r pages=%d",
            self.SOURCE,
            self.max_workers,
            self.query,
            pages,
        )

        all_articles: List[Article] = []

        # Prepare page numbers
        page_nums = list(range(1, pages + 1))
        page_results = {}

        # Use ThreadPoolExecutor for thread-based parallelization
        with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            futures = {
                executor.submit(
                    asyncio.run, self._fetch_page_playwright(page_num)
                ): page_num
                for page_num in page_nums
            }

            for future in as_completed(futures):
                try:
                    page_num, soup = future.result()
                    page_results[page_num] = soup
                    _log.debug("[%s] Retrieved page %d", self.SOURCE, page_num)
                except Exception as e:
                    _log.error("[%s] Error processing future: %s", self.SOURCE, e)

        # Process results in order
        for page_num in sorted(page_results.keys()):
            soup = page_results[page_num]
            if soup:
                articles = self.parse_results(soup)
                self.save(articles)
                all_articles.extend(articles)
                _log.info(
                    "[%s] Page %d — %d articles parsed",
                    self.SOURCE,
                    page_num,
                    len(articles),
                )
            else:
                _log.warning("[%s] Page %d returned no results", self.SOURCE, page_num)

        _log.info(
            "[%s] Run complete — total articles: %d", self.SOURCE, len(all_articles)
        )
        return all_articles
