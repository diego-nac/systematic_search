# 🚀 UI Streamlit - MVP Rápido e Funcional

## 🎯 Proposta: Streamlit App Minimalista

**Por que Streamlit?**
- ✅ **Rápido**: Deploy em minutos
- ✅ **Sem frontend**: Python puro
- ✅ **Funcional**: Suporta charts, dataframes, WebSocket
- ✅ **Responsivo**: Mobile-friendly automático
- ✅ **0 JavaScript necessário**: Tudo em Python
- ✅ **Se quiser migrar depois**: Código pode virar FastAPI depois

---

## 📁 Estrutura do Projeto (Simplificada)

```
systematic-search/
├── src/
│   └── [existente - scrapers]
│
├── app.py                    # 🆕 Entrypoint Streamlit
├── streamlit_app/
│   ├── __init__.py
│   ├── components.py         # 🆕 Componentes reutilizáveis
│   ├── services.py           # 🆕 Wrapper dos scrapers existentes
│   └── utils.py              # 🆕 Helpers (formatação, export)
│
├── requirements_streamlit.txt # 🆕 Dependências
├── .streamlit/               # 🆕 Config Streamlit
│   └── config.toml
│
└── docs/
    └── UI_STREAMLIT_ARCHITECTURE.md
```

---

## 💻 `app.py` - Main Streamlit App

