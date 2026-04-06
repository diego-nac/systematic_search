"""
Systematic Search - Streamlit UI

Frontend que consome API FastAPI
"""

import streamlit as st
import requests
import pandas as pd
from datetime import datetime
import json
from typing import List, Dict
import time

# ============================================================================
# CONFIG
# ============================================================================

API_BASE_URL = "http://localhost:8000/api/v1/search"

st.set_page_config(
    page_title="Systematic Search",
    page_icon="🔍",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Custom CSS
st.markdown(
    """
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
</style>
""",
    unsafe_allow_html=True,
)

# ============================================================================
# SESSION STATE
# ============================================================================

if "search_history" not in st.session_state:
    st.session_state.search_history = []

if "last_search_id" not in st.session_state:
    st.session_state.last_search_id = None

if "last_results" not in st.session_state:
    st.session_state.last_results = []

# ============================================================================
# HELPER FUNCTIONS
# ============================================================================


def api_request(method: str, endpoint: str, data: Dict = None) -> Dict:
    """Fazer requisição para API"""
    try:
        url = f"{API_BASE_URL}{endpoint}"

        if method == "GET":
            response = requests.get(url)
        elif method == "POST":
            response = requests.post(url, json=data)
        elif method == "DELETE":
            response = requests.delete(url)

        response.raise_for_status()
        return response.json() if response.status_code != 204 else {}

    except requests.exceptions.RequestException as e:
        st.error(f"❌ API Error: {str(e)}")
        return None


def get_search_status(search_id: str) -> Dict:
    """Obter status de uma busca"""
    return api_request("GET", f"/{search_id}")


def get_search_articles(search_id: str, skip: int = 0, limit: int = 20) -> Dict:
    """Obter artigos de uma busca"""
    return api_request("GET", f"/{search_id}/articles?skip={skip}&limit={limit}")


def create_search(query: str, sources: List[str], filters: Dict) -> Dict:
    """Criar nova busca"""
    payload = {
        "query": query,
        "sources": sources,
        "year_from": filters.get("year_from"),
        "year_to": filters.get("year_to"),
        "sort_by": filters.get("sort_by", "relevance"),
        "pages": filters.get("pages", 1),
        "language": filters.get("language", "en"),
        "google_scholar_reviews_only": filters.get(
            "google_scholar_reviews_only", False
        ),
        "semantic_scholar_open_access_only": filters.get(
            "semantic_scholar_open_access_only", False
        ),
    }
    return api_request("POST", "", payload)


def export_search(search_id: str, format: str) -> Dict:
    """Criar export job"""
    payload = {"format": format}
    return api_request("POST", f"/{search_id}/export", payload)


# ============================================================================
# SIDEBAR
# ============================================================================

with st.sidebar:
    st.title("⚙️ Configuration")

    # Source selection
    selected_sources = st.multiselect(
        "📚 Select Data Sources",
        options=[
            "arxiv",
            "ieee",
            "springer",
            "sciencedirect",
            "google_scholar",
            "semantic_scholar",
            "capes",
        ],
        default=["arxiv", "google_scholar"],
        help="Choose which academic sources to search",
    )

    st.divider()

    # Filters
    st.subheader("🔍 Filters")

    col1, col2 = st.columns(2)
    with col1:
        year_from = st.number_input(
            "From Year", value=2020, min_value=1990, max_value=2026
        )
    with col2:
        year_to = st.number_input("To Year", value=2026, min_value=1990, max_value=2026)

    sort_by = st.selectbox(
        "Sort By",
        options=["relevance", "date"],
        help="Sort results by relevance or publication date",
    )

    pages = st.number_input(
        "Pages to Scrape",
        value=1,
        min_value=1,
        max_value=5,
        help="Number of results pages (1 page ≈ 10-50 results)",
    )

    language = st.selectbox(
        "Language", options=["en", "pt", "es", "fr", "de"], help="Search language"
    )

    st.divider()

    # Advanced options
    st.subheader("🛠️ Advanced Options")

    if "google_scholar" in selected_sources:
        st.write("**Google Scholar**")
        gs_reviews = st.checkbox("Only Reviews", key="gs_reviews")
    else:
        gs_reviews = False

    if "semantic_scholar" in selected_sources:
        st.write("**Semantic Scholar**")
        ss_oa = st.checkbox("Open Access Only", key="ss_oa")
    else:
        ss_oa = False

    st.divider()

    # API Status
    try:
        health = requests.get("http://localhost:8000/health").json()
        st.success(f"✅ API Connected: {health['status']}")
    except:
        st.error("❌ API Offline")

# ============================================================================
# MAIN CONTENT
# ============================================================================

# Header
st.markdown("# 🔍 Systematic Search")
st.markdown("""
**Multi-source academic paper scraper**

Search across arXiv, IEEE, Springer, ScienceDirect, Google Scholar, Semantic Scholar, and more!
""")

st.divider()

# Search Input
col1, col2, col3 = st.columns([4, 1, 1])

with col1:
    query = st.text_input(
        "Search Keywords",
        placeholder="e.g., machine learning, graph neural networks...",
        label_visibility="collapsed",
    )

with col2:
    search_button = st.button("🔎 Search", use_container_width=True)

with col3:
    help_button = st.button("❓ Help", use_container_width=True)

if help_button:
    st.info("""
    ### Search Tips
    
    **Query Examples:**
    - `machine learning` - Multi-word search
    - `"graph neural networks"` - Exact phrase search
    - `transformers OR BERT` - OR logic
    
    **Features:**
    - Select multiple sources for comprehensive search
    - Filter by year range
    - Sort by relevance or date
    - Export results in multiple formats
    """)

# ============================================================================
# EXECUTE SEARCH
# ============================================================================

if search_button and query:
    if not selected_sources:
        st.error("❌ Please select at least one data source!")
    else:
        with st.spinner(f"🔍 Searching across {len(selected_sources)} sources..."):
            # Build filters dict
            filters = {
                "year_from": year_from,
                "year_to": year_to,
                "sort_by": sort_by,
                "pages": pages,
                "language": language,
                "google_scholar_reviews_only": gs_reviews,
                "semantic_scholar_open_access_only": ss_oa,
            }

            # Create search
            search_result = create_search(query, selected_sources, filters)

            if search_result:
                search_id = search_result.get("id")
                st.session_state.last_search_id = search_id
                st.success(f"✅ Search started with ID: {search_id}")
                st.info(
                    "⏳ Searching in background. Results will be available shortly..."
                )

                # Add to history
                st.session_state.search_history.append(
                    {
                        "query": query,
                        "search_id": search_id,
                        "timestamp": datetime.now(),
                        "sources": selected_sources,
                    }
                )

# ============================================================================
# DISPLAY RESULTS
# ============================================================================

if st.session_state.last_search_id:
    search_id = st.session_state.last_search_id

    # Get search status
    search_status = get_search_status(search_id)

    if search_status:
        st.subheader(
            f"📊 Search Results - Status: {search_status.get('status', 'unknown').upper()}"
        )

        # Metrics
        col1, col2, col3, col4 = st.columns(4)
        with col1:
            st.metric("📊 Total Results", search_status.get("total_results", 0))
        with col2:
            st.metric("📚 Sources", len(selected_sources))
        with col3:
            execution_time = search_status.get("execution_time")
            if execution_time is not None and isinstance(execution_time, (int, float)):
                st.metric("⏱️ Time (s)", f"{float(execution_time):.2f}")
            else:
                st.metric("⏱️ Time (s)", "⏳ Running...")
        with col4:
            if search_status.get("status") == "completed":
                st.metric("✅ Status", "Ready")
            elif search_status.get("status") == "running":
                st.metric("⏳ Status", "Running...")
            else:
                st.metric("⚠️ Status", search_status.get("status"))

        st.divider()

        # Auto-refresh when running
        if search_status.get("status") == "running":
            st.info("🔄 Busca em andamento... atualizando a cada 2 segundos")
            time.sleep(2)
            st.rerun()

        if (
            search_status.get("status") == "completed"
            and search_status.get("total_results", 0) > 0
        ):
            # Get articles
            articles_response = get_search_articles(search_id, skip=0, limit=50)

            if articles_response:
                articles = articles_response.get("articles", [])
                total = articles_response.get("total", 0)

                # Tabs
                tab1, tab2, tab3, tab4 = st.tabs(
                    ["📄 Cards View", "📊 Table View", "📈 Analytics", "💾 Export"]
                )

                # TAB 1: Cards View
                with tab1:
                    for i, article in enumerate(articles):
                        with st.container(border=True):
                            # Header
                            col1, col2 = st.columns([4, 1])
                            with col1:
                                st.markdown(
                                    f"### {article.get('source', 'Unknown').upper()}"
                                )
                            with col2:
                                if article.get("citation"):
                                    st.metric("Citations", article["citation"])

                            # Title
                            title = article.get("title", "N/A")
                            link = article.get("link", "")
                            if link:
                                st.markdown(f"### [{title}]({link})")
                            else:
                                st.markdown(f"### {title}")

                            # Authors + Date
                            authors = article.get("authors", [])
                            date = article.get("date", "N/A")
                            authors_str = (
                                ", ".join(authors[:3]) if authors else "Unknown"
                            )
                            st.caption(f"✍️ {authors_str} • 📅 {date}")

                            # Description
                            desc = article.get("description", "")
                            if desc:
                                st.write(
                                    desc[:300] + "..." if len(desc) > 300 else desc
                                )

                            # Metadata
                            col1, col2, col3 = st.columns(3)
                            with col1:
                                if article.get("doi"):
                                    st.caption(f"🔗 DOI: {article['doi']}")
                            with col2:
                                if article.get("citation"):
                                    st.caption(f"📈 {article['citation']} cites")
                            with col3:
                                if article.get("is_open_access"):
                                    st.caption("🔓 Open Access")

                            # Buttons
                            col1, col2, col3 = st.columns(3)
                            with col1:
                                if link:
                                    st.link_button(
                                        "🔗 Open", link, use_container_width=True
                                    )
                            with col2:
                                if article.get("doi"):
                                    doi_link = f"https://doi.org/{article['doi']}"
                                    st.link_button(
                                        "📄 DOI", doi_link, use_container_width=True
                                    )
                            with col3:
                                if st.button(
                                    f"📋 Copy",
                                    key=f"copy_{i}",
                                    use_container_width=True,
                                ):
                                    st.success("Copied to clipboard!")

                # TAB 2: Table View
                with tab2:
                    df_data = []
                    for r in articles:
                        df_data.append(
                            {
                                "Title": r.get("title", "")[:50],
                                "Authors": ", ".join(r.get("authors", [])[:2])
                                if r.get("authors")
                                else "N/A",
                                "Year": r.get("date", "N/A"),
                                "Citations": r.get("citation", 0),
                                "DOI": r.get("doi", ""),
                                "Source": r.get("source", "N/A"),
                            }
                        )

                    df = pd.DataFrame(df_data)
                    st.dataframe(df, use_container_width=True, hide_index=True)

                # TAB 3: Analytics
                with tab3:
                    col1, col2 = st.columns(2)

                    with col1:
                        # Results by source
                        source_counts = {}
                        for r in articles:
                            source = r.get("source", "unknown")
                            source_counts[source] = source_counts.get(source, 0) + 1

                        st.write("**Results by Source**")
                        st.bar_chart(pd.Series(source_counts))

                    with col2:
                        # Citation statistics
                        citations = [
                            r.get("citation", 0) for r in articles if r.get("citation")
                        ]
                        if citations:
                            st.write("**Citation Statistics**")
                            col_a, col_b, col_c = st.columns(3)
                            with col_a:
                                st.metric(
                                    "Average", f"{sum(citations) / len(citations):.0f}"
                                )
                            with col_b:
                                st.metric("Max", max(citations))
                            with col_c:
                                st.metric("Papers", len(citations))

                # TAB 4: Export
                with tab4:
                    st.write("**Export Results**")

                    col1, col2, col3, col4 = st.columns(4)

                    with col1:
                        if st.button("📊 CSV", use_container_width=True):
                            export_result = export_search(search_id, "csv")
                            if export_result:
                                st.success("Export started!")

                    with col2:
                        if st.button("📋 JSON", use_container_width=True):
                            export_result = export_search(search_id, "json")
                            if export_result:
                                st.success("Export started!")

                    with col3:
                        if st.button("📄 BibTeX", use_container_width=True):
                            export_result = export_search(search_id, "bibtex")
                            if export_result:
                                st.success("Export started!")

                    with col4:
                        if st.button("🔗 JSONL", use_container_width=True):
                            export_result = export_search(search_id, "jsonl")
                            if export_result:
                                st.success("Export started!")

        elif (
            search_status.get("status") == "completed"
            and search_status.get("total_results", 0) == 0
        ):
            st.warning("⚠️ Busca completou mas nenhum resultado foi encontrado")
            st.info("💡 Tente:")
            st.write("- Mudar os termos de busca")
            st.write("- Expandir o intervalo de anos")
            st.write("- Selecionar mais fontes de dados")

        elif search_status.get("status") == "running":
            st.info("⏳ Search is still running... Refresh to see updates")
            if st.button("🔄 Refresh", use_container_width=True):
                st.rerun()

        elif search_status.get("status") == "failed":
            st.error(f"❌ Search failed: {search_status.get('error', 'Unknown error')}")

        else:
            st.info("👋 No results yet. Check back in a moment!")

else:
    # Empty state
    st.info("👋 Start typing in the search box to find academic papers!")

    # Examples
    st.subheader("📌 Example Searches")
    col1, col2 = st.columns(2)

    with col1:
        if st.button("🔍 machine learning", use_container_width=True):
            st.session_state.search_query = "machine learning"
            st.rerun()

    with col2:
        if st.button("🔍 graph neural networks", use_container_width=True):
            st.session_state.search_query = "graph neural networks"
            st.rerun()

# ============================================================================
# FOOTER
# ============================================================================

st.divider()
st.caption("🔗 Powered by FastAPI + Streamlit | SQLite Database")
