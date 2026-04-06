# 🏗️ Arquitetura do Systematic Search

## Visão Geral

Systematic Search é um **framework modular de scraping** com arquitetura em camadas:

```
┌─────────────────────────────────────────────┐
│         API / User Interface Layer          │
│      (CLI, Jupyter, Direct Python)          │
└────────────────────┬────────────────────────┘
                     │
┌────────────────────▼────────────────────────┐
│       Orchestration Layer                   │
│   (ArgumentParsing, SourceSelection)        │
└────────────────────┬────────────────────────┘
                     │
┌────────────────────▼────────────────────────┐
│       Scraper Abstraction Layer             │
│   (BaseScraper, BaseHttpScraper)            │
└────────────────────┬────────────────────────┘
                     │
┌─────────┬──────────┼──────────┬─────────────┐
│         │          │          │             │
▼         ▼          ▼          ▼             ▼
HTTP    Browser   API      Custom       Fallback
Requests Automation Direct   Parsers      Methods
```

## 1. Camada de Interface

### CLI (Command Line Interface)

**Arquivo:** `src/cli.py`

```python
def run(argv: list[str] | None = None) -> None:
    # 1. Parse arguments
    parser = build_parser()
    args = parser.parse_args(argv)
    
    # 2. Determine sources
    sources = list(SCRAPERS) if "all" in args.source else args.source
    
    # 3. For each source, create scraper and run
    for source in sources:
        scraper_class = SCRAPERS[source]
        kwargs = _build_kwargs(source, args)
        scraper = scraper_class(**kwargs)
        result = scraper.run(pages=args.pages)
```

**Fluxo:**
```
CLI Arguments → Parser → Namespace → _build_kwargs() → Scraper → run()
```

### Python Direct

```python
from src.journals.google_scholar import GoogleScholarScraper

scraper = GoogleScholarScraper(query="...", year_from=..., ...)
results = scraper.run(pages=2)
```

**Vantagem:** Controle fino, integração em pipelines

### Jupyter Notebook

```python
import sys
sys.path.append('..')
from src.journals.arxiv import ArXivScraper

scraper = ArXivScraper(query="...")
results = scraper.run(pages=1)
```

## 2. Camada de Orquestração

### Argument Parser

**Responsabilidade:** Validar e normalizar argumentos do CLI

```python
def build_parser() -> argparse.ArgumentParser:
    # Define todos os argumentos possíveis
    # Genérico: query, source, year-from, year-to, pages
    # Por-fonte: --only-reviews (GS), --fields-of-study (SS), etc
```

### Build Kwargs

**Responsabilidade:** Mapear argumentos CLI para parâmetros do scraper

```python
def _build_kwargs(source: str, args: argparse.Namespace) -> dict:
    if source == "google_scholar":
        return {
            "query": args.query,
            "year_from": args.year_from,
            "year_to": args.year_to,
            "sort_by": args.sort_by,
            "only_reviews": args.only_reviews,  # GS-specific
            "language": args.language,          # GS-specific
        }
    # ...
```

**Por quê:**
- Cada scraper tem parâmetros diferentes
- Não todos usam todos os argumentos
- Mapping explícito evita erros

## 3. Camada de Abstração de Scrapers

### BaseScraper (Abstract Class)

**Arquivo:** `src/journals/base.py`

**Métodos Principais:**