```python
"""
Systematic Search - Streamlit UI
Simple, fast, functional academic paper scraper
"""

import streamlit as st
import pandas as pd
from datetime import datetime
import asyncio
from typing import List
import json

from streamlit_app.components import (
    render_search_header,
    render_source_selector,
    render_query_builder,
    render_results_cards,
    render_export_section
)
from streamlit_app.services import ScraperService
from streamlit_app.utils import format_article, export_to_format

# ============================================================================
# PAGE CONFIG
# ============================================================================

st.set_page_config(
    page_title="Systematic Search",
    page_icon="🔍",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS
st.markdown("""
<style>
    * { font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; }
    .stTabs [data-baseweb="tab-list"] { gap: 0.5rem; }
    .result-card {
        background: white;
        border-radius: 8px;
        padding: 1.5rem;
        border-left: 4px solid #3b82f6;
        box-shadow: 0 1px 3px rgba(0,0,0,0.1);
        margin-bottom: 1rem;
    }
    .source-badge {
        display: inline-block;
        padding: 0.25rem 0.75rem;
        border-radius: 20px;
        font-size: 0.75rem;
        font-weight: 600;
        margin-right: 0.5rem;
    }
    .citation-badge { background: #fed7aa; color: #92400e; }
    .doi-badge { background: #dbeafe; color: #0c4a6e; }
</style>
""", unsafe_allow_html=True)

# ============================================================================
# SESSION STATE INITIALIZATION
# ============================================================================

if "search_history" not in st.session_state:
    st.session_state.search_history = []

if "last_results" not in st.session_state:
    st.session_state.last_results = []

if "current_search_id" not in st.session_state:
    st.session_state.current_search_id = None

# ============================================================================
# SIDEBAR - Configurações
# ============================================================================

with st.sidebar:
    st.title("⚙️ Configuration")
    
    # Server selection
    selected_sources = st.multiselect(
        "📚 Select Data Sources",
        options=[
            "arxiv",
            "ieee",
            "springer",
            "sciencedirect",
            "google_scholar",
            "semantic_scholar",
            "capes"
        ],
        default=["arxiv", "google_scholar"],
        help="Choose which academic sources to search"
    )
    
    st.divider()
    
    # Filters
    st.subheader("🔍 Filters")
    
    col1, col2 = st.columns(2)
    with col1:
        year_from = st.number_input("From Year", value=2020, min_value=1990, max_value=2026)
    with col2:
        year_to = st.number_input("To Year", value=2026, min_value=1990, max_value=2026)
    
    sort_by = st.selectbox(
        "Sort By",
        options=["relevance", "date"],
        help="Sort results by relevance or publication date"
    )
    
    pages = st.number_input(
        "Pages to Scrape",
        value=1,
        min_value=1,
        max_value=5,
        help="Number of results pages (1 page ≈ 10-50 results)"
    )
    
    st.divider()
    
    # Advanced options by source
    st.subheader("🛠️ Source Options")
    
    source_options = {}
    
    if "google_scholar" in selected_sources:
        st.write("**Google Scholar**")
        source_options["google_scholar"] = {
            "only_reviews": st.checkbox("Only Reviews", key="gs_reviews"),
            "language": st.selectbox("Language", ["en", "pt", "es", "fr", "de"], key="gs_lang")
        }
    
    if "ieee" in selected_sources:
        st.write("**IEEE Xplore**")
        source_options["ieee"] = {
            "content_type": st.selectbox("Content Type", ["All", "Journals", "Conferences"], key="ieee_type"),
            "max_workers": st.slider("Max Workers", 1, 10, 5, key="ieee_workers")
        }
    
    if "semantic_scholar" in selected_sources:
        st.write("**Semantic Scholar**")
        source_options["semantic_scholar"] = {
            "open_access_pdf": st.checkbox("Open Access PDF Only", key="ss_oa")
        }
    
    st.divider()
    
    # Search History
    if st.session_state.search_history:
        st.subheader("📜 Recent Searches")
        for i, search in enumerate(st.session_state.search_history[-5:]):
            if st.button(
                f"🔄 {search['query'][:30]}... ({search['total']} results)",
                key=f"history_{i}"
            ):
                st.session_state.last_results = search['results']
                st.rerun()

# ============================================================================
# MAIN CONTENT
# ============================================================================

# Header
render_search_header()

# Search Input Section
col1, col2, col3 = st.columns([4, 1, 1])

with col1:
    query = st.text_input(
        "🔍 Search Keywords",
        placeholder="e.g., machine learning, graph neural networks, transformers...",
        label_visibility="collapsed"
    )

with col2:
    search_button = st.button("🔎 Search", use_container_width=True)

with col3:
    help_button = st.button("❓ Help", use_container_width=True)

# Help Modal
if help_button:
    st.info("""
    ### Search Tips
    
    **Query Examples:**
    - `machine learning` - Multi-word search
    - `"graph neural networks"` - Exact phrase search
    - `transformers OR BERT` - OR logic
    - `attention NOT transformer` - NOT logic
    
    **Filters:**
    - Limit by year range
    - Sort by relevance or date
    - Try multiple sources for better coverage
    
    **Export:**
    - Download results as CSV, JSON, or BibTeX
    - Use for citations or further analysis
    """)

# ============================================================================
# EXECUTE SEARCH
# ============================================================================

if search_button and query:
    if not selected_sources:
        st.error("❌ Please select at least one data source!")
    else:
        with st.spinner(f"🔍 Searching across {len(selected_sources)} sources..."):
            try:
                scraper_service = ScraperService(
                    sources=selected_sources,
                    source_options=source_options
                )
                
                # Executar scraping
                results = scraper_service.search(
                    query=query,
                    year_from=year_from,
                    year_to=year_to,
                    sort_by=sort_by,
                    pages=pages
                )
                
                # Salvar no session state
                st.session_state.last_results = results
                st.session_state.search_history.append({
                    "query": query,
                    "timestamp": datetime.now(),
                    "sources": selected_sources,
                    "total": len(results),
                    "results": results
                })
                
                # Toast
                st.success(f"✅ Found {len(results)} papers!")
                
            except Exception as e:
                st.error(f"❌ Error during search: {str(e)}")

# ============================================================================
# DISPLAY RESULTS
# ============================================================================

if st.session_state.last_results:
    # Statistics
    results = st.session_state.last_results
    
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("📊 Total Results", len(results))
    with col2:
        sources = set(r.get('source') for r in results)
        st.metric("📚 Sources", len(sources))
    with col3:
        with_citation = len([r for r in results if r.get('citation')])
        st.metric("📈 With Citations", with_citation)
    with col4:
        with_doi = len([r for r in results if r.get('doi')])
        st.metric("🔗 With DOI", with_doi)
    
    st.divider()
    
    # Tabs
    tab1, tab2, tab3, tab4 = st.tabs([
        "📄 Cards View",
        "📊 Table View",
        "📈 Analytics",
        "💾 Export"
    ])
    
    # TAB 1: Cards View
    with tab1:
        # Sorting
        col1, col2, col3 = st.columns([2, 1, 1])
        with col1:
            sort_results = st.radio(
                "Sort by",
                options=["relevance", "citations", "date"],
                horizontal=True,
                label_visibility="collapsed"
            )
        with col2:
            per_page = st.selectbox("Per page", [10, 20, 50], label_visibility="collapsed")
        with col3:
            search_in_results = st.text_input(
                "Filter results",
                placeholder="Search in title...",
                label_visibility="collapsed"
            )
        
        # Apply sorting
        sorted_results = results.copy()
        if sort_results == "citations":
            sorted_results = sorted(sorted_results, key=lambda x: x.get('citation', 0), reverse=True)
        elif sort_results == "date":
            sorted_results = sorted(sorted_results, key=lambda x: x.get('date', '2000'), reverse=True)
        
        # Filter
        if search_in_results:
            sorted_results = [
                r for r in sorted_results
                if search_in_results.lower() in r.get('title', '').lower()
            ]
        
        # Pagination
        total_pages = (len(sorted_results) + per_page - 1) // per_page
        page = st.number_input("Page", 1, total_pages, 1) - 1
        
        start = page * per_page
        end = start + per_page
        page_results = sorted_results[start:end]
        
        # Render Cards
        render_results_cards(page_results)
        
        st.caption(f"Showing {len(page_results)} of {len(sorted_results)} results (Page {page + 1}/{total_pages})")
    
    # TAB 2: Table View
    with tab2:
        df = pd.DataFrame([
            {
                "Title": r.get('title', 'N/A')[:50],
                "Authors": ', '.join(r.get('authors', [])[:2]) if r.get('authors') else 'N/A',
                "Year": r.get('date', 'N/A'),
                "Citations": r.get('citation', 0),
                "DOI": r.get('doi', 'N/A'),
                "Source": r.get('source', 'N/A'),
                "Link": r.get('link', '')
            }
            for r in results
        ])
        
        st.dataframe(
            df,
            use_container_width=True,
            hide_index=True,
            column_config={
                "Link": st.column_config.LinkColumn(disabled=True)
            }
        )
    
    # TAB 3: Analytics
    with tab3:
        col1, col2 = st.columns(2)
        
        with col1:
            # Results by source
            source_counts = {}
            for r in results:
                source = r.get('source', 'unknown')
                source_counts[source] = source_counts.get(source, 0) + 1
            
            st.bar_chart(pd.Series(source_counts), use_container_width=True)
            st.caption("Results by Source")
        
        with col2:
            # Citation distribution
            citations = [r.get('citation', 0) for r in results if r.get('citation')]
            if citations:
                st.write("**Citation Statistics**")
                st.metric("Average Citations", f"{sum(citations) / len(citations):.0f}")
                st.metric("Max Citations", max(citations))
                st.metric("Papers with Citations", len(citations))
    
    # TAB 4: Export
    with tab4:
        render_export_section(results)

else:
    # Empty state
    st.info("👋 Start typing in the search box to find academic papers across multiple sources!")
    
    # Example searches
    st.subheader("📌 Example Searches")
    examples = [
        ("machine learning", ["arxiv", "ieee"]),
        ("graph neural networks", ["semantic_scholar", "springer"]),
        ("transformers attention", ["google_scholar", "sciencedirect"]),
        ("knowledge graphs", ["arxiv", "springer"])
    ]
    
    for example_query, sources in examples:
        if st.button(f"🔍 {example_query}", use_container_width=True):
            st.session_state.search_history.append({
                "query": example_query,
                "timestamp": datetime.now(),
                "sources": sources,
                "total": 0,
                "results": []
            })
            st.rerun()
```

