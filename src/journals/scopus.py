"""Scopus scraper using Playwright.

⚠️  Scopus requires an active institutional or personal subscription.
    Access is typically granted by IP range (campus network / VPN).
    Without authentication the page redirects to a login wall.
"""
from __future__ import annotations

import re
from typing import List, Optional
from urllib.parse import urlencode, quote

from bs4 import BeautifulSoup

from src.journals.base import BaseScraper
from src.logger import get_logger
from src.models import Article

_log = get_logger(__name__)


class ScopusScraper(BaseScraper):
    """
    Search parameters
    -----------------
    query         : search terms (Scopus query syntax supported, e.g. 'TITLE-ABS-KEY(rag)')
    year_from     : earliest publication year
    year_to       : latest   publication year
    sort_by       : "relevance" | "date" | "cited"
    document_type : "" | "ar" (article) | "re" (review) | "cp" (conference paper)
    open_access   : restrict to open-access documents

    Note: Requires subscription access. Use within institutional network or VPN.
    """

    SOURCE = "scopus"
    BASE_URL = "https://www.scopus.com/results/results.uri"
    RESULTS_SELECTOR = ".resultHighlightedText, .docTitle"

    POPUP_SELECTORS = BaseScraper.POPUP_SELECTORS + [
        "#onetrust-accept-btn-handler",
        "button[data-action='accept-all']",
    ]

    _SORT_MAP = {
        "relevance": "plf-f",
        "date": "orig-load-date DESC",
        "cited": "citedby-count DESC",
    }

    def __init__(
        self,
        query: str,
        year_from: Optional[int] = None,
        year_to: Optional[int] = None,
        sort_by: str = "relevance",
        document_type: str = "",
        open_access: bool = False,
        results_per_page: int = 20,
    ):
        super().__init__(query, year_from, year_to, sort_by)
        self.document_type = document_type
        self.open_access = open_access
        self.results_per_page = results_per_page

    def build_url(self, page: int = 1) -> str:
        query = self.query
        if self.year_from and self.year_to:
            query += f" AND PUBYEAR > {self.year_from - 1} AND PUBYEAR < {self.year_to + 1}"
        elif self.year_from:
            query += f" AND PUBYEAR > {self.year_from - 1}"
        if self.document_type:
            query += f" AND DOCTYPE({self.document_type})"
        if self.open_access:
            query += " AND OA(all)"

        first = (page - 1) * self.results_per_page + 1
        params: dict = {
            "query": query,
            "sort": self._SORT_MAP.get(self.sort_by, "plf-f"),
            "first": first,
            "count": self.results_per_page,
        }
        return f"{self.BASE_URL}?{urlencode(params)}"

    def parse_results(self, soup: BeautifulSoup) -> List[Article]:
        articles: List[Article] = []

        results = (
            soup.find_all("div", {"class": re.compile(r"searchArea|resultRow")})
            or soup.find_all("tr", {"class": re.compile(r"resultRow")})
        )
        _log.debug("[%s] Found %d raw result elements", self.SOURCE, len(results))
        if not results:
            _log.warning(
                "[%s] No results found — possible login wall or subscription required (check VPN/institutional access)",
                self.SOURCE,
            )

        for result in results:
            try:
                title_elem = result.find("a", {"class": re.compile(r"docTitle|resultTitle")}) or result.find("span", {"class": "docTitle"})
                title = title_elem.get_text(strip=True) if title_elem else None
                href = title_elem.get("href", "") if title_elem else ""
                link = f"https://www.scopus.com{href}" if href.startswith("/") else href

                if not title or not link:
                    continue

                abstract_elem = result.find("span", {"class": re.compile(r"abstract")})
                description = abstract_elem.get_text(strip=True) if abstract_elem else None

                date_elem = result.find("span", {"class": re.compile(r"year|date")})
                date = None
                if date_elem:
                    m = re.search(r"\b(19|20)\d{2}\b", date_elem.get_text())
                    date = m.group(0) if m else None

                authors_elem = result.find("span", {"class": re.compile(r"authorEntry|authorName")}) or result.find("td", {"class": re.compile(r"author")})
                authors: List[str] = []
                if authors_elem:
                    authors = [a.strip() for a in re.split(r",|;", authors_elem.get_text()) if a.strip()]

                cite_elem = result.find("td", {"class": re.compile(r"citedby|cited")})
                citation = None
                if cite_elem:
                    m = re.search(r"\d+", cite_elem.get_text())
                    citation = int(m.group(0)) if m else None

                doi_elem = result.find("a", {"href": re.compile(r"doi\.org")})
                doi = None
                if doi_elem:
                    doi = re.sub(r"https?://doi\.org/", "", doi_elem.get("href", ""))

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
