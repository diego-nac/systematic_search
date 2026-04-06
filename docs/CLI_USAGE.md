# CLI Usage Guide - Systematic Search

O projeto inclui um CLI (Command Line Interface) para fazer buscas em múltiplas fontes acadêmicas.

## 📊 Extracão de DOI

**Todos os scrapers extraem automaticamente DOI dos links dos papers!**

O campo `DOI` aparece no arquivo JSONL gerado:

```json
{
  "title": "Soccer-GraphRAG: A Multimodal Retrieval Performance Prediction Framework",
  "link": "https://link.springer.com/article/10.1007/978-3-031-71382-8_1",
  "description": "This study presents a comprehensive framework...",
  "date": "2025",
  "citation": 5,
  "authors": ["John Doe", "Jane Smith"],
  "doi": "10.1007/978-3-031-71382-8_1",
  "source": "springer"
}
```

Para usar o DOI:
```bash
# Construir link padrão
https://doi.org/10.1007/978-3-031-71382-8_1
```

**Cobertura de DOI por fonte:**
- ✅ Springer (~99%)
- ✅ ScienceDirect (~95%)
- ✅ IEEE Xplore (~90%)
- ✅ Science.org (~98%)
- ⚠️ Google Scholar (~60%)
- ⚠️ arXiv (não usa DOI, usa arXiv IDs)

## Instalação

A aplicação já está configurada. Para usar:

```bash
cd /code/ufc/systematic\ search
python main.py "sua consulta" --source [fonte] --opcoes
```

## Fontes Disponíveis

- **arxiv** (padrão): arXiv.org - Preprints de física, matemática, CS, etc.
  - Extração de DOI: ⚠️ Não aplicável (usa arXiv IDs)
- **google_scholar**: Google Scholar - Índice completo com citações
  - Extração de DOI: ~60% (depende do publisher)
- **semantic_scholar**: Semantic Scholar - Web interface scraping
  - Extração de DOI: ~80%
- **ieee**: IEEE Xplore - Papers de engenharia e computação
  - Extração de DOI: ~90%
- **springer**: Springer Link - Livros e artigos multidisciplinares
  - Extração de DOI: ~99%
- **science**: Science.org - Publicações científicas
  - Extração de DOI: ~98%
- **sciencedirect**: ScienceDirect - Elsevier's academic platform
  - Extração de DOI: ~95%
- **elsevier**: Elsevier - Artigos indexados
  - Extração de DOI: ~95%
- Outras: **capes** (CAPES Qualis - N/A), **scopus**, **web_of_science**

## Exemplos de Uso

### 1. Busca no arXiv (padrão)

```bash
python main.py "machine learning" --pages 2
```

Busca 2 páginas sobre machine learning no arXiv.

### 2. Busca no Google Scholar

```bash
python main.py "graph rag" --source google_scholar --pages 1
```

Busca 1 página sobre "graph rag" no Google Scholar (10 resultados por página).

### 3. Busca em múltiplas fontes

```bash
python main.py "deep learning" --source arxiv google_scholar --pages 1
```

Busca em ambas as fontes.

### 4. Busca em todas as fontes

```bash
python main.py "neural networks" --source all --pages 1
```

### 5. Filtrar por ano

```bash
python main.py "attention mechanism" --source google_scholar --year-from 2020 --year-to 2024
```

### 6. Busca no arXiv com campo específico

```bash
python main.py "reinforcement learning" --search-field ti --pages 2
```

Campos disponíveis:
- `all`: Em qualquer lugar (padrão)
- `ti`: Apenas no título
- `abs`: Apenas no abstract
- `au`: Autor(es)
- `cat`: Categoria

### 7. Sorting

```bash
python main.py "transformers" --sort-by relevance --sort-order descending
```

Para arXiv:
- `relevance` (padrão)
- `lastUpdatedDate`
- `submittedDate`

### 8. Google Scholar - Apenas Reviews

```bash
python main.py "survey machine learning" --source google_scholar --only-reviews
```

### 9. Customizar idioma (Google Scholar)

```bash
python main.py "inteligência artificial" --source google_scholar --language pt
```

Códigos de idioma: `en`, `pt`, `es`, `fr`, `de`, etc.

### 10. Resultados por página

```bash
python main.py "query optimization" --results-per-page 20 --pages 1
```

### 11. IEEE Xplore

```bash
python main.py "neural networks" --source ieee --pages 1
```

Com filtros opcionais:

```bash
# Apenas conferences
python main.py "deep learning" --source ieee --content-type Conferences --year-from 2020 --year-to 2024 --pages 1

# Apenas journals
python main.py "machine vision" --source ieee --content-type Journals --pages 2

# Usar 10 threads paralelos (default: 5)
python main.py "artificial intelligence" --source ieee --max-workers 10 --pages 3
```