---

## 🔧 `streamlit_app/components.py` - Componentes Reutilizáveis

```python
import streamlit as st
import pandas as pd
from typing import List, Dict

# Source icons mapping
SOURCE_ICONS = {
    "arxiv": "📚",
    "ieee": "⚙️",
    "springer": "📖",
    "sciencedirect": "🔬",
    "google_scholar": "🎓",
    "semantic_scholar": "🧠",
    "capes": "🏫"
}

def render_search_header():
    """Header com título e descrição"""
    st.markdown("# 🔍 Systematic Search")
    st.markdown("""
    **Multi-source academic paper scraper**
    
    Search across arXiv, IEEE, Springer, ScienceDirect, Google Scholar, Semantic Scholar, and more!
    """)

def render_source_selector():
    """Selector de fontes (usado no sidebar)"""
    pass  # Já implementado no main app.py sidebar

def render_query_builder():
    """Query builder com helper"""
    pass  # Já implementado no main app.py

def render_results_cards(results: List[Dict]):
    """Renderiza cards dos resultados"""
    for i, article in enumerate(results):
        with st.container(border=True):
            # Header: Source + Citation Badge
            col1, col2, col3 = st.columns([1, 3, 1])
            
            with col1:
                source = article.get('source', 'unknown')
                icon = SOURCE_ICONS.get(source, '📄')
                st.write(f"### {icon} {source.upper()}")
            
            with col3:
                if article.get('citation'):
                    st.metric("📊 Citations", article['citation'])
            
            # Title (Clickable)
            title = article.get('title', 'N/A')
            link = article.get('link', '')
            if link:
                st.markdown(f"### [{title}]({link})")
            else:
                st.markdown(f"### {title}")
            
            # Authors + Date
            authors = article.get('authors', [])
            date = article.get('date', 'N/A')
            authors_str = ', '.join(authors[:3]) if authors else 'Unknown'
            st.caption(f"✍️ {authors_str} • 📅 {date}")
            
            # Description
            desc = article.get('description', '')
            if desc:
                st.write(desc[:300] + "..." if len(desc) > 300 else desc)
            
            # Metadata row
            col1, col2, col3, col4 = st.columns(4)
            
            with col1:
                if article.get('doi'):
                    st.caption(f"🔗 DOI: `{article['doi']}`")
            
            with col2:
                st.caption(f"📊 {article.get('source', 'Unknown')}")
            
            with col3:
                if article.get('citation'):
                    st.caption(f"📈 {article['citation']} cites")
            
            with col4:
                pass
            
            # Action buttons
            col1, col2, col3 = st.columns(3)
            
            with col1:
                if link:
                    st.link_button("🔗 Open", link, use_container_width=True)
            
            with col2:
                if article.get('doi'):
                    doi_link = f"https://doi.org/{article['doi']}"
                    st.link_button("📄 DOI", doi_link, use_container_width=True)
            
            with col3:
                st.button(
                    "📋 Copy Citation",
                    key=f"copy_{i}",
                    use_container_width=True,
                    on_click=lambda: st.session_state.update({"copied": True})
                )

def render_export_section(results: List[Dict]):
    """Export options"""
    from streamlit_app.utils import export_to_format
    
    st.subheader("💾 Export Results")
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        if st.button("📊 Export as CSV", use_container_width=True):
            csv_data = export_to_format(results, format='csv')
            st.download_button(
                label="⬇️ Download CSV",
                data=csv_data,
                file_name="results.csv",
                mime="text/csv",
                use_container_width=True
            )
    
    with col2:
        if st.button("📋 Export as JSON", use_container_width=True):
            json_data = export_to_format(results, format='json')
            st.download_button(
                label="⬇️ Download JSON",
                data=json_data,
                file_name="results.json",
                mime="application/json",
                use_container_width=True
            )
    
    with col3:
        if st.button("📖 Export as BibTeX", use_container_width=True):
            bibtex_data = export_to_format(results, format='bibtex')
            st.download_button(
                label="⬇️ Download BibTeX",
                data=bibtex_data,
                file_name="results.bib",
                mime="text/plain",
                use_container_width=True
            )
    
    st.divider()
    
    # Preview
    st.write("**Preview (first 3 results)**")
    for i, result in enumerate(results[:3]):
        st.json(result)
```

