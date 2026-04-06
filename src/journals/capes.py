"""CAPES Qualis lookup using py-qualis-capes (local data, no scraping required)."""
from __future__ import annotations

import re
from pathlib import Path
from typing import List, Optional

from qualis_capes import QualisCapes

from src.config.settings import get_env
from src.logger import get_logger
from src.models import Article

_log = get_logger(__name__)
_cfg = get_env()
_qualis = None


def _get_qualis() -> QualisCapes:
    global _qualis
    if _qualis is None:
        _qualis = QualisCapes()
    return _qualis


class CapesScraper:
    """
    Busca periódicos classificados no Qualis-CAPES via py-qualis-capes.

    Parâmetros
    ----------
    query       : área de avaliação (ex: "computação", "medicina")
    event       : "quadriênio" (2013-2016, padrão) ou "triênio" (2010-2012)
    min_stratum : estrato mínimo para filtrar (ex: "A1", "A2", "B1")
    issn        : buscar por ISSN específico em vez de área
    """

    SOURCE = "capes"

    STRATUM_ORDER = ["A1", "A2", "B1", "B2", "B3", "B4", "B5", "C"]

    def __init__(
        self,
        query: str,
        year_from: Optional[int] = None,
        year_to: Optional[int] = None,
        event: str = "quadriênio",
        min_stratum: Optional[str] = None,
        issn: Optional[str] = None,
    ):
        self.query = query
        self.year_from = year_from
        self.year_to = year_to
        self.event = event
        self.min_stratum = min_stratum.upper() if min_stratum else None
        self.issn = issn
        slug = re.sub(r"[^\w]+", "_", query).strip("_")
        self.output_file = Path(f"{_cfg.DATA_DIR}/{self.SOURCE}_{slug}.jsonl")
        self.output_file.parent.mkdir(parents=True, exist_ok=True)

    def _stratum_gte(self, stratum: str) -> bool:
        """Returns True if stratum >= min_stratum in Qualis order."""
        if not self.min_stratum:
            return True
        stratum = stratum.strip().upper()
        if stratum not in self.STRATUM_ORDER or self.min_stratum not in self.STRATUM_ORDER:
            return False
        return self.STRATUM_ORDER.index(stratum) <= self.STRATUM_ORDER.index(self.min_stratum)

    def run(self, pages: int = 1) -> List[Article]:
        qualis = _get_qualis()
        articles: List[Article] = []

        try:
            if self.issn:
                df = qualis.by_issn(self.issn, self.event)
                _log.info("[capes] ISSN %s — %d results", self.issn, len(df))
            else:
                df = qualis.by_area(self.query, self.event)
                _log.info("[capes] Area '%s' (%s) — %d results", self.query, self.event, len(df))
        except Exception as exc:
            _log.error("[capes] Qualis lookup failed: %s", exc)
            return []

        for _, row in df.iterrows():
            stratum = str(row.get("Estrato", "")).strip()
            if not self._stratum_gte(stratum):
                continue

            issn = str(row.get("ISSN", "")).strip()
            title = str(row.get("Título", "")).strip()
            area = str(row.get("Área de Avaliação", "")).strip()

            if not title:
                continue

            articles.append(
                Article(
                    title=title,
                    link=f"https://www.periodicos.capes.gov.br/?option=pcollection&issn={issn}" if issn else "",
                    description=f"Área: {area} | Estrato: {stratum} | Evento: {self.event}",
                    source=self.SOURCE,
                    doi=None,
                    date=None,
                    authors=None,
                )
            )

        _log.info("[capes] %d periódicos retornados (min_stratum=%s)", len(articles), self.min_stratum)
        self._save(articles)
        return articles

    def _save(self, articles: List[Article]) -> None:
        try:
            with open(self.output_file, "a", encoding="utf-8") as f:
                for article in articles:
                    f.write(article.model_dump_json() + "\n")
            _log.debug("[capes] Saved %d articles to %s", len(articles), self.output_file)
        except OSError as exc:
            _log.error("[capes] Could not write to %s: %s", self.output_file, exc)