Tipos de conteúdo: `Conferences`, `Journals`, `Books`, `Standards`

**IEEE Xplore Specifics**:
- ✅ IEEE-compatible headers (Chrome, Firefox, Safari, Edge)
- ✅ Parallel threading (up to 10 workers, default 5)
- ✅ Modern browser user agents only
- ℹ️ Requires JavaScript rendering (uses Playwright headless browser)

### 12. Springer

```bash
python main.py "artificial intelligence" --source springer --pages 1
```

Com filtros opcionais:

```bash
# Apenas open access
python main.py "quantum computing" --source springer --springer-open-access --pages 1

# Buscar em título
python main.py "graph neural networks" --source springer --search-within "Title" --pages 1
```

### 13. Science.org

```bash
python main.py "renewable energy" --source science --year-from 2020 --year-to 2023 --pages 1
```

### 14. ScienceDirect

```bash
python main.py "climate change" --source sciencedirect --pages 1
```

Apenas open access:

```bash
python main.py "sustainable development" --source sciencedirect --sciencedirect-open-access --pages 1
```

### 15. Elsevier

```bash
python main.py "biotechnology" --source elsevier --pages 1
```

Por subject area:

```bash
# Computer Science
python main.py "machine learning" --source elsevier --subject-area "Computer Science" --pages 1

# Medicine
python main.py "immunotherapy" --source elsevier --subject-area "Medicine" --pages 1

# Apenas open access
python main.py "nanotechnology" --source elsevier --elsevier-open-access --pages 1
```

### 16. Semantic Scholar

```bash
python main.py "retrieval augmented generation" --source semantic_scholar --pages 1
```

Com filtros:

```bash
# Com filtro de open access PDF
python main.py "transformer models" --source semantic_scholar --open-access-pdf --pages 1

# Por campo de estudo
python main.py "protein folding" --source semantic_Scholar --fields-of-study "Biology,Medicine" --pages 1
```

### 17. Buscar usando multiple sources juntos

```bash
python main.py "knowledge graphs" --source arxiv springer ieee --pages 1
```

Busca as 3 primeiras páginas em cada fonte (total de 3 páginas por fonte).

### 18. Buscar em todas as fontes

```bash
python main.py "transfer learning" --source all --pages 1
```

⚠️ **Nota**: Isso leva tempo, pois executa 9+ scrapers sequencialmente.

## Saída

Os resultados são salvos em `data/[source]_[query].jsonl`.

Exemplo para `python main.py "graph rag" --source google_scholar`:
- Arquivo: `data/google_scholar_graph_rag.jsonl`

Cada linha é um JSON com:
```json
{
  "title": "...",
  "link": "https://...",
  "description": "resumo ou snippet",
  "date": "2024",
  "citation": 1765,
  "authors": ["autor1", "autor2"],
  "doi": null,
  "source": "google_scholar"
}
```

## Opções Completas

```bash
python main.py --help
```

## Performance

**Tempo de espera entre páginas**: 2 segundos (configurável em settings)

**Rate limiting automático**: O sistema respeita os limites de requisição de cada fonte.

## Troubleshooting

### Google Scholar retorna "Carregando..."

O reCAPTCHA está ativo. O sistema tentará resolver automaticamente usando:
1. DrissionPage (melhor evasão de bot)
2. Playwright com playwright-recaptcha
3. Cloudscraper como fallback

em segundos e tente novamente.

### API retorna 429 (Too Many Requests)

Espere alguns minutos e tente novamente. Use um tempo maior com `DELAY_SECONDS` em settings.

### Nenhum resultado encontrado

Verifique:
- A ortografia da sua consulta
- Se a fonte opera na região/linguagem esperada
- Se há firewall/proxy bloqueando requisições

## Integração com Jupyter

Você também pode usar o scraper diretamente em notebooks Python:

```python
from src.journals.google_scholar import GoogleScholarScraper
import asyncio

scraper = GoogleScholarScraper(
    query="graph rag",
    year_from=2020,
    sort_by="relevance"
)

results = asyncio.run(scraper.run(pages=2))
for article in results:
    print(f"{article.title} - {article.citation} citações")
```

## Configuração Avançada

Edite `src/config/settings.py` para customizar:
- `HEADLESS`: True para modo headless (recomendado)
- `TIMEOUT`: Timeout para navegação (ms)
- `DELAY_SECONDS`: Espera entre páginas
- `USER_AGENT`: User agent string
- `PAGE_SIZE`: Resultados por página