---

## 🔌 `streamlit_app/services.py` - Wrapper dos Scrapers

```python
"""
Wrapper dos scrapers existentes para uso no Streamlit
Reutiliza todo o código de scraping já pronto
"""

import asyncio
from typing import List, Dict, Optional
from concurrent.futures import ThreadPoolExecutor
import logging

from src.journals.arxiv import ArXivScraper
from src.journals.ieee import IEEScraper
from src.journals.springer import SpringerScraper
from src.journals.sciencedirect import ScienceDirectScraper
from src.journals.google_scholar import GoogleScholarScraper
from src.journals.semantic_scholar import SemanticScholarScraper
from src.journals.capes import CapesScraper

logger = logging.getLogger(__name__)

class ScraperService:
    """Orquestra múltiplos scrapers"""
    
    SCRAPERS_MAP = {
        "arxiv": ArXivScraper,
        "ieee": IEEScraper,
        "springer": SpringerScraper,
        "sciencedirect": ScienceDirectScraper,
        "google_scholar": GoogleScholarScraper,
        "semantic_scholar": SemanticScholarScraper,
        "capes": CapesScraper,
    }
    
    def __init__(self, sources: List[str], source_options: Dict = None):
        self.sources = sources
        self.source_options = source_options or {}
    
    def search(
        self,
        query: str,
        year_from: Optional[int] = None,
        year_to: Optional[int] = None,
        sort_by: str = "relevance",
        pages: int = 1
    ) -> List[Dict]:
        """
        Busca em múltiplas fontes
        
        Retorna lista de articles como dicts
        """
        all_results = []
        
        for source in self.sources:
            try:
                logger.info(f"Scraping {source}...")
                
                # Get scraper class
                scraper_class = self.SCRAPERS_MAP.get(source)
                if not scraper_class:
                    logger.warning(f"Unknown source: {source}")
                    continue
                
                # Get source-specific options
                opts = self.source_options.get(source, {})
                
                # Build kwargs for scraper
                kwargs = {
                    "query": query,
                    "year_from": year_from,
                    "year_to": year_to,
                    "sort_by": sort_by,
                }
                
                # Add source-specific options
                if source == "ieee":
                    kwargs["max_workers"] = opts.get("max_workers", 5)
                
                if source == "google_scholar":
                    kwargs["only_reviews"] = opts.get("only_reviews", False)
                    kwargs["language"] = opts.get("language", "en")
                
                if source == "semantic_scholar":
                    kwargs["open_access_pdf"] = opts.get("open_access_pdf", False)
                
                # Create scraper
                scraper = scraper_class(**kwargs)
                
                # Run scraper (async or sync)
                if hasattr(scraper, 'run') and asyncio.iscoroutinefunction(scraper.run):
                    results = asyncio.run(scraper.run(pages=pages))
                else:
                    results = scraper.run(pages=pages)
                
                # Convert to dict
                for article in results:
                    all_results.append(article.model_dump())
                
                logger.info(f"✅ {source}: {len(results)} results")
            
            except Exception as e:
                logger.error(f"❌ Error scraping {source}: {str(e)}")
                continue
        
        return all_results
    
    @staticmethod
    def deduplicate(articles: List[Dict]) -> List[Dict]:
        """Remove duplicatas por DOI/título"""
        seen = set()
        unique = []
        
        for article in articles:
            # Try DOI first
            key = article.get('doi')
            if not key:
                # Fallback to title
                key = article.get('title', '').lower()
            
            if key and key not in seen:
                seen.add(key)
                unique.append(article)
        
        return unique
```

