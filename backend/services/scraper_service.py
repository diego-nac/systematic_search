"""
ScraperService - Wrapper dos scrapers existentes
Integra com os scrapers já implementados em src/journals/
"""

import asyncio
import logging
from typing import List, Dict, Optional
from datetime import datetime
import json

logger = logging.getLogger(__name__)

# Imports dos scrapers existentes
SCRAPERS_MAP = {}

try:
    from src.journals.arxiv import ArXivScraper

    SCRAPERS_MAP["arxiv"] = ArXivScraper
except ImportError as e:
    logger.warning(f"⚠️ Erro ao importar ArXivScraper: {e}")

try:
    from src.journals.ieee import IEEScraper

    SCRAPERS_MAP["ieee"] = IEEScraper
except ImportError as e:
    logger.warning(f"⚠️ Erro ao importar IEEScraper: {e}")

try:
    from src.journals.springer import SpringerScraper

    SCRAPERS_MAP["springer"] = SpringerScraper
except ImportError as e:
    logger.warning(f"⚠️ Erro ao importar SpringerScraper: {e}")

try:
    from src.journals.sciencedirect import ScienceDirectScraper

    SCRAPERS_MAP["sciencedirect"] = ScienceDirectScraper
except ImportError as e:
    logger.warning(f"⚠️ Erro ao importar ScienceDirectScraper: {e}")

try:
    from src.journals.google_scholar import GoogleScholarScraper

    SCRAPERS_MAP["google_scholar"] = GoogleScholarScraper
except ImportError as e:
    logger.warning(f"⚠️ Erro ao importar GoogleScholarScraper: {e}")

try:
    from src.journals.semantic_scholar import SemanticScholarScraper

    SCRAPERS_MAP["semantic_scholar"] = SemanticScholarScraper
except ImportError as e:
    logger.warning(f"⚠️ Erro ao importar SemanticScholarScraper: {e}")

try:
    from src.journals.capes import CapesScraper

    SCRAPERS_MAP["capes"] = CapesScraper
except ImportError as e:
    logger.warning(f"⚠️ Erro ao importar CapesScraper: {e}")


class ScraperService:
    """
    Orquestra múltiplos scrapers
    Fornece interface unificada para buscar em várias fontes
    """

    def __init__(
        self,
        sources: List[str],
        source_options: Optional[Dict] = None,
        timeout: int = 60,
    ):
        """
        Inicializa o serviço

        Args:
            sources: Lista de fontes para buscar
            source_options: Dicts com opções por fonte
            timeout: Timeout para cada scraper (segundos)
        """
        self.sources = sources
        self.source_options = source_options or {}
        self.timeout = timeout

    def search(
        self,
        query: str,
        year_from: Optional[int] = None,
        year_to: Optional[int] = None,
        sort_by: str = "relevance",
        pages: int = 1,
    ) -> tuple[List[Dict], Dict]:
        """
        Busca em múltiplas fontes

        Args:
            query: Query de busca
            year_from: Ano inicial
            year_to: Ano final
            sort_by: Ordenação (relevance ou date)
            pages: Número de páginas

        Returns:
            (articles: List[Dict], stats: Dict)
            - articles: Lista de artigos encontrados (como dicts)
            - stats: Dicionário com estatísticas da busca
        """
        all_results = []
        stats = {
            "total": 0,
            "by_source": {},
            "with_doi": 0,
            "with_citation": 0,
            "execution_times": {},
        }

        for source in self.sources:
            try:
                logger.info(f"🔍 Scraping {source}...")
                start_time = datetime.now()

                # Obter classe do scraper
                scraper_class = SCRAPERS_MAP.get(source)
                if not scraper_class:
                    logger.warning(f"⚠️ Unknown source: {source}")
                    stats["by_source"][source] = {
                        "status": "unknown_source",
                        "count": 0,
                    }
                    continue

                # Opções específicas da fonte
                opts = self.source_options.get(source, {})

                # Build kwargs para o scraper
                kwargs = {
                    "query": query,
                    "year_from": year_from,
                    "year_to": year_to,
                    "sort_by": sort_by,
                }

                # Adicionar opções específicas
                if source == "ieee":
                    kwargs["max_workers"] = opts.get("max_workers", 5)

                if source == "google_scholar":
                    kwargs["only_reviews"] = opts.get("only_reviews", False)
                    kwargs["language"] = opts.get("language", "en")

                if source == "semantic_scholar":
                    kwargs["open_access_pdf"] = opts.get("open_access_pdf", False)

                # Criar scraper
                scraper = scraper_class(**kwargs)

                # Executar scraper (async ou sync)
                if hasattr(scraper, "run") and asyncio.iscoroutinefunction(scraper.run):
                    try:
                        results = asyncio.run(scraper.run(pages=pages))
                    except:
                        # Fallback para sync se async falhar
                        results = scraper.run(pages=pages)
                else:
                    results = scraper.run(pages=pages)

                # Converter para dict
                articles_dict = []
                for article in results:
                    try:
                        article_dict = article.model_dump()
                        articles_dict.append(article_dict)
                    except:
                        articles_dict.append(article)

                all_results.extend(articles_dict)

                # Atualizar stats
                execution_time = (datetime.now() - start_time).total_seconds()
                stats["by_source"][source] = {
                    "status": "success",
                    "count": len(articles_dict),
                    "execution_time": execution_time,
                }
                stats["execution_times"][source] = execution_time

                logger.info(
                    f"✅ {source}: {len(articles_dict)} results in {execution_time:.2f}s"
                )

            except Exception as e:
                logger.error(f"❌ Error scraping {source}: {str(e)}")
                stats["by_source"][source] = {
                    "status": "error",
                    "error": str(e),
                    "count": 0,
                }
                continue

        # Calcular stats gerais
        stats["total"] = len(all_results)
        stats["with_doi"] = len([a for a in all_results if a.get("doi")])
        stats["with_citation"] = len([a for a in all_results if a.get("citation")])
        stats["total_execution_time"] = sum(stats["execution_times"].values())

        logger.info(f"📊 Total results: {stats['total']}")

        return all_results, stats

    @staticmethod
    def deduplicate(articles: List[Dict]) -> List[Dict]:
        """Remove duplicatas por DOI/título"""
        seen = set()
        unique = []

        for article in articles:
            # Tentar DOI primeiro
            key = article.get("doi")
            if not key:
                # Fallback para título normalizado
                key = article.get("title", "").lower().strip()

            if key and key not in seen:
                seen.add(key)
                unique.append(article)

        logger.info(f"Duplicates removed: {len(articles) - len(unique)}")
        return unique

    @staticmethod
    def sort_articles(articles: List[Dict], sort_by: str = "relevance") -> List[Dict]:
        """
        Sort artigos por critério

        Args:
            articles: Lista de artigos
            sort_by: "relevance", "date", ou "citations"

        Returns:
            Lista ordenada
        """
        if sort_by == "date":
            return sorted(articles, key=lambda x: x.get("date", "2000"), reverse=True)
        elif sort_by == "citations":
            return sorted(articles, key=lambda x: x.get("citation", 0), reverse=True)
        else:  # relevance (padrão)
            return sorted(
                articles, key=lambda x: x.get("relevance_score", 0.0), reverse=True
            )


