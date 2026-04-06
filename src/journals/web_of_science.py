"""Web of Science scraper using Playwright.

⚠️  Web of Science requires an active institutional subscription.
    Access is typically granted by IP range (campus network / VPN).
"""
from __future__ import annotations

import re
from typing import List, Optional
from urllib.parse import urlencode

from bs4 import BeautifulSoup

from src.journals.base import BaseScraper
from src.logger import get_logger
from src.models import Article

_log = get_logger(__name__)


class WebOfScienceScraper(BaseScraper):
    """
    Search parameters
    -----------------
    query         : search terms (WoS syntax supported, e.g. 'TS=(rag)')
    year_from     : earliest publication year
    year_to       : latest   publication year
    sort_by       : "relevance" | "date" | "cited" | "usage"
    document_type : "" | "Article" | "Review" | "Proceedings Paper"
    search_field  : "TS" (topic) | "TI" (title) | "AU" (author) | "ALL" (all fields)

    Note: Requires subscription access. Use within institutional network or VPN.
    """

    SOURCE = "web_of_science"
    BASE_URL = "https://www.webofscience.com/wos/woscc/basic-search"
    RESULTS_SELECTOR = "app-records-list, wos-records-list"

    POPUP_SELECTORS = BaseScraper.POPUP_SELECTORS + [
        "#onetrust-accept-btn-handler",
        "button[id='pendo-button-']",
    ]

    _SORT_MAP = {
        "relevance": "RS",
        "date": "PY",
        "cited": "TC",
        "usage": "U1",
    }

    def __init__(
        self,
        query: str,
        year_from: Optional[int] = None,
        year_to: Optional[int] = None,
        sort_by: str = "relevance",
        document_type: str = "",
        search_field: str = "TS",
    ):
        super().__init__(query, year_from, year_to, sort_by)
        self.document_type = document_type
        self.search_field = search_field

    def build_url(self, page: int = 1) -> str:
        # WoS uses a JavaScript SPA — the URL below is the initial navigation target.
        # Query parameters are then handled via the JS app state.
        query_str = f"{self.search_field}=({self.query})"
        params: dict = {
            "query": query_str,
            "sortBy": self._SORT_MAP.get(self.sort_by, "RS"),
            "page": page,
        }
        if self.year_from:
            params["yearFrom"] = self.year_from
        if self.year_to:
            params["yearTo"] = self.year_to
        if self.document_type:
            params["docType"] = self.document_type
        return f"{self.BASE_URL}?{urlencode(params)}"

    async def scrape_page(self, page_num: int = 1):
        """Override to add extra wait for WoS's heavy JavaScript rendering."""
        import asyncio
        from src.tools.playright_client import PlaywrightClient

        url = self.build_url(page_num)
        client = PlaywrightClient()
        try:
            await client.start()
            await client.goto(url)
            await asyncio.sleep(5)  # WoS is slow to render

            await self._dismiss_popups(client.page)

            # Wait for any record list component
            for selector in ["app-records-list", "wos-records-list", ".records-list", ".search-results"]:
                try:
                    await client.page.wait_for_selector(selector, timeout=15000)
                    break
                except Exception:
                    pass

            await client._resolve_captcha()
            await asyncio.sleep(2)

            soup = await client.get_content()
            return self.parse_results(soup)
        finally:
            await client.close()

    def parse_results(self, soup: BeautifulSoup) -> List[Article]:
        articles: List[Article] = []

        results = (
            soup.find_all("app-record")
            or soup.find_all("div", {"class": re.compile(r"record-card|search-result-item")})
        )
        _log.debug("[%s] Found %d raw result elements", self.SOURCE, len(results))
        if not results:
            _log.warning(
                "[%s] No results found — WoS is a heavy SPA; possible subscription/login wall or insufficient wait time",
                self.SOURCE,
            )

        for result in results:
            try:
                title_elem = result.find("a", {"class": re.compile(r"title|record-title")}) or result.find("h3") or result.find("h2")
                title = title_elem.get_text(strip=True) if title_elem else None
                href = title_elem.get("href", "") if title_elem else ""
                link = f"https://www.webofscience.com{href}" if href.startswith("/") else href

                if not title or not link:
                    continue

                abstract_elem = result.find("p", {"class": re.compile(r"abstract")}) or result.find("div", {"class": re.compile(r"abstract")})
                description = abstract_elem.get_text(strip=True) if abstract_elem else None

                date_elem = result.find("span", {"class": re.compile(r"year|date|pub-year")})
                date = None
                if date_elem:
                    m = re.search(r"\b(19|20)\d{2}\b", date_elem.get_text())
                    date = m.group(0) if m else None

                authors_elem = result.find("span", {"class": re.compile(r"author")}) or result.find("div", {"class": re.compile(r"authors")})
                authors: List[str] = []
                if authors_elem:
                    authors = [a.strip() for a in re.split(r",|;", authors_elem.get_text()) if a.strip()]

                cite_elem = result.find("span", {"class": re.compile(r"citations|cited")})
                citation = None
                if cite_elem:
                    m = re.search(r"\d+", cite_elem.get_text())
                    citation = int(m.group(0)) if m else None

                doi_elem = result.find("a", {"href": re.compile(r"doi\.org")}) or result.find("span", {"class": re.compile(r"doi")})
                doi = None
                if doi_elem:
                    doi = re.sub(r"https?://doi\.org/", "", doi_elem.get("href", doi_elem.get_text(strip=True)))

                articles.append(
                    Article(
                        title=title,
                        link=link,
                        description=description,
                        date=date,
                        citation=citation,
                        authors=authors or None,
                        doi=doi,
                        source=self.SOURCE,
                    )
                )
            except Exception as exc:
                _log.warning("[%s] Skipping malformed result element: %s", self.SOURCE, exc)
                continue
        return articles
