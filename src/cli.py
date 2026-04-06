"""CLI entry point for systematic-search."""

from __future__ import annotations

import argparse
import asyncio
import inspect

from src.config.settings import get_env
from src.journals.arxiv import ArXivScraper
from src.journals.capes import CapesScraper
from src.journals.elsevier import ElsevierScraper
from src.journals.google_scholar import GoogleScholarScraper
from src.journals.ieee import IEEEScraper
from src.journals.science import ScienceScraper
from src.journals.sciencedirect import ScienceDirectScraper
from src.journals.semantic_scholar import SemanticScholarScraper
from src.journals.springer import SpringerScraper

_cfg = get_env()

SCRAPERS = {
    "arxiv": ArXivScraper,
    "capes": CapesScraper,
    "elsevier": ElsevierScraper,
    "google_scholar": GoogleScholarScraper,
    "ieee": IEEEScraper,
    # "science": ScienceScraper,
    "sciencedirect": ScienceDirectScraper,
    "semantic_scholar": SemanticScholarScraper,
    "springer": SpringerScraper,
}


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="systematic-search",
        description="Scrape academic papers from multiple sources.",
    )
    parser.add_argument("query", help="Search query string (required)")
    parser.add_argument(
        "--source",
        nargs="+",
        choices=[*SCRAPERS, "all"],
        default=["arxiv"],
        metavar="SOURCE",
        help=f"Data source(s) to scrape. Use 'all' for every source. Choices: {', '.join(SCRAPERS)} (default: arxiv)",
    )
    parser.add_argument(
        "--year-from",
        type=int,
        default=None,
        metavar="YEAR",
        help="Earliest publication year",
    )
    parser.add_argument(
        "--year-to",
        type=int,
        default=None,
        metavar="YEAR",
        help="Latest publication year",
    )
    parser.add_argument(
        "--sort-by",
        default="relevance",
        choices=["relevance", "lastUpdatedDate", "submittedDate"],
        help="Sort criterion (default: relevance)",
    )
    parser.add_argument(
        "--sort-order",
        default="descending",
        choices=["descending", "ascending"],
        help="Sort direction (default: descending)",
    )
    parser.add_argument(
        "--results-per-page",
        type=int,
        default=_cfg.PAGE_SIZE,
        metavar="N",
        help=f"Results per page (default: {_cfg.PAGE_SIZE})",
    )
    parser.add_argument(
        "--search-field",
        default="all",
        choices=["all", "ti", "abs", "au", "cat"],
        help="arXiv field to search (default: all)",
    )
    parser.add_argument(
        "--pages",
        type=int,
        default=1,
        metavar="N",
        help="Number of pages to scrape (default: 1)",
    )

    # Google Scholar-specific
    gs = parser.add_argument_group("Google Scholar options (--source google_scholar)")
    gs.add_argument(
        "--only-reviews", action="store_true", help="Restrict to review articles"
    )
    gs.add_argument(
        "--language",
        default="en",
        metavar="LANG",
        help="Interface language code (default: en)",
    )

    # Semantic Scholar-specific
    ss = parser.add_argument_group(
        "Semantic Scholar options (--source semantic_scholar)"
    )
    ss.add_argument(
        "--fields-of-study",
        default="",
        metavar="FIELDS",
        help="Comma-separated fields (e.g. 'Computer Science,Medicine')",
    )
    ss.add_argument(
        "--open-access-pdf", action="store_true", help="Only papers with free PDF"
    )

    # CAPES-specific
    capes = parser.add_argument_group("CAPES Qualis options (--source capes)")
    capes.add_argument(
        "--capes-event",
        default="quadriênio",
        choices=["quadriênio", "triênio"],
        metavar="EVENT",
        help="Qualis event: quadriênio (2013-2016, default) or triênio (2010-2012)",
    )
    capes.add_argument(
        "--min-stratum",
        default=None,
        metavar="STRATUM",
        help="Minimum Qualis stratum to include (e.g. A1, A2, B1)",
    )
    capes.add_argument(
        "--issn",
        default=None,
        metavar="ISSN",
        help="Look up a specific journal by ISSN (e.g. 0360-0300)",
    )

    # IEEE-specific
    ieee = parser.add_argument_group("IEEE Xplore options (--source ieee)")
    ieee.add_argument(
        "--content-type",
        default="",
        choices=["", "Conferences", "Journals", "Books", "Standards"],
        metavar="TYPE",
        help="Filter by content type (default: all)",
    )
    ieee.add_argument(
        "--max-workers",
        type=int,
        default=5,
        metavar="N",
        help="Number of parallel threads for IEEE scraping (default: 5, max: 10)",
    )

    # Springer-specific
    springer = parser.add_argument_group("Springer options (--source springer)")
    springer.add_argument(
        "--springer-content-type",
        default="",
        metavar="TYPE",
        help="Content type filter (e.g. Article, Chapter)",
    )
    springer.add_argument(
        "--search-within",
        default="",
        metavar="FIELD",
        help="Search within specific field (Title, Abstract, etc)",
    )
    springer.add_argument(
        "--springer-open-access",
        action="store_true",
        help="Only open access papers",
    )

    # Science-specific
    science = parser.add_argument_group("Science options (--source science)")
    science.add_argument(
        "--science-content-type",
        default="",
        metavar="TYPE",
        help="Content type filter",
    )

    # ScienceDirect-specific
    sciencedirect = parser.add_argument_group(
        "ScienceDirect options (--source sciencedirect)"
    )
    sciencedirect.add_argument(
        "--sciencedirect-content-type",
        default="",
        metavar="TYPE",
        help="Content type filter",
    )
    sciencedirect.add_argument(
        "--sciencedirect-open-access",
        action="store_true",
        help="Only open access papers",
    )

    # Elsevier-specific
    elsevier = parser.add_argument_group("Elsevier options (--source elsevier)")
    elsevier.add_argument(
        "--subject-area",
        default="",
        metavar="AREA",
        help="Subject area filter (e.g. Computer Science, Medicine)",
    )
    elsevier.add_argument(
        "--elsevier-open-access",
        action="store_true",
        help="Only open access papers",
    )

    return parser


