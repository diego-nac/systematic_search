"""ScienceDirect (Elsevier) scraper using Playwright."""

from __future__ import annotations

import asyncio
import re
from typing import List, Optional
from urllib.parse import urlencode

from bs4 import BeautifulSoup

from src.journals.base import BaseScraper
from src.logger import get_logger
from src.models import Article
from src.tools.playright_client import PlaywrightClient
from src.tools.user_agents_filter import filter_sciencedirect_user_agents

_log = get_logger(__name__)


class ScienceDirectScraper(BaseScraper):
    """
    Search parameters
    -----------------
    query         : search terms
    year_from     : earliest publication year
    year_to       : latest   publication year
    sort_by       : "relevance" | "date"
    open_access   : restrict to open-access articles
    content_type  : "" | "article" | "review" | "book-chapter"
    """

    SOURCE = "sciencedirect"
    BASE_URL = "https://www.sciencedirect.com/search"
    RESULTS_SELECTOR = "ol.search-result-wrapper, li.search-results-list-item, article"  # Multiple selectors

    POPUP_SELECTORS = BaseScraper.POPUP_SELECTORS + [
        "#onetrust-accept-btn-handler",
        "button.btn-primary[data-aa-button='cookie-accept']",
    ]

    _SORT_MAP = {"relevance": "relevance", "date": "date"}

    def __init__(
        self,
        query: str,
        year_from: Optional[int] = None,
        year_to: Optional[int] = None,
        sort_by: str = "relevance",
        open_access: bool = False,
        content_type: str = "",
    ):
        super().__init__(query, year_from, year_to, sort_by)
        self.open_access = open_access
        self.content_type = content_type

    def build_url(self, page: int = 1) -> str:
        offset = (page - 1) * 25
        params: dict = {
            "qs": self.query,
            "sortBy": self._SORT_MAP.get(self.sort_by, "relevance"),
            "offset": offset,
        }
        if self.year_from and self.year_to:
            params["years"] = ",".join(
                str(y) for y in range(self.year_from, self.year_to + 1)
            )
        elif self.year_from:
            params["years"] = str(self.year_from)
        if self.open_access:
            params["accessTypes"] = "openaccess"
        if self.content_type:
            params["articleTypes"] = self.content_type
        return f"{self.BASE_URL}?{urlencode(params)}"

    def parse_results(self, soup: BeautifulSoup) -> List[Article]:
        articles: List[Article] = []

        # Try multiple selectors for robustness
        results = soup.find_all(
            "li", {"class": re.compile(r"search-results-list-item|ResultItem")}
        )

        if not results:
            # Try alternative selectors
            results = soup.find_all(
                "article", {"class": re.compile(r"result-item|search-result")}
            )

        if not results:
            # Last resort: find any li with a link and heading
            results = soup.find_all("li", recursive=True)
            results = [
                r for r in results if r.find("h2") or r.find("h3") or r.find("a")
            ]

        _log.debug("[%s] Found %d raw result elements", self.SOURCE, len(results))
        if not results:
            _log.warning(
                "[%s] No results found — possible login wall or page structure change",
                self.SOURCE,
            )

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
                    f"https://www.sciencedirect.com{href}"
                    if href.startswith("/")
                    else href
                )

                if not title or not link:
                    continue

                # Extract Description/Abstract
                description = None
                for selector in [
                    (
                        "div",
                        {"class": re.compile(r"abstract|description|snippet|excerpt")},
                    ),
                    ("p", {"class": re.compile(r"abstract|description|snippet")}),
                    ("div", {"class": re.compile(r"SubType")}),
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
                date_elem = (
                    result.find(
                        "span",
                        {
                            "class": re.compile(
                                r"srctitle-date|publication-date|SubType|date"
                            )
                        },
                    )
                    or result.find("time")
                    or result.find("div", {"class": re.compile(r"date|publication")})
                )

                if date_elem:
                    date_text = date_elem.get_text(strip=True)
                    m = re.search(r"\b(19|20)\d{2}\b", date_text)
                    if m:
                        date = m.group(0)

                # Extract Authors
                authors: List[str] = []
                # Try multiple locations for authors
                auth_selectors = [
                    ("ol", {"class": re.compile(r"Authors|author|creators")}),
                    ("div", {"class": re.compile(r"Authors|author|creators")}),
                    ("span", {"class": re.compile(r"author|creator|by-line")}),
                ]

                for tag, attrs in auth_selectors:
                    auth_elem = result.find(tag, attrs)
                    if auth_elem:
                        # If it's an ordered list, get list items
                        if tag == "ol":
                            for author_li in auth_elem.find_all("li"):
                                author_text = author_li.get_text(strip=True)
                                if author_text:
                                    authors.append(author_text)
                        else:
                            # Otherwise split by common separators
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
                if not doi and "/article/" in link:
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

    async def scrape_page(self, page_num: int = 1) -> List[Article]:
        """Override scrape_page to use ScienceDirect-specific user agent filtering."""
        url = self.build_url(page_num)
        _log.info("[%s] Scraping page %d — %s", self.SOURCE, page_num, url)
        # Create client with ScienceDirect user agent filter
        client = PlaywrightClient(user_agent_filter=filter_sciencedirect_user_agents)
        try:
            await client.start()

            # Set realistic HTTP headers to avoid bot detection
            await client.page.set_extra_http_headers(
                {
                    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.9",
                    "Accept-Language": "pt-BR,pt;q=0.9,en-US;q=0.8,en;q=0.7",
                    "Accept-Encoding": "gzip, deflate, br",
                    "Cache-Control": "no-cache",
                    "DNT": "1",
                    "Pragma": "no-cache",
                    "Referer": "https://www.google.com/",
                    "Sec-Fetch-Dest": "document",
                    "Sec-Fetch-Mode": "navigate",
                    "Sec-Fetch-Site": "none",
                    "Sec-Fetch-User": "?1",
                    "Upgrade-Insecure-Requests": "1",
                }
            )

            _log.debug("[%s] Using user agent: %s", self.SOURCE, client.user_agent)

            # Use 'load' instead of 'networkidle' for ScienceDirect to avoid timeout
            _log.debug(
                "[%s] Navigating to URL with timeout=60s, wait_until=load", self.SOURCE
            )
            await client.page.goto(url, timeout=60000, wait_until="load")

            # Add extra delay for page to fully render
            await asyncio.sleep(5)

            await self._dismiss_popups(client.page)

            if self.RESULTS_SELECTOR:
                try:
                    await client.page.wait_for_selector(
                        self.RESULTS_SELECTOR,
                        timeout=45000,  # Increased from 30s to 45s for better compatibility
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
        except Exception as e:
            _log.error("[%s] Error scraping page %d: %s", self.SOURCE, page_num, str(e))
            raise
        finally:
            await client.close()
