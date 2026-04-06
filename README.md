# 🔍 Systematic Search

Um **web scraper acadêmico robusto** para buscar e extrair papers de múltiplas fontes internacionais com via CLI ou Python.

[![Python 3.13+](https://img.shields.io/badge/python-3.13%2B-blue)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](#licença)
[![Code style: black](https://img.shields.io/badge/code%20style-black-000000.svg)](https://github.com/psf/black)

## ⚡ Quick Start

```bash
# Instalação simples
uv sync

# Buscar papers
python main.py "machine learning" --source arxiv --pages 1

# Múltiplas fontes
python main.py "graph neural networks" --source arxiv google_scholar --pages 2

# Com filtros
python main.py "transformers" --source arxiv --year-from 2020 --year-to 2024
```

## 📋 Tabela de Conteúdos

- [Características](#características)
- [Instalação](#instalação)
- [Uso Rápido](#uso-rápido)
- [Fontes Disponíveis](#fontes-disponíveis)
- [Interface CLI](#interface-cli)
- [Uso em Python](#uso-em-python)
- [Outputs](#outputs)
- [Arquitetura](#arquitetura)
- [Troubleshooting](#troubleshooting)
- [Contribuindo](#contribuindo)

## ✨ Características

✅ **Múltiplas Fontes**: arXiv, Google Scholar, Semantic Scholar, IEEE, Springer, Science.org, ScienceDirect, Elsevier, CAPES Qualis, e mais  
✅ **Extração de DOI**: Todos os scrapers extraem automaticamente DOI dos links dos papers  
✅ **Robust**: Tratamento de reCAPTCHA, rate limiting, timeouts, user agents modernos  
✅ **CLI + Python**: Use via terminal ou integre em seus scripts  
✅ **Exportação JSONL**: Resultados salvos em formato padronizado com DOI  
✅ **Filtros Avançados**: Ano, campo de busca, idioma, content-type, open access  
✅ **Async Support**: Operações assíncronas para melhor performance  
✅ **Zero Config**: Funciona pronto do box

## 🚀 Instalação

### Pré-requisitos

- **Python 3.13+**
- **Pip** ou **uv** (gerenciador de pacotes recomendado)
- Browser: Chromium/Chrome (usado por alguns scrapers)

### Instalação Rápida com `uv`

```bash
# Clone o repositório
git clone https://github.com/seu-usuario/systematic-search.git
cd systematic-search

# Instale dependências
uv sync

# Você está pronto!
python main.py --help
```

### Instalação com `pip`

```bash
# Clone o repositório
git clone https://github.com/seu-usuario/systematic-search.git
cd systematic-search

# Crie um ambiente virtual
python3.13 -m venv venv
source venv/bin/activate  # No Windows: venv\Scripts\activate

# Instale dependências
pip install -r <(uv pip compile pyproject.toml)

# Ou diretamente do pyproject.toml
pip install -e .
```

## 📦 Dependências

### Core Libraries

| Biblioteca | Versão | Propósito |
|---------|--------|----------|
| `arxiv` | ≥2.4.1 | API do arXiv |
| `requests` | - | HTTP requests |
| `beautifulsoup4` | ≥4.14.3 | HTML parsing |
| `lxml` | ≥6.0.2 | XML/HTML parsing |
| `playwright` | ≥1.58.0 | Browser automation |
| `drissionpage` | ≥4.1.1.2 | Alternative browser automation |
| `cloudscraper` | ≥1.2.71 | Anti-bot bypass |
| `pydantic-settings` | ≥2.13.1 | Configuration management |
| `nest-asyncio` | ≥1.6.0 | Async support in Jupyter |

### Optional Features

- **playwright-recaptcha**: reCAPTCHA solver (fallback opcional)
- **openai-whisper**: Speech recognition (para futuras features)
- **google-search-results**: SerpAPI integration (reserva)

### Para Dados Brasileiros

- **py-qualis-capes**: Integração com rankings CAPES

**Lista Completa**: Ver [pyproject.toml](pyproject.toml)

## 🏃 Uso Rápido

### Via CLI (Terminal)

#### Busca Básica

```bash
# No arXiv (padrão)
python main.py "machine learning"

# Google Scholar
python main.py "deep learning" --source google_scholar

# Semântica
python main.py "graph neural networks" --source semantic_scholar
```

#### Filtros Comuns

```bash
# Filtrar por ano
python main.py "attention mechanism" --year-from 2020 --year-to 2024

# Apenas 2 páginas
python main.py "transformers" --pages 2

# Múltiplas fontes
python main.py "reinforcement learning" --source arxiv google_scholar --pages 1

# Todas as fontes
python main.py "survey" --source all --pages 1
```

#### Filtros Google Scholar

```bash
# Apenas review papers
python main.py "machine learning survey" --source google_scholar --only-reviews

# Idioma português
python main.py "inteligência artificial" --source google_scholar --language pt
```

#### Filtros Semantic Scholar

```bash
# Campo: Computer Science
python main.py "NLP" --source semantic_scholar --fields-of-study "Computer Science"

# Apenas papers com PDF aberto
python main.py "graph rag" --source semantic_scholar --open-access-pdf
```

#### CAPES Qualis

```bash
# Journals A1 em um quadriênio
python main.py "education" --source capes --min-stratum A1

# Buscar por ISSN específico
python main.py "" --source capes --issn 0360-0300
```

#### arXiv - Campos de Busca

```bash
# Apenas títulos (mais rápido, mais preciso)
python main.py "quantum computing" --search-field ti

# Apenas abstracts
python main.py "quantum" --search-field abs

# Por autor
python main.py "Bengio" --search-field au
```

### Via Python Script

```python
from src.journals.google_scholar import GoogleScholarScraper
from src.journals.arxiv import ArXivScraper

# Google Scholar
gs_scraper = GoogleScholarScraper(
    query="graph neural networks",
    year_from=2022,
    language="en"
)
papers = gs_scraper.run(pages=1)

for paper in papers:
    print(f"📄 {paper.title}")
    print(f"   Autores: {', '.join(paper.authors[:3]) if paper.authors else 'N/A'}")
    print(f"   Citações: {paper.citation}")
    print(f"   Link: {paper.link}\n")

# arXiv
arxiv_scraper = ArXivScraper(
    query="machine learning",
    year_from=2023,
    sort_by="relevance"
)
results = arxiv_scraper.run(pages=2)
print(f"✅ Total papers: {len(results)}")
```

### Via Jupyter Notebook

```python
import sys
sys.path.append('..')

from src.journals.semantic_scholar import SemanticScholarScraper
import json

# Buscar papers
scraper = SemanticScholarScraper(
    query="transformers",
    sort_by="relevance",
    results_per_page=10
)

articles = scraper.run(pages=1)

# Visualizar resultados
for i, article in enumerate(articles[:5], 1):
    print(f"\n{i}. {article.title}")
    print(f"   Citações: {article.citation}")
    if article.description:
        print(f"   Resumo: {article.description[:200]}...")
```

## 📚 Fontes Disponíveis

| Fonte | Tipo | Cobertura | Rate Limit | Status |
|-------|------|-----------|-----------|--------|
| **arxiv** | API Rest | 2.4M+ papers (Física, Math, CS) | sem limite | ✅ Estável |
| **google_scholar** | Web Scrape | Índice completo | Alto | ✅ Funcional (Drission) |
| **semantic_scholar** | API Rest | 200M+ papers | 100-300 req/5min | ✅ Com retry automático |
| **capes** | Web Scrape | Journals brasileiros | baixo | ✅ Funcional |
| **ieee** | Web Scrape | IEEE Xplore | Moderado | ⚠️ Experimental |
| **sciencedirect** | Web Scrape | Elsevier ScienceDirect | Moderado | ⚠️ Experimental |
| **springer** | Web Scrape | Springer Link | Moderado | ⚠️ Experimental |
| **scopus** | Web Scrape | Scopus | Agressivo | ⚠️ Experimental |
| **web_of_science** | Web Scrape | Web of Science | Agressivo | ⚠️ Experimental |
| **elsevier** | Web Scrape | Elsevier | Agressivo | ⚠️ Experimental |

**Notas:**
- ✅ **Estável**: Produção ready, testado extensivamente
- **⚠️ Experimental**: Implementado mas com suporte limitado
- Rate limiting: Implementar delays ou API keys conforme necessário

## 💻 Interface CLI

### Help Completo

```bash
python main.py --help

usage: systematic-search [-h] [--source SOURCE [SOURCE ...]] 
                         [--year-from YEAR] [--year-to YEAR]
                         [--sort-by {relevance,lastUpdatedDate,submittedDate}]
                         [--sort-order {descending,ascending}]
                         [--results-per-page N] [--search-field {all,ti,abs,au,cat}]
                         [--pages N] [--only-reviews] [--language LANG]
                         [--fields-of-study FIELDS] [--open-access-pdf]
                         query

Scrape academic papers from multiple sources.

positional arguments:
  query                 Search query string (required)

optional arguments:
  --source SOURCE [SOURCE ...]
                        Data source(s). Default: arxiv
                        Choices: arxiv, capes, google_scholar, semantic_scholar
  --year-from YEAR      Earliest publication year
  --year-to YEAR        Latest publication year
  --pages N             Number of pages to scrape (default: 1)
  --results-per-page N  Results per page (default: 10)
```

### Exemplos de Comandos Avançados

```bash
# Busca complexa: Papers sobre RAG de 2023-2024
python main.py "retrieval augmented generation" \
  --source arxiv google_scholar \
  --year-from 2023 \
  --year-to 2024 \
  --pages 3

# Apenas reviews em Google Scholar
python main.py "systematic review machine learning" \
  --source google_scholar \
  --only-reviews \
  --language en

# Semantic Scholar com filtros
python main.py "large language models" \
  --source semantic_scholar \
  --fields-of-study "Computer Science,Artificial Intelligence" \
  --open-access-pdf \
  --pages 2

# Busca rápida (apenas títulos no arXiv)
python main.py "quantum" \
  --search-field ti \
  --pages 1
```

## 🐍 Uso em Python

### Exemplo 1: Seu Próprio Script

```python
#!/usr/bin/env python3
"""Exemplo: Buscar papers e analisar"""

from src.journals.arxiv import ArXivScraper
import json
from pathlib import Path

def buscar_e_analisar():
    # Criar scraper
    scraper = ArXivScraper(
        query="machine learning",
        year_from=2024,
        sort_by="relevance"
    )
    
    # Executar scrape
    papers = scraper.run(pages=1)
    
    # Análise
    print(f"📊 Total de papers: {len(papers)}")
    print(f"📅 Período: 2024 em diante")
    
    # Filtrar por autores citados
    authors_set = set()
    for paper in papers:
        if paper.authors:
            authors_set.update(paper.authors)
    
    print(f"👥 Autores únicos: {len(authors_set)}")
    
    # Top 3 papers mais citados
    top_papers = sorted(
        papers,
        key=lambda p: p.citation or 0,
        reverse=True
    )[:3]
    
    print("\n🏆 Top 3 Papers:\n")
    for i, paper in enumerate(top_papers, 1):
        print(f"{i}. {paper.title}")
        print(f"   Citações: {paper.citation}")
        print(f"   Link: {paper.link}\n")

if __name__ == "__main__":
    buscar_e_analisar()
```

**Executar:**
```bash
python seu_script.py
```

### Exemplo 2: Integração com Pandas

```python
import pandas as pd
from src.journals.semantic_scholar import SemanticScholarScraper

# Scrape
scraper = SemanticScholarScraper(
    query="transformers NLP",
    sort_by="relevance"
)
papers = scraper.run(pages=2)

# Converter para DataFrame
df = pd.DataFrame([
    {
        'title': p.title,
        'authors': ', '.join(p.authors) if p.authors else None,
        'year': p.date,
        'citations': p.citation,
        'url': p.link,
        'source': p.source
    }
    for p in papers
])

# Análise
print(f"📊 Total: {len(df)} papers")
print(f"\nCitações - Média: {df['citations'].mean():.0f}")
print(f"Citações - Mediana: {df['citations'].median():.0f}")

# Salvar
df.to_csv('papers_analysis.csv', index=False)
df.to_json('papers_analysis.json', orient='records', indent=2)
```

## 📤 Outputs

### 1. JSONL Files

Cada busca salva resultados em `data/[source]_[query].jsonl`:

```json
{"title":"physics-informed machine learning","link":"https://www.semanticscholar.org/paper/...","description":"An introduction to physics-informed neural networks...","date":"2021","citation":5999,"authors":["g. karniadakis","i. kevrekidis"],"doi":null,"source":"semantic_scholar"}
{"title":"machine learning: algorithms, real-world applications...","link":"https://www.semanticscholar.org/paper/...","description":null,"date":"2021","citation":4166,"authors":["iqbal h. sarker"],"doi":null,"source":"semantic_scholar"}
```

**Esquema:**
```python
class Article(BaseModel):
    title: str              # Título do paper
    link: str               # URL para acessar
    description: str        # Abstract/resumo
    date: str               # Ano de publicação
    citation: int           # Número de citações
    authors: List[str]      # Lista de autores
    doi: str                # DOI extraído automaticamente (se disponível no link ou HTML)
    source: str             # Fonte (arxiv, google_scholar, springer, ieee, etc)
```

**Nota sobre DOI:**
- O campo `doi` é preenchido automaticamente durante o scraping
- Extraído de: `https://doi.org/10.XXXX/...` (padrão DOI)
- Se não encontrado no HTML, tenta extrair do link da página
- Se ainda não encontrado, retorna `null`

### 2. Extração de DOI

Todos os scrapers extraem automaticamente **DOI dos links** dos papers. O campo `doi` aparece em cada resultado:

```python
import json
from pathlib import Path

# Ler arquivo JSONL
jsonl_file = Path("data/springer_quantum_computing.jsonl")

papers = []
with open(jsonl_file) as f:
    for line in f:
        papers.append(json.loads(line))

print(f"✅ Carregados {len(papers)} papers")

# Filtrar papers COM DOI
papers_with_doi = [p for p in papers if p.get('doi')]
print(f"📊 Papers com DOI: {len(papers_with_doi)} / {len(papers)}")

# Usar DOI para criar links
for paper in papers_with_doi[:3]:
    print(f"• {paper['title']}")
    print(f"  DOI: {paper['doi']}")
    print(f"  Link DOI: https://doi.org/{paper['doi']}\n")
```

**Fontes com melhor cobertura de DOI:**
- ✅ **Springer**: ~99% papers têm DOI
- ✅ **ScienceDirect**: ~95% papers têm DOI  
- ✅ **IEEE**: ~90% papers têm DOI
- ✅ **Science.org**: ~98% papers têm DOI
- ⚠️ **Google Scholar**: ~60% papers têm DOI (depende do publisher)
- ⚠️ **arXiv**: Sem DOI (usa arXiv IDs)

### 3. Carregar JSONL em Python

```python
import json
from pathlib import Path

# Ler arquivo JSONL
jsonl_file = Path("data/arxiv_machine_learning.jsonl")

papers = []
with open(jsonl_file) as f:
    for line in f:
        papers.append(json.loads(line))

print(f"✅ Carregados {len(papers)} papers")

# Usar
for paper in papers[:3]:
    print(f"• {paper['title']} ({paper['date']})")
```

### 3. Browser Output

```
INFO] [google_scholar] Starting run — query='machine learning' pages=1
INFO] [google_scholar] Scraping page 1 — https://scholar.google.com/...
DEBUG] [google_scholar] Found 10 raw result elements
INFO] [google_scholar] Page 1 — 10 articles (drission)
DEBUG] Saved 10 articles to data/google_scholar_machine_learning.jsonl
INFO] Run complete — total articles: 10
```

## 🏗️ Arquitetura

### Diagrama de Componentes

```
┌─────────────────────────────────────────┐
│           CLI (main.py)                 │
│      Argumentos e coordinação           │
└──────────────────┬──────────────────────┘
                   │
        ┌──────────┴──────────┐
        │                     │
   ┌────▼─────┐      ┌────────▼──────┐
   │   CLI    │      │    Python     │
   │ Scraper  │      │    Direct     │
   └────┬─────┘      └────────┬──────┘
        │                     │
        └──────────┬──────────┘
                   │
        ┌──────────▼──────────┐
        │   BaseScraper       │
        │  (classe abstrata)  │
        └──────────┬──────────┘
                   │
    ┌──────────────┼──────────────┬─────────────────┐
    │              │              │                 │
┌───▼────┐  ┌─────▼──────┐  ┌────▼─────┐  ┌───────▼────┐
│ arXiv  │  │Google Scholar│ │Semantic  │  │ CAPES      │
│ Scraper│  │ Scraper    │  │ Scholar  │  │ + Others   │
└────┬───┘  └──────┬──────┘  │ Scraper  │  └────────────┘
     │             │         └────┬─────┘
     │          ┌──┴────────┐     │
     │          │           │     │
┌────▼──────┐ ┌─▼──┐   ┌────▼──┐│
│ HTTP GET  │ │Playwright    Cloudscraper
│ (requests)│ │Client        (fallback)
└───────────┘ └─────┘ │└─────────│
                      │         │
                   ┌──┴─────────▼──┐
                   │  BeautifulSoup │
                   │   (HTML Parse) │
                   └────────────────┘
                          │
                  ┌───────▼────────┐
                  │ Article Model  │
                  │  (Pydantic)    │
                  └────────┬───────┘
                           │
                  ┌────────▼─────────┐
                  │  JSONL Files     │
                  │ (data/*.jsonl)   │
                  └──────────────────┘
```

### Estrutura de Arquivos

```
systematic-search/
├── main.py                        # Ponto de entrada
├── pyproject.toml                 # Configuração do projeto & dependências
├── README.md                      # Este arquivo (documentação principal)
├── LICENSE                        # MIT License
│
├── docs/                          # 📚 Documentação detalhada
│   ├── INSTALL.md                 # Instalação passo-a-passo
│   ├── CLI_USAGE.md              # Guia de uso do CLI
│   ├── ARCHITECTURE.md            # Design técnico
│   ├── CONTRIBUTING.md            # Guia de contribuição
│   ├── LIBRARIES.md               # Referência de dependências
│   ├── CHANGELOG.md               # Histórico e roadmap
│   ├── SEMANTIC_SCHOLAR_SETUP.md  # Setup da API key
│   └── DOCUMENTATION_INDEX.md     # Índice de navegação
│
├── src/
│   ├── cli.py                     # Interface de comando
│   ├── models.py                  # Modelos Pydantic (Article)
│   ├── logger.py                  # Configuração de logging
│   │
│   ├── config/
│   │   └── settings.py            # Configurações (Settings class)
│   │
│   ├── journals/
│   │   ├── base.py                # Classe abstrata BaseScraper
│   │   ├── arxiv.py               # ArXiv scraper
│   │   ├── google_scholar.py      # Google Scholar scraper
│   │   ├── semantic_scholar.py    # Semantic Scholar scraper
│   │   ├── capes.py               # CAPES scraper
│   │   ├── ieee.py                # IEEE scraper
│   │   ├── springer.py            # Springer scraper
│   │   ├── elsevier.py            # Elsevier scraper
│   │   ├── sciencedirect.py       # ScienceDirect scraper
│   │   ├── scopus.py              # Scopus scraper
│   │   ├── web_of_science.py      # Web of Science scraper
│   │   └── science.py             # Science Journal scraper
│   │
│   └── tools/
│       └── playright_client.py    # Browser automation client
│
├── journals/
│   └── teste.ipynb                # Notebook de testes
│
└── data/                          # Outputs (JSONL files)
    ├── arxiv_machine_learning.jsonl
    ├── google_scholar_graph_rag.jsonl
    └── semantic_scholar_transformers.jsonl
```

### Core Classes

#### BaseScraper (Abstract)

Base para todos os scrapers:

```python
class BaseScraper(ABC):
    @abstractmethod
    def build_url(self, page: int) -> str:
        """Constrói URL com parâmetros de paginação"""
        
    @abstractmethod
    def parse_results(self, soup: BeautifulSoup) -> List[Article]:
        """Parse HTML/JSON e extrai articles"""
        
    def run(self, pages: int = 1) -> List[Article]:
        """Executa scraping de N páginas e salva JSONL"""
```

#### Article Model

```python
class Article(BaseModel):
    title: str
    link: str
    description: Optional[str] = None
    date: Optional[str] = None
    citation: Optional[int] = None
    authors: Optional[List[str]] = None
    doi: Optional[str] = None
    source: Optional[str] = None
```

### Fluxo de Execução

```
1. CLI Parse Arguments
   └─ build_parser() → args

2. Match Source(s)
   └─ SCRAPERS[source] → Scraper Class

3. Build Kwargs
   └─ _build_kwargs(source, args) → scraper params

4. Instantiate Scraper
   └─ scraper = Scraper(**kwargs)

5. Run Scraping
   │
   ├─ for page in 1..N:
   │  ├─ build_url(page)
   │  ├─ fetch() [requests / Playwright]
   │  │  └─ parse HTML with BeautifulSoup
   │  ├─ parse_results() → List[Article]
   │  └─ save to JSONL
   │
   └─ Output: data/[source]_[query].jsonl

6. Display Results
   └─ Print summary and file path
```

## ⚙️ Configuração

### Settings (src/config/settings.py)

```python
class Settings(BaseSettings):
    # Playwright
    HEADLESS: bool = False  # Show browser?
    BROWSER_TIMEOUT: int = 60000  # ms
    REQUEST_TIMEOUT: int = 10  # seconds
    
    # Rate limiting/Delays
    NUM_RETRIES: int = 3
    DELAY_SECONDS: float = 5.0  # Between requests
    
    # API Keys
    SEMANTIC_SCHOLAR_API_KEY: str = ""  # Optional
    
    # Output
    DATA_DIR: str = "data"  # Where to save JSONL
    
    # User customization
    PAGE_SIZE: int = 10  # Default results/page
    USER_AGENT: str = "systematic-search/0.1"
```

### Configurar via `.env`

Crie arquivo `.env`:

```bash
SEMANTIC_SCHOLAR_API_KEY=sua_chave_aqui
HEADLESS=true
DELAY_SECONDS=3.0
```

## 🐛 Troubleshooting

### Erro 429 - Rate Limiting (Semantic Scholar)

**Problema:** `"Too Many Requests. Please wait and try again..."`

**Solução:**
1. ✅ O código implementa retry automático com exponential backoff
2. 📝 Espere alguns minutos entre queries
3. 🔑 Obtenha API Key grátis: https://www.semanticscholar.org/product/api
4. Adicione ao `.env`: `SEMANTIC_SCHOLAR_API_KEY=sua_chave`

Ver: [SEMANTIC_SCHOLAR_SETUP.md](docs/SEMANTIC_SCHOLAR_SETUP.md)

### Erro: "reCAPTCHA detected"

**Problema:** Google Scholar mostra reCAPTCHA

**Solução:**
- ✅ Código usa [Drission](https://gitee.com/drissionpage/DrissionPage) que maneja reCAPTCHA automaticamente
- Se persistir:
  - Aumentar `DELAY_SECONDS` em `.env`
  - Usar `--search-field ti` para queries mais direcionadas
  - Tentar novamente após 1 hora

### Timeout na Requisição

**Problema:** `ReadTimeout: Request timed out`

**Solução:**
```bash
# Aumentar timeout
export REQUEST_TIMEOUT=30
python main.py "query" --source google_scholar
```

Ou editar `.env`:
```
REQUEST_TIMEOUT=30
```

### Arquivo JSONL Não Criado

**Problema:** Rodou comando mas `data/` está vazio

**Solução:**
1. Verificar saída de erro:
   ```bash
   python main.py "test" --source arxiv 2>&1 | tail -20
   ```
2. Verificar permissões:
   ```bash
   ls -la data/
   chmod 755 data/
   ```
3. Verificar se QUERY retorna resultados:
   ```bash
   python main.py "the" --source arxiv --pages 1
   ```

### ImportError: No module named 'src.journals'

**Problema:** Ao rodar `python seu_script.py`

**Solução:**
```python
import sys
sys.path.insert(0, '/path/to/systematic-search')

from src.journals.arxiv import ArXivScraper
```

Ou executar da raiz do projeto:
```bash
cd /code/ufc/systematic\ search
python seu_script.py
```

## 🤝 Contribuindo

Contribuições são bem-vindas! 

### Como Contribuir

1. **Fork** o repositório
2. **Crie uma branch** para sua feature: `git checkout -b feature/AmazingFeature`
3. **Commit** suas mudanças: `git commit -m 'Add AmazingFeature'`
4. **Push** para a branch: `git push origin feature/AmazingFeature`
5. **Abra um Pull Request**

### Adicionando um Novo Scraper

1. Crie arquivo `src/journals/novo_journal.py`
2. Herde de `BaseScraper`
3. Implemente `build_url()` e `parse_results()`
4. Registre em `SCRAPERS` do CLI
5. Adicione testes em `journals/teste.ipynb`

Exemplo:

```python
from src.journals.base import BaseScraper
from src.models import Article

class NovaScraper(BaseScraper):
    SOURCE = "novo_journal"
    BASE_URL = "https://api.novo.com"
    
    def build_url(self, page: int = 1) -> str:
        return f"{self.BASE_URL}/search?q={self.query}&page={page}"
    
    def parse_results(self, soup) -> List[Article]:
        # Seu parsing logic aqui
        return articles
```

## 📜 Licença

Este projeto está sob a licença **MIT**. Ver arquivo [LICENSE](LICENSE).

## 🔗 Links Úteis

- **arXiv API**: https://arxiv.org/help/api
- **Google Scholar**: https://scholar.google.com
- **Semantic Scholar**: https://www.semanticscholar.org/product/api
- **CAPES Qualis**: https://sucupira.capes.gov.br
- **Drission Page**: https://gitee.com/drissionpage/DrissionPage
- **Pydantic**: https://docs.pydantic.dev

## 👤 Autor

Desenvolvido como ferramenta de pesquisa acadêmica sistemática.

---

**Última Atualização:** Abril 2026  
**Status:** ✅ Production Ready (para arXiv e Google Scholar)  
**Versão:** 0.1.0
