"""Elsevier journal search scraper using Playwright."""

from __future__ import annotations

import re
from typing import List, Optional
from urllib.parse import urlencode

from bs4 import BeautifulSoup

from src.journals.base import BaseScraper
from src.logger import get_logger
from src.models import Article

_log = get_logger(__name__)


class ElsevierScraper(BaseScraper):
    """
    Scrapes https://www.elsevier.com/search-results

    Search parameters
    -----------------
    query        : search terms
    year_from    : earliest publication year
    year_to      : latest   publication year
    sort_by      : "relevance" | "date"
    open_access  : restrict to open-access content
    subject_area : Elsevier subject area slug (e.g. "computer-science")

    Note: Elsevier's public search page is heavily JavaScript-rendered and
    may trigger Cloudflare bot-detection. For full-text access, ScienceDirect
    (src/journals/sciencedirect.py) is preferred.
    """

    SOURCE = "elsevier"
    BASE_URL = "https://www.elsevier.com/search-results"
    RESULTS_SELECTOR = ".product-list__item, .search-results__item"

    def __init__(
        self,
        query: str,
        year_from: Optional[int] = None,
        year_to: Optional[int] = None,
        sort_by: str = "relevance",
        open_access: bool = False,
        subject_area: str = "",
    ):
        super().__init__(query, year_from, year_to, sort_by)
        self.open_access = open_access
        self.subject_area = subject_area

    def build_url(self, page: int = 1) -> str:
        params: dict = {"query": self.query}
        if self.sort_by == "date":
            params["sortBy"] = "date"
        if self.open_access:
            params["accessType"] = "openaccess"
        if self.subject_area:
            params["subject"] = self.subject_area
        if page > 1:
            params["page"] = page
        return f"{self.BASE_URL}?{urlencode(params)}"

    def parse_results(self, soup: BeautifulSoup) -> List[Article]:
        articles: List[Article] = []

        # Try multiple selectors for robustness
        results = soup.find_all(
            "div", {"class": re.compile(r"product-list__item|result-item")}
        )
        if not results:
            results = soup.find_all(
                "li",
                {"class": re.compile(r"search-results__item|SearchResultItem|result")},
            )
        if not results:
            results = soup.find_all("article")

        _log.debug("[%s] Found %d raw result elements", self.SOURCE, len(results))
        if not results:
            _log.warning(
                "[%s] No results found — Elsevier may have triggered bot-detection",
                self.SOURCE,
            )

        for idx, result in enumerate(results):
            try:
                # Extract Title & Link
                title_elem = (
                    result.find("h2")
                    or result.find("h3")
                    or result.find("a", {"class": re.compile(r"title|heading")})
                )

                if not title_elem:
                    first_link = result.find("a")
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
                    f"https://www.elsevier.com{href}" if href.startswith("/") else href
                )

                if not title or not link:
                    continue

                # Extract Description/Abstract
                description = None
                for selector in [
                    (
                        "p",
                        {"class": re.compile(r"description|abstract|teaser|excerpt")},
                    ),
                    ("div", {"class": re.compile(r"abstract|description|snippet")}),
                    ("p", {"class": re.compile(r"summary")}),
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
                    "span", {"class": re.compile(r"date|year|pub|publication")}
                ) or result.find("time")

                if date_elem:
                    date_text = date_elem.get_text(strip=True)
                    m = re.search(r"\b(19|20)\d{2}\b", date_text)
                    if m:
                        date = m.group(0)

                # Extract Authors
                authors: List[str] = []
                auth_selectors = [
                    ("p", {"class": re.compile(r"author|contributor|creator")}),
                    ("span", {"class": re.compile(r"author|contributor|by-line")}),
                    ("div", {"class": re.compile(r"author|contributor")}),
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