```python
class BaseScraper(ABC):
    """Base abstrata para todos os scrapers."""
    
    SOURCE: str = ""          # Identificador único
    BASE_URL: str = ""        # URL base 
    RESULTS_SELECTOR: str = ""# CSS selector (para esperar)
    
    @staticmethod
    def extract_doi_from_link(link: str) -> Optional[str]:
        """
        Extrai DOI do link usando regex padrão DOI.
        
        Pattern: 10.\d+/[^\s\"']+
        
        Exemplos:
        - https://link.springer.com/article/10.1007/s11269-025-04312-5
          → Returns: "10.1007/s11269-025-04312-5"
        
        - https://www.sciencedirect.com/science/article/pii/S0140-6736(22)00018-4
          → Returns: None (sem padrão DOI no link)
        
        - https://doi.org/10.1109/ICCV.2021.00900
          → Returns: "10.1109/ICCV.2021.00900"
        """
        if not link:
            return None
        m = re.search(r'10\.\d+/[^\s"\'<>{}|\\^[\]`]+', link)
        if m:
            doi = m.group(0)
            # Remover pontuação final
            doi = re.sub(r'[.,;:!?]+$', '', doi)
            return doi
        return None
    
    def __init__(self, query: str, year_from: ..., ...):
        # Inicializa parâmetros
        # Prepara output_file
        
    @abstractmethod
    def build_url(self, page: int = 1) -> str:
        """Constrói URL com filtros para página específica."""
        
    @abstractmethod
    def parse_results(self, soup: BeautifulSoup) -> List[Article]:
        """Parse HTML/JSON e extrai artigos com DOI."""
        
    def run(self, pages: int = 1) -> List[Article]:
        """Pipeline completo: fetch → parse → save."""
        articles = []
        for page in range(1, pages + 1):
            url = self.build_url(page)
            soup = self.fetch(url)  # Subclasses implementam
            page_articles = self.parse_results(soup)
            articles.extend(page_articles)
            # Save to JSONL
        return articles
```

### BaseHttpScraper (Subclass)

**Arquivo:** `src/journals/base.py`

```python
class BaseHttpScraper(BaseScraper):
    """Para scrapers que usam HTTP requests simples."""
    
    HEADERS = {
        "User-Agent": "Mozilla/5.0 ...",
        "Accept-Language": "en-US,en;q=0.9",
    }
    
    def _fetch(self, page: int) -> requests.Response:
        """Fazer HTTP request."""
        url = self.build_url(page)
        return requests.get(url, headers=self.HEADERS, timeout=...)
    
    def parse_results(self, response: requests.Response) -> List[Article]:
        """Parse JSON response (subclasses os implementam)."""
```

### Hierarchy

```
BaseScraper (ABC)
├── BaseHttpScraper
│   ├── ArXivScraper
│   ├── SemanticScholarScraper
│   ├── CapesScraper
│   └── ...
├── BasePlaywrightScraper
│   └── GoogleScholarScraper
└── BrowserScraper
    └── (Futuros scrapers com Drission)
```

## 4. Camada de Implementação (Scrapers Específicos)

### ArXiv Scraper

**Arquivo:** `src/journals/arxiv.py`

```python
class ArXivScraper(BaseHttpScraper):
    SOURCE = "arxiv"
    BASE_URL = "http://export.arxiv.org/api/query"
    
    def build_url(self, page: int = 1) -> str:
        # Construir query arXiv com filtros
        #  ?search_query=...&start=...&max_results=...
        
    def parse_results(self, response) -> List[Article]:
        # Parse XML feed
        # Extract: title, authors, summary, date, link
        # Return List[Article]
```

**Features:**
- ✅ Sem rate limit
- ✅ API direta (XML feed)
- ✅ Rápido e confiável

### Google Scholar Scraper

**Arquivo:** `src/journals/google_scholar.py`

```python
class GoogleScholarScraper(BaseScraper):
    SOURCE = "google_scholar"
    BASE_URL = "https://scholar.google.com/scholar"
    
    def build_url(self, page: int = 1) -> str:
        # scholar.google.com/scholar?q=...&start=...&hl=...
        
    async def fetch(self, url: str) -> BeautifulSoup:
        # Usar DrissionPage para renderizar JS + reCAPTCHA
        # Fallback: cloudscraper
        
    def parse_results(self, soup: BeautifulSoup) -> List[Article]:
        # Encontrar div.gs_ri (result items)
        # Parse: title, authors, date, citations, link
