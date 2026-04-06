"""Google Scholar scraper using DrissionPage (with audio reCAPTCHA bypass) + Playwright fallback."""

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

_log = get_logger(__name__)

RESULTS_PER_PAGE = 10


class GoogleScholarScraper(BaseScraper):
    """
    Google Scholar scraper usando Playwright (contorna JS e detecção de bot).

    Parâmetros
    ----------
    query           : termos de busca
    year_from       : ano mínimo de publicação
    year_to         : ano máximo de publicação
    sort_by         : "relevance" | "date"
    only_reviews    : restringir a artigos de revisão
    language        : código do idioma da interface (padrão: "en")
    exact_phrase    : buscar frase exata (as_epq)
    at_least_one    : pelo menos uma das palavras (as_oq)
    without_words   : sem as palavras (as_eq)
    authors         : filtrar por autores (as_sauthors)
    publication     : filtrar por publicação (as_publication)
    include_patents : incluir patentes
    include_citations: incluir citações
    search_in_title : buscar apenas no título
    """

    SOURCE = "google_scholar"
    BASE_URL = "https://scholar.google.com/scholar"
    RESULTS_SELECTOR = "div.gs_ri"

    def __init__(
        self,
        query: str,
        year_from: Optional[int] = None,
        year_to: Optional[int] = None,
        sort_by: str = "relevance",
        only_reviews: bool = False,
        language: str = "en",
        exact_phrase: str = "",
        at_least_one: str = "",
        without_words: str = "",
        authors: str = "",
        publication: str = "",
        include_patents: bool = False,
        include_citations: bool = True,
        search_in_title: bool = False,
    ):
        super().__init__(query, year_from, year_to, sort_by)
        self.only_reviews = only_reviews
        self.language = language
        self.exact_phrase = exact_phrase
        self.at_least_one = at_least_one
        self.without_words = without_words
        self.authors = authors
        self.publication = publication
        self.include_patents = include_patents
        self.include_citations = include_citations
        self.search_in_title = search_in_title

    def build_url(self, page: int = 1) -> str:
        params: dict = {
            "as_q": self.query,
            "hl": self.language,
            "as_sdt": "7" if self.include_patents else "0,5",
            "as_vis": "0" if self.include_citations else "1",
            "start": (page - 1) * RESULTS_PER_PAGE,
        }
        if self.year_from:
            params["as_ylo"] = self.year_from
        if self.year_to:
            params["as_yhi"] = self.year_to
        if self.exact_phrase:
            params["as_epq"] = self.exact_phrase
        if self.at_least_one:
            params["as_oq"] = self.at_least_one
        if self.without_words:
            params["as_eq"] = self.without_words
        if self.authors:
            params["as_sauthors"] = self.authors
        if self.publication:
            params["as_publication"] = self.publication
        if self.only_reviews:
            params["as_rr"] = 1
        if self.sort_by == "date":
            params["scisbd"] = 1
        if self.search_in_title:
            params["as_occt"] = "title"
        return f"{self.BASE_URL}?{urlencode(params)}"

    async def scrape_page(self, page_num: int = 1) -> List[Article]:
        url = self.build_url(page_num)
        _log.info("[google_scholar] Scraping page %d — %s", page_num, url)
        client = PlaywrightClient()
        try:
            # Try DrissionPage first (better bot evasion + audio reCAPTCHA solving)
            soup = client.fetch_with_drission(url)
            articles = self.parse_results(soup)
            if articles:
                _log.info(
                    "[google_scholar] Page %d — %d articles (drission)",
                    page_num,
                    len(articles),
                )
                self.save(articles)
                return articles

            _log.warning(
                "[google_scholar] DrissionPage returned 0 results, falling back to Playwright"
            )
            # Playwright fallback
            await client.start()
            await client.goto(url)
            await asyncio.sleep(3)
            await self._dismiss_popups(client.page)
            await client._resolve_captcha()
            await asyncio.sleep(1)
            soup = await client.get_content()
            articles = self.parse_results(soup)
            _log.info(
                "[google_scholar] Page %d — %d articles (playwright)",
                page_num,
                len(articles),
            )
            self.save(articles)
            return articles
        except Exception as exc:
            _log.error(
                "[google_scholar] Failed to scrape page %d: %s",
                page_num,
                exc,
                exc_info=True,
            )
            return []
        finally:
            try:
                await client.close()
            except Exception:
                pass

    def parse_results(self, soup: BeautifulSoup) -> List[Article]:
        articles: List[Article] = []
        raw_results = soup.find_all("div", {"class": "gs_ri"})
        _log.debug("[%s] Found %d raw result elements", self.SOURCE, len(raw_results))
        if not raw_results:
            _log.warning(
                "[%s] No results — may be CAPTCHA or bot-detection", self.SOURCE
            )

        for result in raw_results:
            try:
                title_elem = result.find("h3", {"class": "gs_rt"})
                link_elem = title_elem.find("a") if title_elem else None
                title = title_elem.get_text(strip=True) if title_elem else None
                link = link_elem.get("href", "") if link_elem else ""
                if not title or not link:
                    continue

                meta = result.find("div", {"class": "gs_a"})
                authors: List[str] = []
                date: Optional[str] = None
                if meta:
                    parts = meta.get_text().split(" - ")
                    if parts:
                        authors = [a.strip() for a in parts[0].split(",") if a.strip()]
                    m = re.search(r"\b(19|20)\d{2}\b", meta.get_text())
                    date = m.group(0) if m else None

                abstract_elem = result.find("div", {"class": "gs_rs"})
                description = (
                    abstract_elem.get_text(strip=True) if abstract_elem else None
                )

                citation = None
                fl_div = result.find("div", {"class": "gs_fl"})
                if fl_div:
                    for a in fl_div.find_all("a"):
                        if "cited by" in a.get_text().lower():
                            try:
                                citation = int(re.sub(r"[^\d]", "", a.get_text()))
                            except ValueError:
                                pass

                # Extract DOI
                doi = self.extract_doi_from_link(link)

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
                _log.warning("[%s] Skipping malformed result: %s", self.SOURCE, exc)

        return articles
