"""Semantic Scholar scraper — web scraping da interface web."""

from __future__ import annotations

import re
from typing import List, Optional
from urllib.parse import urlencode

from bs4 import BeautifulSoup

from src.journals.base import BaseScraper
from src.logger import get_logger
from src.models import Article

_log = get_logger(__name__)


class SemanticScholarScraper(BaseScraper):
    """
    Search via web interface: https://www.semanticscholar.org/search

    Search parameters
    -----------------
    query            : search terms
    year_from        : earliest publication year
    year_to          : latest publication year
    sort_by          : "relevance" | "newest" | "most-influenced"
    fields_of_study  : campo de estudo (opcional)
    open_access_pdf  : apenas papers com PDF aberto (True/False)
    results_per_page : (padrão: 10)

    Web scraping da interface: https://www.semanticscholar.org/search
    """

    SOURCE = "semantic_scholar"
    BASE_URL = "https://www.semanticscholar.org/search"
    RESULTS_SELECTOR = "div.paper-item"  # Selector to wait for before parsing

    def __init__(
        self,
        query: str,
        year_from: Optional[int] = None,
        year_to: Optional[int] = None,
        sort_by: str = "relevance",
        fields_of_study: str = "",
        open_access_pdf: bool = False,
        results_per_page: int = 10,
    ):
        super().__init__(query, year_from, year_to, sort_by)
        self.fields_of_study = fields_of_study
        self.open_access_pdf = open_access_pdf
        self.results_per_page = results_per_page

    def build_url(self, page: int = 1) -> str:
        """Construir URL com filtros para página específica."""
        params = {
            "q": self.query,
            "sort": self.sort_by,
        }

        # Adicionar filtro de ano [from, to]
        if self.year_from or self.year_to:
            params["year[0]"] = self.year_from or 1900
            params["year[1]"] = self.year_to or 2099

        # Adicionar paginação
        if page > 1:
            params["page"] = page

        # Filtro de PDF aberto (se ativado)
        if self.open_access_pdf:
            params["openAccessPdf"] = "true"

        # Campo de estudo (se especificado)
        if self.fields_of_study:
            params["fieldsOfStudy"] = self.fields_of_study

        return f"{self.BASE_URL}?{urlencode(params)}"

    def parse_results(self, soup: BeautifulSoup) -> List[Article]:
        """Parse dos resultados da interface web do Semantic Scholar."""
        articles: List[Article] = []

        # Seletor para resultado item (usar inspetor do navegador para confirmar)
        # Semantic Scholar renderiza em divs com class específica
        result_items = soup.find_all("div", {"class": re.compile(r".*paper.*item.*")})

        if not result_items:
            # Tentar selector alternativo
            result_items = soup.find_all("article", {"class": re.compile(r".*paper.*")})

        if not result_items:
            # Um terceiro seletor possível
            result_items = soup.find_all("div", {"class": re.compile(r".*result.*")})

        _log.debug("[%s] Found %d result items", self.SOURCE, len(result_items))

        for item in result_items:
            try:
                # Extrair título
                title_elem = item.find("a", {"class": re.compile(r".*title.*")})
                if not title_elem:
                    title_elem = item.find("h3") or item.find("a")

                if not title_elem:
                    continue

                title = title_elem.get_text(strip=True)
                if not title:
                    continue

                link = title_elem.get("href", "")
                if link and not link.startswith("http"):
                    link = f"https://www.semanticscholar.org{link}"

                if not link:
                    continue

                # Extrair autores
                authors_elem = item.find("div", {"class": re.compile(r".*author.*")})
                authors = None
                if authors_elem:
                    author_text = authors_elem.get_text(strip=True)
                    authors = [a.strip() for a in author_text.split(",") if a.strip()]

                # Extrair resumo/descrição
                description_elem = item.find(
                    "p", {"class": re.compile(r".*abstract.*|.*summary.*")}
                )
                description = None
                if description_elem:
                    description = description_elem.get_text(strip=True)

                # Extrair ano
                date_elem = item.find(
                    "span", {"class": re.compile(r".*year.*|.*date.*")}
                )
                date = None
                if date_elem:
                    date_text = date_elem.get_text(strip=True)
                    # Extrair apenas o ano (4 dígitos)
                    year_match = re.search(r"(\d{4})", date_text)
                    date = year_match.group(1) if year_match else None

                # Extrair citações
                citations_elem = item.find(
                    "span", {"class": re.compile(r".*citation.*|.*cited.*")}
                )
                citation = None
                if citations_elem:
                    citation_text = citations_elem.get_text(strip=True)
                    num_match = re.search(r"(\d+)", citation_text)
                    citation = int(num_match.group(1)) if num_match else None

                if title and link:
                    articles.append(
                        Article(
                            title=title,
                            link=link,
                            description=description,
                            date=date,
                            citation=citation,
                            authors=authors,
                            doi=None,
                            source=self.SOURCE,
                        )
                    )
                    _log.debug("[%s] Parsed: %s", self.SOURCE, title[:60])

            except Exception as exc:
                _log.warning("[%s] Skipping result item: %s", self.SOURCE, exc)
                continue

        return articles