```

**Challenges:**
- ⚠️ Anti-bot (reCAPTCHA)
- ⚠️ Rate limiting
- ✅ Resolvidos com DrissionPage + fallback

### Semantic Scholar Scraper

**Arquivo:** `src/journals/semantic_scholar.py`

```python
class SemanticScholarScraper(BaseHttpScraper):
    SOURCE = "semantic_scholar"
    BASE_URL = "https://api.semanticscholar.org/graph/v1/paper/search"
    
    def build_url(self, page: int = 1) -> str:
        # API com offset-based pagination
        # Campos: title, authors, abstract, citationCount, etc
        
    def _fetch(self, page: int) -> requests.Response:
        # ✅ COM retry automático para 429!
        # Exponential backoff: 8s, 16s, 32s, 64s, 120s
        # Até 5 tentativas
        
    def parse_results(self, response: requests.Response) -> List[Article]:
        # Parse JSON
        # Extract: title, url, authors, abstract, citations
```

**Features:**
- ✅ 200M+ papers
- ⚠️ 429 Rate limiting (mitigado com retry)
- 🔑 Suporta API Key para melhor limite
- ✅ Sem JavaScript

## 5. Camada de Utilities

### PlaywrightClient

**Arquivo:** `src/tools/playwright_client.py`

```python
class PlaywrightClient:
    """Browser automation com reCAPTCHA handling."""
    
    async def start(self):
        """Iniciar browser com User-Agent aleatório."""
        
    async def fetch(self, url: str) -> BeautifulSoup:
        """Alto nível: navigate → resolve_captcha → return soup."""
        
    async def _resolve_captcha(self):
        """Detectar e resolver reCAPTCHA v2/v3."""
        
    async def fetch_with_fallback(self, url: str) -> BeautifulSoup:
        """Try cloudscraper first, fallback to Playwright."""
```

**Uso:**
```python
client = PlaywrightClient()
soup = await client.fetch("https://...")
```

### Logger

**Arquivo:** `src/logger.py`

```python
def get_logger(name: str) -> logging.Logger:
    """Get logger com formato padrão."""
    # [HH:MM:SS] [LEVEL] module — message
```

### Models

**Arquivo:** `src/models.py`

```python
class Article(BaseModel):
    """Schema padronizado para articles."""
    title: str                    # Normalizado
    link: str
    description: Optional[str]
    date: Optional[str]
    citation: Optional[int]
    authors: Optional[List[str]]
    doi: Optional[str]
    source: Optional[str]
    
    # Validators para normalizar strings
```

### Settings

**Arquivo:** `src/config/settings.py`

```python
class Settings(BaseSettings):
    """Configurações centralizadas."""
    
    HEADLESS: bool = False
    BROWSER_TIMEOUT: int = 60000
    REQUEST_TIMEOUT: int = 10
    DELAY_SECONDS: float = 5.0
    SEMANTIC_SCHOLAR_API_KEY: str = ""
    # ...
    
    class Config:
        env_file = ".env"
        
def get_env() -> Settings:
    return Settings()  # Carrega .env automaticamente
```

## 6. Data Flow

### A. CLI Path

```
Input: python main.py "query" --source arxiv --pages 2

1. Builder Parser
   └─ argparse.ArgumentParser

2. Parse Args
   └─ Namespace(query="query", source=["arxiv"], pages=2, ...)

3. Build Kwargs
   └─ {"query": "query", "sort_by": "relevance", ...}

4. Instantiate
   └─ ArXivScraper(**kwargs)

5. Run Scraping
   ├─ Page 1: build_url(1) → fetch() → parse()
   │  └─ List[Article] → Save to JSONL
   └─ Page 2: build_url(2) → fetch() → parse()
      └─ List[Article] → Save to JSONL

6. Output
   └─ ✅ Run complete—total articles: 20
      File: data/arxiv_query.jsonl
```

### B. Python Direct Path

```
Input: 
  scraper = ArXivScraper(query="query", ...)
  results = scraper.run(pages=2)

1. __init__
   └─ Setup query, year filters, output_file

