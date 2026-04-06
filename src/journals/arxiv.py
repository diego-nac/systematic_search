"""arXiv scraper — uses the official arxiv Python client."""
from __future__ import annotations

from typing import List, Optional

import arxiv

from src.config.settings import get_env
from src.journals.base import BaseHttpScraper
from src.logger import get_logger
from src.models import Article

_log = get_logger(__name__)
_cfg = get_env()

_SORT_CRITERIA = {
    "relevance": arxiv.SortCriterion.Relevance,
    "lastUpdatedDate": arxiv.SortCriterion.LastUpdatedDate,
    "submittedDate": arxiv.SortCriterion.SubmittedDate,
}

_SORT_ORDERS = {
    "descending": arxiv.SortOrder.Descending,
    "ascending": arxiv.SortOrder.Ascending,
}


class ArXivScraper(BaseHttpScraper):
    """
    Search parameters
    -----------------
    query            : search terms (all fields by default)
    year_from        : earliest submission year (inclusive)
    year_to          : latest submission year (inclusive)
    sort_by          : "relevance" | "lastUpdatedDate" | "submittedDate"
    sort_order       : "descending" | "ascending"
    results_per_page : number of results to fetch (default: ARXIV_PAGE_SIZE)
    search_field     : "all" | "ti" | "abs" | "au" | "cat"
    """

    SOURCE = "arxiv"

    def __init__(
        self,
        query: str,
        year_from: Optional[int] = None,
        year_to: Optional[int] = None,
        sort_by: str = "relevance",
        sort_order: str = "descending",
        results_per_page: int = _cfg.PAGE_SIZE,
        search_field: str = "all",
    ):
        super().__init__(query=query, year_from=year_from, year_to=year_to, sort_by=sort_by)
        self.sort_order = sort_order
        self.results_per_page = results_per_page
        self.search_field = search_field
        self._client = arxiv.Client(
            page_size=results_per_page,
            delay_seconds=_cfg.DELAY_SECONDS,
            num_retries=_cfg.NUM_RETRIES,
        )

    def _build_query(self) -> str:
        q = f"{self.search_field}:{self.query}"
        if self.year_from or self.year_to:
            yf = f"{self.year_from}0101000000" if self.year_from else "19000101000000"
            yt = f"{self.year_to}1231235959" if self.year_to else "99991231235959"
            q += f" AND submittedDate:[{yf} TO {yt}]"
        return q

    # Not used — arxiv client handles HTTP internally
    def build_url(self, page: int = 1) -> str:
        return f"arxiv:{self._build_query()}"

    def _fetch(self, page: int):  # type: ignore[override]
        raise NotImplementedError

    def parse_results(self, response) -> List[Article]:  # type: ignore[override]
        raise NotImplementedError

    def scrape_page(self, page: int = 1) -> List[Article]:
        query = self._build_query()
        offset = (page - 1) * self.results_per_page
        _log.info("[%s] Fetching page %d (offset=%d) — %s", self.SOURCE, page, offset, query)

        search = arxiv.Search(
            query=query,
            max_results=self.results_per_page,
            sort_by=_SORT_CRITERIA.get(self.sort_by, arxiv.SortCriterion.Relevance),
            sort_order=_SORT_ORDERS.get(self.sort_order, arxiv.SortOrder.Descending),
        )

        articles: List[Article] = []
        try:
            for result in self._client.results(search, offset=offset):
                articles.append(
                    Article(
                        title=result.title,
                        link=result.entry_id,
                        description=result.summary.replace("\n", " ") if result.summary else None,
                        date=str(result.published.year) if result.published else None,
                        authors=[a.name for a in result.authors] or None,
                        doi=result.doi or None,
                        source=self.SOURCE,
                    )
                )
        except Exception as exc:
            _log.error("[%s] Failed to fetch results: %s", self.SOURCE, exc)

        _log.info("[%s] Page %d — %d articles parsed", self.SOURCE, page, len(articles))
        return articles
