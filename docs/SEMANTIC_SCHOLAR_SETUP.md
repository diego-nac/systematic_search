# Semantic Scholar - Web Scraping Setup

## O Que Mudou

Anterior:  ❌ REST API (`https://api.semanticscholar.org/`) — rate limiting agressivo  
Atual:    ✅ Web Scraping — interface web (`https://www.semanticscholar.org/search`) — sem rate limiting

## Como Funciona

O scraper agora acessa diretamente a **interface web** do Semantic Scholar usando Playwright:

1. **Build URL**: Constrói query com parâmetros de filtro
   ```
   https://www.semanticscholar.org/search?q=RAG&year[0]=2021&year[1]=2026&sort=relevance
   ```

2. **Fetch & Render**: Playwright carrega a página e aguarda JavaScript renderizar
   
3. **Parse HTML**: BeautifulSoup extrai títulos, autores, anos, citações

4. **Retorna Articles**: Lista de artigos em modelo estruturado

## Vantagens

✅ **Sem API Key Necessária** — Funciona sem autenticação  
✅ **Sem Rate Limiting** — Scraping da interface web é sempre disponível  
✅ **Mais Dados** — Acesso aos mesmos dados da interface pública  
✅ **Simples** — Sem burocracia de requisição de API key  

## Desvantagens

⚠️  **HTML Parsing Frágil** — Mudanças no layout quebram o scraper  
⚠️  **JavaScript Required** — Precisa de Playwright/browser headless  
⚠️  **Mais Lento** — Carregar página renderizada é mais lento que API  
⚠️  **Rate Limit Indireto** — Website pode bloquear IPs em scraping agressivo  

## Dependências Necessárias

```
playwright >= 1.50.0
beautifulsoup4 >= 4.x
```

Ambas já incluídas no `pyproject.toml`:

```toml
[project]
dependencies = [
    "playwright>=1.50.0",
    "beautifulsoup4>=4.x",
    # ... outros packages
]
```

## Exemplo de Uso

### Via CLI

```bash
# Buscar "graph RAG" de 2021 a 2026
python -m src.cli run semantic_scholar "graph RAG" --year-from 2021 --year-to 2026 --pages 2
```

### Via Python

```python
import asyncio
from src.journals.semantic_scholar import SemanticScholarScraper

async def main():
    scraper = SemanticScholarScraper(
        query="graph RAG",
        year_from=2021,
        year_to=2026,
        sort_by="relevance"
    )
    
    articles = await scraper.run(pages=2)
    
    for article in articles:
        print(f"✓ {article.title}")
        print(f"  Link: {article.link}")
        print(f"  Citações: {article.citation}")
        print()

asyncio.run(main())
```

## Parâmetros de Busca

| Parâmetro | Tipo | Padrão | Descrição |
|-----------|------|--------|-----------|
| `query` | str | Obrigatório | Termos de busca |
| `year_from` | int | None | Ano mínimo |
| `year_to` | int | None | Ano máximo |
| `sort_by` | str | "relevance" | Ordenação: relevance, newest, most-influenced |
| `fields_of_study` | str | "" | Campo: "Computer Science", "Biology", etc |
| `open_access_pdf` | bool | False | Apenas papers com PDF aberto |
| `results_per_page` | int | 10 | Resultados por página |

## Seletores CSS Utilizados

O parser tenta múltiplos seletores para robustez:

```python
# Tentativa 1
result_items = soup.find_all("div", {"class": re.compile(r".*paper.*item.*")})

# Tentativa 2 (fallback)
result_items = soup.find_all("article", {"class": re.compile(r".*paper.*")})

# Tentativa 3 (fallback)
result_items = soup.find_all("div", {"class": re.compile(r".*result.*")})
```

## Troubleshooting

### "Found 0 result items"

A estrutura HTML do website mudou. Passos para corrigir:

1. Abra `https://www.semanticscholar.org/search?q=test` no navegador
2. Inspecione elemento (`F12` → Elements)
3. Procure por `<div>` ou `<article>` contendo resultados
4. Atualize `RESULTS_SELECTOR` em `semantic_scholar.py`:
   ```python
   RESULTS_SELECTOR = "div.novo-seletor"  # Novo seletor
   ```
5. Atualize seletores em `parse_results()`:
   ```python
   result_items = soup.find_all("div", {"class": "novo-seletor"})
   ```

### Playwright não instalado

```bash
pip install playwright
playwright install chromium
```

### Timeout durante scraping

Aumentar timeout em `src/config/settings.py`:

```python
BROWSER_TIMEOUT: int = 30000  # ms
REQUEST_TIMEOUT: int = 30  # segundos
```

## Histórico

| Data | Mudança | Status |
|------|---------|--------|
| v1.0 | REST API com exponential backoff | ❌ Descontinuado |
| v2.0 | Web scraping com Playwright | ✅ Atual |

## Testar Configuração

```bash
## Monitoramento & Logging

Logs mostram status:

```
[INFO] [semantic_scholar] Scraping page 1 — https://www.semanticscholar.org/search?q=RAG&...
[DEBUG] [semantic_scholar] Found 10 result items
[DEBUG] [semantic_scholar] Parsed: Graph Retrieval-Augmented Generation: A Survey...
[DEBUG] [semantic_Scholar] Parsed: Retrieval-Augmented Generation for Knowledge-Intensive...
[INFO] [semantic_scholar] Page 1 — 10 articles parsed
[DEBUG] [semantic_scholar] Saved 10 articles to data/semantic_scholar_rag.jsonl
```

## FAQ

**P: Website mudou de estrutura HTML?**  
R: Execute os passos no "Troubleshooting" para atualizar seletores CSS.

**P: Playwright não está funcionando?**  
R: Execute `playwright install chromium` após pip install.

**P: Preciso de API key agora?**  
R: Não! Web scraping não requer API key.

**P: Qual é mais rápido: API ou web scraping?**  
R: API é mais rápido (JSON vs HTML), mas web scraping é mais confiável (sem rate limits).

---

**Última Atualização**: 2026-04-05  
**Status**: Funcional - Web scraping sem rate limiting