class ExportService:
    """Serviço para exportar resultados em diferentes formatos"""

    @staticmethod
    def to_csv(articles: List[Dict]) -> str:
        """Exportar como CSV"""
        import csv
        from io import StringIO

        f = StringIO()
        writer = csv.DictWriter(
            f,
            fieldnames=[
                "title",
                "authors",
                "date",
                "citation",
                "doi",
                "source",
                "link",
                "description",
            ],
        )
        writer.writeheader()

        for article in articles:
            writer.writerow(
                {
                    "title": article.get("title", ""),
                    "authors": "; ".join(article.get("authors", []))
                    if article.get("authors")
                    else "",
                    "date": article.get("date", ""),
                    "citation": article.get("citation", ""),
                    "doi": article.get("doi", ""),
                    "source": article.get("source", ""),
                    "link": article.get("link", ""),
                    "description": article.get("description", "")[:100],
                }
            )

        return f.getvalue()

    @staticmethod
    def to_json(articles: List[Dict]) -> str:
        """Exportar como JSON"""
        return json.dumps(articles, indent=2, ensure_ascii=False)

    @staticmethod
    def to_jsonl(articles: List[Dict]) -> str:
        """Exportar como JSONL"""
        return "\n".join(json.dumps(a, ensure_ascii=False) for a in articles)

    @staticmethod
    def to_bibtex(articles: List[Dict]) -> str:
        """Exportar como BibTeX"""
        bibtex = ""
        for i, article in enumerate(articles):
            doi = article.get("doi", "")
            title = article.get("title", "Unknown")
            authors = article.get("authors", [])
            year = (
                article.get("date", "2026").split("-")[0]
                if article.get("date")
                else "2026"
            )
            source = article.get("source", "unknown")

            # Criar citation key
            first_author = authors[0].split()[-1].lower() if authors else "unknown"
            cite_key = f"{first_author}{year}"

            bibtex += f"""@article{{{cite_key},
    title={{{title}}},
    author={{{" and ".join(authors)}}},
    year={{{year}}},
    source={{{source}}},
    doi={{{doi}}}
}}

"""
        return bibtex