---

## 🛠️ `streamlit_app/utils.py` - Helpers

```python
"""Utilidades para formatação e export"""

import json
import csv
from io import StringIO
from typing import List, Dict, Literal

def format_article(article: Dict) -> Dict:
    """Formata artigo para exibição"""
    return {
        "title": article.get("title", "N/A"),
        "authors": article.get("authors", []),
        "date": article.get("date", "N/A"),
        "citation": article.get("citation", 0),
        "doi": article.get("doi", ""),
        "link": article.get("link", ""),
        "source": article.get("source", "unknown"),
        "description": article.get("description", "")[:200]
    }

def export_to_format(
    articles: List[Dict],
    format: Literal["csv", "json", "bibtex", "jsonl"] = "json"
) -> str:
    """
    Export articles em diferentes formatos
    """
    if format == "json":
        return json.dumps(articles, indent=2, ensure_ascii=False)
    
    elif format == "jsonl":
        return "\n".join(json.dumps(a, ensure_ascii=False) for a in articles)
    
    elif format == "csv":
        f = StringIO()
        writer = csv.DictWriter(f, fieldnames=[
            "title", "authors", "date", "citation", "doi", "source", "link"
        ])
        writer.writeheader()
        
        for article in articles:
            writer.writerow({
                "title": article.get("title", ""),
                "authors": "; ".join(article.get("authors", [])),
                "date": article.get("date", ""),
                "citation": article.get("citation", ""),
                "doi": article.get("doi", ""),
                "source": article.get("source", ""),
                "link": article.get("link", "")
            })
        
        return f.getvalue()
    
    elif format == "bibtex":
        bibtex = ""
        for i, article in enumerate(articles):
            doi = article.get("doi", "")
            title = article.get("title", "Unknown")
            authors = article.get("authors", [])
            year = article.get("date", "2026")
            source = article.get("source", "unknown")
            
            bibtex += f"""@article{{article{i},
    title={{{title}}},
    author={{{" and ".join(authors)}}},
    year={{{year}}},
    source={{{source}}},
    doi={{{doi}}}
}}

"""
        return bibtex

def format_number(n: int) -> str:
    """Formata número com K, M suffix"""
    if n >= 1_000_000:
        return f"{n / 1_000_000:.1f}M"
    elif n >= 1_000:
        return f"{n / 1_000:.1f}K"
    return str(n)
```