2. run(pages=2)
   └─ for page in [1, 2]:
      ├─ build_url(page)
      ├─ fetch(url)
      │  ├─ HTTP GET
      │  └─ BeautifulSoup parsing
      ├─ parse_results(soup)
      │  ├─ Extract fields
      │  └─ List[Article]
      ├─ Save to JSONL
      └─ Accumulate

3. Return
   └─ List[Article]
```

## 7. Error Handling

### Hierarchy

```
Exception
├── HTTPError (requests)
│   └─ 429: Rate Limited
│       └─ Retry com backoff experencial
│   └─ 404: Not Found
│       └─ Log warning, skip
│   └─ 5xx: Server Error
│       └─ Retry with delays
├── ParseError
│   └─ Mallformed HTML/JSON
│   └─ Log, continue next item
├── TimeoutError
│   └─ Aumentar timeout, retry
└── Playwright Error
    └─ Fallback para cloudscraper
```

### Exemplo: Semantic Scholar 429

```python
def _fetch(self, page: int) -> requests.Response:
    for attempt in range(5):  # 5 attempts
        response = requests.get(url)
        
        if response.status_code == 429:
            if attempt < 4:
                wait = min(2**attempt * 8, 120)  # 8s, 16s, 32s, 64s
                print(f"Rate limited. Waiting {wait}s...")
                time.sleep(wait)
                continue
            else:
                print("Rate limit exceeded. Need API key.")
                return response
        
        return response
```

## 8. Output Format

### JSONL (JSON Lines)

**Arquivo:** `data/arxiv_machine_learning.jsonl`

```json
{"title": "...", "link": "...", "citation": 100, ...}
{"title": "...", "link": "...", "citation": 95, ...}
```

**Por quê JSONL?**
- ✅ Streaming-friendly (ler linha a linha)
- ✅ Queries grandes (não precisa carregar tudo na memória)
- ✅ Append-able (adicionar resultados sem reescrever)
- ✅ Standard na industria

### Loading

```python
import json

articles = []
with open("data/arxiv_machine_learning.jsonl") as f:
    for line in f:
        articles.append(json.loads(line))
```

## 9. Extensibility

### Adicionar Novo Scraper

```python
# 1. Criar classe
class NovoScraper(BaseScraper):
    SOURCE = "novo"
    BASE_URL = "https://api.novo.com"
    
    def build_url(self, page: int = 1) -> str:
        return f"{self.BASE_URL}/search?q={self.query}&page={page}"
    
    def parse_results(self, soup) -> List[Article]:
        articles = []
        for item in soup.find_all("div", class_="result"):
            articles.append(Article(
                title=item.find("h3").text,
                link=item.find("a")["href"],
                ...
            ))
        return articles

# 2. Registrar no CLI
SCRAPERS["novo"] = NovoScraper

# 3. Pronto!
# python main.py "query" --source novo
```

### Adicionar Novo Filtro

```python
# 1. Adicionar ao parser
gs.add_argument("--novo-filtro", help="...")

# 2. Atualizar _build_kwargs()
if source == "google_scholar":
    return {
        ...
        "novo_filtro": args.novo_filtro,
    }

# 3. Usar no scraper
def build_url(self, page: int = 1) -> str:
    if self.novo_filtro:
        url += f"&novo_filtro={self.novo_filtro}"
```

## 10. Testing

### Unit Tests

```python
# tests/test_arxiv_scraper.py
def test_build_url():
    scraper = ArXivScraper("test", year_from=2020)
    url = scraper.build_url(page=1)
    assert "2020" in url
    assert "test" in url

def test_parse_results():
    # Mock response
    scraper = ArXivScraper("test")
    articles = scraper.parse_results(mock_soup)
    assert len(articles) > 0
    assert all(isinstance(a, Article) for a in articles)
```

### Integration Tests

```python
# journals/teste.ipynb
def test_arxiv_end_to_end():
    scraper = ArXivScraper("machine learning")
    results = scraper.run(pages=1)
    assert len(results) > 0
    # Verify files created
    assert Path("data/arxiv_machine_learning.jsonl").exists()
```

---

**Última Atualização:** Abril 2026
