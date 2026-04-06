"""Science.org (AAAS) scraper using Playwright."""

from __future__ import annotations

import re
from typing import List, Optional
from urllib.parse import urlencode

from bs4 import BeautifulSoup

from src.journals.base import BaseScraper
from src.logger import get_logger
from src.models import Article

_log = get_logger(__name__)


class ScienceScraper(BaseScraper):
    """
    Search parameters
    -----------------
    query         : search terms
    year_from     : earliest publication year  (Ppub — YYYYMM)
    year_to       : latest   publication year  (Epub — YYYYMM)
    sort_by       : "relevance" | "date"
    content_type  : "" | "research-article" | "review-article" | "news"
    results_per_page : 10 | 20 | 50
    """

    SOURCE = "science"
    BASE_URL = "https://www.science.org/action/doSearch"
    RESULTS_SELECTOR = ".article-list article, .search-result"

    _SORT_MAP = {"relevance": "relevance", "date": "Earliest_Date"}

    def __init__(
        self,
        query: str,
        year_from: Optional[int] = None,
        year_to: Optional[int] = None,
        sort_by: str = "relevance",
        content_type: str = "",
        results_per_page: int = 20,
    ):
        super().__init__(query, year_from, year_to, sort_by)
        self.content_type = content_type
        self.results_per_page = results_per_page

    def build_url(self, page: int = 1) -> str:
        start_page = page - 1
        params: dict = {
            "field1": "AllField",
            "text1": self.query,
            "pageSize": self.results_per_page,
            "startPage": start_page,
            "sortBy": self._SORT_MAP.get(self.sort_by, "relevance"),
        }
        if self.year_from:
            params["Ppub"] = f"{self.year_from}01"
        if self.year_to:
            params["Epub"] = f"{self.year_to}12"
        if self.content_type:
            params["ConceptID"] = self.content_type
        return f"{self.BASE_URL}?{urlencode(params)}"

    def parse_results(self, soup: BeautifulSoup) -> List[Article]:
        articles: List[Article] = []

        # Try multiple selectors for robustness
        results = soup.find_all("article")
        if not results:
            results = soup.find_all(
                "li", {"class": re.compile(r"search-result|result-item")}
            )
        if not results:
            results = soup.find_all(
                "div", {"class": re.compile(r"article-item|search-result|result")}
            )

        _log.debug("[%s] Found %d raw result elements", self.SOURCE, len(results))
        if not results:
            _log.warning(
                "[%s] No results found — possible page structure change", self.SOURCE
            )

        for idx, result in enumerate(results):
            try:
                # Extract Title & Link
                title_elem = result.find("h2") or result.find("h3") or result.find("h4")
                if not title_elem:
                    first_link = result.find("a")
                    title_elem = first_link if first_link else None

                if not title_elem:
                    continue

                link_elem = (
                    title_elem.find("a")
                    if title_elem.name in ["h2", "h3", "h4"]
                    else title_elem
                )
                title = title_elem.get_text(strip=True) if title_elem else None
                href = link_elem.get("href", "") if link_elem else ""
                link = (
                    f"https://www.science.org{href}" if href.startswith("/") else href
                )

                if not title or not link:
                    continue

                # Extract Description/Abstract
                description = None
                for selector in [
                    (
                        "div",
                        {"class": re.compile(r"abstract|summary|teaser|description")},
                    ),
                    ("p", {"class": re.compile(r"abstract|teaser|summary")}),
                    ("div", {"class": re.compile(r"excerpt")}),
                    ("p", None),  # any paragraph
                ]:
                    if selector[1]:
                        desc_elem = result.find(selector[0], selector[1])
                    else:
                        desc_elem = result.find(selector[0])

                    if desc_elem:
                        desc_text = desc_elem.get_text(strip=True)
                        if len(desc_text) > 20:  # Ensure it's substantial
                            description = desc_text[:500]
                            break

                # Extract Date
                date = None
                date_elem = result.find(
                    "span", {"class": re.compile(r"date|pub-date|publication-date")}
                ) or result.find("time")

                if date_elem:
                    date_text = date_elem.get_text(strip=True)
                    m = re.search(r"\b(19|20)\d{2}\b", date_text)
                    if m:
                        date = m.group(0)

                # Extract Authors
                authors: List[str] = []
                auth_selectors = [
                    ("div", {"class": re.compile(r"author|contributor|creator")}),
                    ("span", {"class": re.compile(r"author|contributor")}),
                    ("ol", {"class": re.compile(r"author|contributor")}),
                ]

                for tag, attrs in auth_selectors:
                    auth_elem = result.find(tag, attrs)
                    if auth_elem:
                        if tag == "ol":
                            for author_li in auth_elem.find_all("li"):
                                author_text = author_li.get_text(strip=True)
                                if author_text:
                                    authors.append(author_text)
                        else:
                            auth_text = auth_elem.get_text(strip=True)
                            author_names = re.split(
                                r",\s*|;\s*|&\s*|,\s*and\s+", auth_text
                            )
                            authors = [
                                a.strip()
                                for a in author_names
                                if a.strip() and len(a.strip()) > 2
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
                    m = re.search(r"(\d+)", cite_text)
                    if m:
                        try:
                            citation = int(m.group(1))
                        except ValueError:
                            pass

                # Extract DOI
                doi = None
                doi_elem = result.find("a", {"href": re.compile(r"doi\.org")})
                if doi_elem:
                    doi = re.sub(r"https?://doi\.org/", "", doi_elem.get("href", ""))

                # If still no DOI, try to extract from link
                if not doi and "/doi/" in link:
                    m = re.search(r"10\.\d+/.*", link)
                    if m:
                        doi = m.group(0)

                # If still no DOI, use universal fallback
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
                        authors=authors or None,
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