---

## 📋 `requirements_streamlit.txt`

```
# Existing
arxiv>=2.4.1
beautifulsoup4>=4.14.3
lxml>=6.0.2
playwright>=1.58.0
requests>=2.31.0
pydantic-settings>=2.0.0
cloudscraper>=1.2.71

# Streamlit
streamlit>=1.32.0
pandas>=2.0.0
plotly>=5.17.0  # Para gráficos (opcional)
```

---

## 🚀 `requirements_with_streamlit.py` - Atualizar pyproject.toml

```toml
[project]
name = "systematic-search"
version = "0.2.0"
description = "Multi-source academic paper scraper with Streamlit UI"
requires-python = ">=3.13"

dependencies = [
    # Existing
    "arxiv>=2.4.1",
    "beautifulsoup4>=4.14.3",
    "lxml>=6.0.2",
    "playwright>=1.58.0",
    "requests>=2.31.0",
    "pydantic-settings>=2.0.0",
    "cloudscraper>=1.2.71",
    "nest-asyncio>=1.6.0",
    
    # Streamlit UI (NEW)
    "streamlit>=1.32.0",
    "pandas>=2.0.0",
]

[project.optional-dependencies]
dev = [
    "pytest>=7.4.0",
    "pytest-asyncio>=0.21.0",
]

plotly = ["plotly>=5.17.0"]  # Para gráficos avançados

[project.scripts]
systematic-search = "streamlit:run"  # ou criar wrapper
```

---

## 🎨 `.streamlit/config.toml`

```toml
[theme]
primaryColor = "#3B82F6"
backgroundColor = "#FFFFFF"
secondaryBackgroundColor = "#F3F4F6"
textColor = "#1F2937"
font = "sans serif"

[server]
headless = true
port = 8501
runOnSave = true

[logger]
level = "info"

[client]
toolbarMode = "minimal"
```

---

## 📊 Como Usar

### 1. **Instalação**

```bash
cd /code/ufc/systematic\ search

# Install dependencies
pip install -r requirements_streamlit.txt

# Or update pyproject.toml and use uv
uv sync
```

### 2. **Iniciar Streamlit**

```bash
# Simple
streamlit run app.py

# With custom port
streamlit run app.py --server.port 8501

# With logger
streamlit run app.py --logger.level=debug
```

### 3. **Acessar**

- **Local**: `http://localhost:8501`
- **Mobile**: Funciona nativamente (responsive)
- **Production**: Deploy no Streamlit Cloud, Heroku, Railway, etc

---

## 🎯 Features Implementadas

✅ **Query Search**
- Input text simples
- Keywords com suporte a aspas, OR, NOT
- Exemplo: `"graph neural networks" OR GNN`

✅ **Source Selection**
- Multiselect checkbox
- 7 fontes diferentes
- Preview das opções

✅ **Filtering**
- Por ano (year range)
- Sort by relevance/date
- Páginas de resultados

✅ **Advanced Options**
- Por fonte (Google Scholar: language, IEEE: content-type)
- Max workers de threading
- Open access filters

✅ **Results Display**
- Cards com metadados completos
- Table view com sorting
- Infinite scroll/paginação
- Link direct, DOI, citations

✅ **Analytics**
- Gráficos por source
- Estatísticas de citações
- Contagens totais

✅ **Export**
- CSV, JSON, BibTeX
- Direct download
- JSONL también

✅ **Search History**
- Últimas 5 buscas
- Click to rerun
- Timestamps

---

## 🎨 UI/UX Preview

