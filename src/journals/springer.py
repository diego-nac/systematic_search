"""Springer Link scraper using Playwright."""

from __future__ import annotations

import re
from typing import List, Optional
from urllib.parse import urlencode

from bs4 import BeautifulSoup

from src.journals.base import BaseScraper
from src.logger import get_logger
from src.models import Article

_log = get_logger(__name__)


class SpringerScraper(BaseScraper):
    """
    Search parameters
    -----------------
    query            : search terms
    year_from        : earliest publication year (dateFrom)
    year_to          : latest   publication year (dateTo)
    sort_by          : "relevance" | "newest" | "oldest"
    content_type     : "" | "Article" | "Book" | "Chapter" | "ConferencePaper" | "ReferenceWorkEntry"
    search_within    : "" | "Journal" | "Book" | "Series"
    open_access      : restrict to open-access content
    results_per_page : 10 | 20 | 50 | 100
    """

    SOURCE = "springer"
    BASE_URL = "https://link.springer.com/search"
    RESULTS_SELECTOR = "ol#search-results-snippet-list, div.results-list, li.search-result"  # Multiple selectors

    POPUP_SELECTORS = BaseScraper.POPUP_SELECTORS + [
        "#onetrust-accept-btn-handler",
        "button.cb-accept-all",
    ]

    _SORT_MAP = {
        "relevance": "relevance",
        "newest": "newestFirst",
        "oldest": "oldestFirst",
    }

    def __init__(
        self,
        query: str,
        year_from: Optional[int] = None,
        year_to: Optional[int] = None,
        sort_by: str = "relevance",
        content_type: str = "",
        search_within: str = "",
        open_access: bool = False,
        results_per_page: int = 20,
    ):
        super().__init__(query, year_from, year_to, sort_by)
        self.content_type = content_type
        self.search_within = search_within
        self.open_access = open_access
        self.results_per_page = results_per_page

    def build_url(self, page: int = 1) -> str:
        params: dict = {
            "query": self.query,
            "sortBy": self._SORT_MAP.get(self.sort_by, "relevance"),
            "page": page,
        }
        if self.year_from:
            params["dateFrom"] = self.year_from
        if self.year_to:
            params["dateTo"] = self.year_to
        if self.content_type:
            params["search-within"] = self.content_type
        if self.search_within:
            params["facet-content-type"] = self.search_within
        if self.open_access:
            params["facet-language"] = "En"
            params["showAll"] = "false"
        return f"{self.BASE_URL}?{urlencode(params)}"

    def parse_results(self, soup: BeautifulSoup) -> List[Article]:
        articles: List[Article] = []

        results_list = soup.find("ol", {"id": "search-results-snippet-list"})
        if not results_list:
            _log.debug(
                "[%s] Main results list (ol#search-results-snippet-list) not found — trying alternatives",
                self.SOURCE,
            )
            results_list = soup

        # Try multiple selectors for robustness
        results = results_list.find_all(
            "li", {"class": re.compile(r"search-results|search-result")}
        )

        if not results:
            results = results_list.find_all("article")

        if not results:
            # Try finding list items directly
            results = results_list.find_all("li", recursive=True)
            results = [
                r for r in results if r.find("h2") or r.find("h3") or r.find("a")
            ]

        _log.debug("[%s] Found %d raw result elements", self.SOURCE, len(results))

        for idx, result in enumerate(results):
            try:
                # Extract Title & Link
                title_elem = result.find("h2") or result.find("h3")
                if not title_elem:
                    # Try to find first link with title-like text
                    first_link = result.find(
                        "a", {"class": re.compile(r"title|heading|link")}
                    )
                    title_elem = first_link if first_link else None

                if not title_elem:
                    continue

                link_elem = (
                    title_elem.find("a")
                    if title_elem.name in ["h2", "h3"]
                    else title_elem
                )
                title = title_elem.get_text(strip=True) if title_elem else None
                href = link_elem.get("href", "") if link_elem else ""
                link = (
                    f"https://link.springer.com{href}" if href.startswith("/") else href
                )

                if not title or not link:
                    continue

                # Extract Description/Abstract
                description = None
                # Try multiple locations for abstract
                for selector in [
                    (
                        "p",
                        {"class": re.compile(r"abstract|description|teaser|snippet")},
                    ),
                    (
                        "div",
                        {"class": re.compile(r"abstract|description|excerpt|snippet")},
                    ),
                    ("p", None),  # any paragraph
                ]:
                    if selector[1]:
                        desc_elem = result.find(selector[0], selector[1])
                    else:
                        desc_elem = result.find(selector[0])

                    if desc_elem:
                        desc_text = desc_elem.get_text(strip=True)
                        if len(desc_text) > 20:  # Ensure it's substantial
                            description = desc_text[:500]  # Limit to 500 chars
                            break

                # Extract Date
                date = None
                # Try multiple locations for date
                date_elem = (
                    result.find("span", {"class": re.compile(r"date|year|publication")})
                    or result.find("time")
                    or result.find("div", {"class": re.compile(r"date|publication")})
                )

                if date_elem:
                    date_text = date_elem.get_text(strip=True)
                    # Extract 4-digit year
                    m = re.search(r"\b(19|20)\d{2}\b", date_text)
                    if m:
                        date = m.group(0)

                # Extract Authors
                authors = []
                # Try multiple locations for authors
                auth_selectors = [
                    ("span", {"class": re.compile(r"authors|by|creator")}),
                    ("p", {"class": re.compile(r"authors|by-line|creator")}),
                    ("div", {"class": re.compile(r"authors|by-line")}),
                ]

                for tag, attrs in auth_selectors:
                    auth_elem = result.find(tag, attrs)
                    if auth_elem:
                        auth_text = auth_elem.get_text(strip=True)
                        # Split by common separators
                        author_names = re.split(r",\s*|;\s*|&\s*|,\s*and\s+", auth_text)
                        authors = [
                            a.strip()
                            for a in author_names
                            if a.strip() and len(a.strip()) > 2 and a.strip() != "…"
                        ]
                        if authors:
                            break

                # Extract Citation Count
                citation = None
                cite_elem = result.find(
                    "span", {"class": re.compile(r"citation|cited|metric")}
                )
                if cite_elem:
                    cite_text = cite_elem.get_text(strip=True)
                    # Extract number from citation text
                    m = re.search(r"(\d+)", cite_text)
                    if m:
                        try:
                            citation = int(m.group(1))
                        except ValueError:
                            pass

                # Extract DOI
                doi = None
                doi_elem = result.find("span", {"class": "doi"}) or result.find(
                    "a", {"href": re.compile(r"doi\.org")}
                )
                if doi_elem:
                    doi_text = doi_elem.get_text(strip=True)
                    if "doi.org/" in doi_text:
                        doi = doi_text.split("doi.org/")[-1]
                    elif doi_elem.get("href"):
                        doi = re.sub(
                            r"https?://doi\.org/", "", doi_elem.get("href", "")
                        )

                    # If still no DOI, try to extract from link (common Springer pattern)
                    if not doi and "/article/" in link:
                        # Link format: https://link.springer.com/article/10.1007/...
                        m = re.search(r"10\.\d+/.*", link)
                        if m:
                            doi = m.group(0)

                    # Final fallback: use base method to extract from link
                    if not doi:
                        doi = self.extract_doi_from_link(link)

                _log.debug(
                    "[%s] Parsed result %d: title=%s, date=%s, authors=%d",
                    self.SOURCE,
                    idx + 1,
                    title[:50] if title else "N/A",
                    date or "N/A",
                    len(authors),
                )

                articles.append(
                    Article(
                        title=title,
                        link=link,
                        description=description,
                        date=date,
                        authors=authors if authors else None,
                        citation=citation,
                        doi=doi,
                        source=self.SOURCE,
                    )
                )
            except Exception as exc:
                _log.warning(
                    "[%s] Skipping result element %d: %s", self.SOURCE, idx + 1, exc
                )
                continue
        return articles