def _build_kwargs(source: str, args: argparse.Namespace) -> dict:
    if source == "capes":
        return {
            "query": args.query,
            "year_from": args.year_from,
            "year_to": args.year_to,
            "event": args.capes_event,
            "min_stratum": args.min_stratum,
            "issn": args.issn,
        }
    if source == "google_scholar":
        return {
            "query": args.query,
            "year_from": args.year_from,
            "year_to": args.year_to,
            "sort_by": args.sort_by,
            "only_reviews": args.only_reviews,
            "language": args.language,
        }
    if source == "semantic_scholar":
        return {
            "query": args.query,
            "year_from": args.year_from,
            "year_to": args.year_to,
            "sort_by": args.sort_by,
            "fields_of_study": args.fields_of_study,
            "open_access_pdf": args.open_access_pdf,
            "results_per_page": args.results_per_page,
        }
    if source == "ieee":
        return {
            "query": args.query,
            "year_from": args.year_from,
            "year_to": args.year_to,
            "sort_by": args.sort_by,
            "content_type": args.content_type,
            "results_per_page": args.results_per_page,
            "max_workers": min(args.max_workers, 10),  # Cap at 10
        }
    if source == "springer":
        return {
            "query": args.query,
            "year_from": args.year_from,
            "year_to": args.year_to,
            "sort_by": args.sort_by,
            "content_type": args.springer_content_type,
            "search_within": args.search_within,
            "open_access": args.springer_open_access,
            "results_per_page": args.results_per_page,
        }
    if source == "science":
        return {
            "query": args.query,
            "year_from": args.year_from,
            "year_to": args.year_to,
            "sort_by": args.sort_by,
            "content_type": args.science_content_type,
            "results_per_page": args.results_per_page,
        }
    if source == "sciencedirect":
        return {
            "query": args.query,
            "year_from": args.year_from,
            "year_to": args.year_to,
            "sort_by": args.sort_by,
            "content_type": args.sciencedirect_content_type,
            "open_access": args.sciencedirect_open_access,
        }
    if source == "elsevier":
        return {
            "query": args.query,
            "year_from": args.year_from,
            "year_to": args.year_to,
            "sort_by": args.sort_by,
            "subject_area": args.subject_area,
            "open_access": args.elsevier_open_access,
        }
    kwargs: dict = {
        "query": args.query,
        "year_from": args.year_from,
        "year_to": args.year_to,
        "sort_by": args.sort_by,
        "sort_order": args.sort_order,
        "results_per_page": args.results_per_page,
    }
    if source == "arxiv":
        kwargs["search_field"] = args.search_field
    return kwargs


def run(argv: list[str] | None = None) -> None:
    parser = build_parser()
    args = parser.parse_args(argv)

    sources = list(SCRAPERS) if "all" in args.source else args.source

    for source in sources:
        scraper = SCRAPERS[source](**_build_kwargs(source, args))
        result = scraper.run(pages=args.pages)
        if inspect.isawaitable(result):
            asyncio.run(result)