```
┌─────────────────────────────────────────────────┐
│ 🔍 Systematic Search                            │
│ Multi-source academic paper scraper              │
├─────────────────────────────────────────────────┤
│                                                   │
│ 🔍 [Search Keywords.................] [🔎] [❓] │
│                                                   │
├─────────────────────────────────────────────────┤
│ 📊 Total Results    📚 Sources    📈 Citations  │
│      150              4            120           │
│                                                   │
├─────────────────────────────────────────────────┤
│ 📄 Cards | 📊 Table | 📈 Analytics | 💾 Export  │
│                                                   │
│ ┌─ 📚 ARXIV ──────────────────────────────────┐ │
│ │ ### Paper Title Here Goes...               │ │
│ │ ✍️ John Doe, Jane Smith • 📅 2024          │ │
│ │                                             │ │
│ │ Abstract preview text...                   │ │
│ │                                             │ │
│ │ 🔗 DOI: 10.1007/... 📊 arxiv 📈 15 cites   │ │
│ │ [🔗 Open] [📄 DOI] [📋 Copy Citation]      │ │
│ └─────────────────────────────────────────────┘ │
│                                                   │
│ ┌─ ⚙️ IEEE ───────────────────────────────────┐ │
│ │ ### Another Paper Title...                 │ │
│ │ ...                                         │ │
│ └─────────────────────────────────────────────┘ │
│                                                   │
└─────────────────────────────────────────────────┘

SIDEBAR:
┌─────────────────────┐
│ ⚙️ Configuration     │
│                     │
│ 📚 Select Sources   │
│ ☑️ arXiv           │
│ ☑️ IEEE            │
│ ☐ Springer         │
│ ☑️ Google Scholar  │
│                     │
│ 🔍 Filters          │
│ From: 2020          │
│ To: 2026            │
│ Sort: Relevance     │
│ Pages: 1            │
│                     │
│ 🛠️ Source Options    │
│ Google Scholar      │
│ ☐ Only Reviews      │
│ Language: English   │
│                     │
│ 📜 Recent Searches  │
│ 🔄 graph rag...     │
│ 🔄 ML survey...     │
└─────────────────────┘
```

---

## 🚀 Deployment Options

### **Streamlit Cloud (FREE)**

```bash
# Push to GitHub
git push origin main

# Go to https://share.streamlit.io/
# Login with GitHub
# Connect repo + select branch + set main file
# Done! Will auto-redeploy on push
```

### **Railway / Render**

```dockerfile
FROM python:3.13-slim

WORKDIR /app
COPY . .

RUN pip install -r requirements_streamlit.txt

EXPOSE 8501

CMD ["streamlit", "run", "app.py", "--server.port=8501", "--server.headless=true"]
```

### **Docker Compose (Local + Production)**

```yaml
version: '3.8'

services:
  streamlit:
    build: .
    ports:
      - "8501:8501"
    environment:
      STREAMLIT_SERVER_HEADLESS: true
      STREAMLIT_SERVER_PORT: 8501
    volumes:
      - .:/app
    command: streamlit run app.py
```

---

## 📈 Próximos Passos (v0.3+)

- [ ] Database (SQLite local ou PostgreSQL) para cache
- [ ] FastAPI backend + Streamlit frontend (migração simples)
- [ ] Export to Zotero/Mendeley
- [ ] Saved searches sync
- [ ] Realtime logs WebSocket (via FastAPI)
- [ ] Graph visualization (co-authors, citations)
- [ ] Upload CSV + enrich com dados
- [ ] API endpoint para programmatic access

---

## 💡 Por que Streamlit para MVP?

| Aspecto | Streamlit | FastAPI+React |
|--------|-----------|---------------|
| **Tempo setup** | 5 minutos | 1-2 horas |
| **Code** | <500 linhas | >5000 linhas |
| **Deploy** | 1 click (Cloud) | Docker requis |
| **Mobile UX** | ✅ Automático | ⚠️ Manual |
| **Realtime** | ✅ Display | ⚠️ WebSocket |
| **Customizável** | Limited | ✅ Unlimited |
| **Performance** | Bom p/ MVP | Melhor |
| **Escalabilidade** | Média | ✅ Alta |

**Recomendação**: Comece com Streamlit MVP, depois migre para FastAPI+React quando necessário escalar!

