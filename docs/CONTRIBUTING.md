# 🤝 Contributing to Systematic Search

Obrigado por querer contribuir! Este guia o ajudará a começar.

## 📋 Código de Conduta

Esperamos que todos os contribuintes mantenham uma comunidade respeitosa e inclusiva. Veja [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md).

## 🎯 Tipos de Contribuição

### 🐛 Reportar Bugs

Encontrou um problema? [Abra uma Issue](https://github.com/seu-usuario/systematic-search/issues/new?template=bug_report.yml).

**Inclua:**
- Versão do Python (`python --version`)
- Comando executado
- Erro completo (stacktrace)
- SO (Linux, macOS, Windows)
- Passos para reproduzir

**Exemplo:**
```
## Bug Description
Google Scholar retorna 0 artigos quando --only-reviews está habilitado

## Steps to Reproduce
1. Execute: `python main.py "survey" --source google_scholar --only-reviews`
2. Espera 20 segundos
3. Verifica data/* — arquivo vazio

## Expected
Deve retornar artigos de review

## System Info
- Python 3.13.0
- Linux Ubuntu 22.04
```

### ✨ Solicitar Features

Quer uma nova funcionalidade? [Abra uma Discussion](https://github.com/seu-usuario/systematic-search/discussions/new?category=ideas).

**Descreva:**
- O problema que resolve
- Casos de uso
- Exemplos de uso esperado

### 📝 Melhorias de Documentação

Documentação clara é crucial!

**Ajude:**
- Corrigindo typos
- Adicionando exemplos
- Clarificando instruções
- Traduzindo (pt-BR/en)

### 🔧 Implementar Código

Quer contribuir com programação? Ótimo!

**Boas áreas:**
- Novos scrapers
- Melhorias de performance
- Tratamento de erros
- Testes
- Refatoração

## 🚀 Guia de Contribuição (Passo a Passo)

### 1. Setup Local

```bash
# Fork no GitHub (clique em "Fork")
# Clone seu fork
git clone https://github.com/seu-usuario/systematic-search.git
cd systematic-search

# Adicione upstream para sincronizar
git remote add upstream https://github.com/original-usuario/systematic-search.git

# Instale dependências dev
uv sync --dev
```

### 2. Crie uma Branch

```bash
# Atualize main
git checkout main
git pull upstream main

# Crie feature branch
git checkout -b feature/sua-feature
# ou
git checkout -b fix/seu-bug
```

**Nome da branch:**
- `feature/nova-funcionalidade`
- `fix/numero-do-issue` 
- `docs/melhorias`
- `test/cobertura`

### 3. Desenvolva

Edite arquivos conforme necessário.

**Guias:**
- [ARCHITECTURE.md](ARCHITECTURE.md) — Entenda o design
- [src/journals/base.py](src/journals/base.py) — Como estender scrapers

### 4. Teste Localmente

```bash
# Teste seu código
python main.py "test query" --source [sua-fonte]

# Ou em Python
from src.journals.seu_scraper import SeuScraper
scraper = SeuScraper(query="test")
results = scraper.run(pages=1)
```

### 5. Commit

```bash
# Verifique mudanças
git status
git diff

# Commit com mensagem clara
git add .
git commit -m "feat: adicionar novo scraper IEEE"
```

**Mensagens de Commit:**

Siga [Conventional Commits](https://www.conventionalcommits.org/):

```
feat: adicionar suporte a IEEE Xplore
^--^  ^-----^
|     |
|     `-- Descrição em português/English
|
`------ Tipo: feat, fix, docs, style, refactor, test, perf, chore
```

**Exemplos:**
```
feat: adicionar API key support para Semantic Scholar
fix: resolver rate limit 429 em buscas populares
docs: atualizar README com exemplos
test: adicionar testes para ArXiv scraper
refactor: simplificar parse_results em BaseScraper
```

### 6. Push

```bash
git push origin feature/sua-feature
```

### 7. Pull Request

1. Vá para seu fork no GitHub
2. Clique em "Create Pull Request"
3. Preencha o template

**Template PR:**

```markdown
## 📝 Descrição
Breve descrição do que foi feito.

## 🎯 Objetivo
Resolve: #123 (Issue)
ou
Feature Request: [Descrição]

## ✅ Checklist
- [ ] Testei localmente
- [ ] Documentei mudanças
- [ ] Atualizei CHANGELOG.md
- [ ] Sem conflitos com main

## Tipo de Mudança
- [ ] 🐛 Bug fix
- [ ] ✨ Nova feature
- [ ] 📝 Documentação
- [ ] ♻️ Refatoração
- [ ] 🧪 Testes

## Screenshots (se aplicável)
```

### 8. Revisão de Código

Mantenha implementadores e revisores engajados.

**Responda aos comentários:**
```bash
# Após fazer mudanças solicitadas
git add .
git commit -m "fix: comentário do review"
git push origin feature/sua-feature
```

### 9. Merge

Parabéns! 🎉 Seu PR foi aceito e merged para main.

## 📋 Padrões de Código

### Python Style Guide

Usamos **Black** para formatação (já configurado):

```bash
# Instalar
pip install black

# Formatar arquivo
black src/journals/seu_scraper.py

# Verificar
black --check src/
```

### Type Hints

Use type hints em tipos complexos:

```python
# ✅ Bom
def build_url(self, page: int = 1) -> str:
    return f"{self.BASE_URL}?page={page}"

# ✅ Bom
articles: List[Article] = self.parse_results(soup)

# ⚠️ OK em casos simples
def simple_function(x):
    return x + 1
```

### Docstrings

Use docstrings em classes e métodos públicos:

```python
class ArticleScraper(BaseScraper):
    """Scraper de artigos científicos.
    
    Attributes:
        query: Termo de busca
        year_from: Ano mínimo (opcional)
        year_to: Ano máximo (opcional)
    """
    
    def parse_results(self, soup: BeautifulSoup) -> List[Article]:
        """Parse HTML e extrai artigos.
        
        Args:
            soup: BeautifulSoup object do HTML
            
        Returns:
            Lista de artigos extraídos
            
        Raises:
            ValueError: Se soup for inválido
        """
        # implementação
```

### Logging

Use logger para debug e info:

```python
from src.logger import get_logger

_log = get_logger(__name__)

_log.debug("[%s] Debug info: %s", self.SOURCE, variable)
_log.info("[%s] Página 1 encontrou %d artigos", self.SOURCE, count)
_log.warning("[%s] Rate limited, aguardando...", self.SOURCE)
_log.error("[%s] Erro ao parse: %s", self.SOURCE, exc)
```

## 🧪 Testes

### Executar Testes

```bash
# Se houver pytest configurado
pytest tests/

# Ou em Jupyter
# Abra journals/teste.ipynb
```

### Escrever Testes

```python
# tests/test_seu_scraper.py
import unittest
from src.journals.seu_scraper import SeuScraper

class TestSeuScraper(unittest.TestCase):
    
    def setUp(self):
        """Inicializar antes de cada teste."""
        self.scraper = SeuScraper(query="test")
    
    def test_build_url_basic(self):
        """Testar construção de URL básica."""
        url = self.scraper.build_url(page=1)
        self.assertIn("test", url)
        self.assertIn("1", url)
    
    def test_parse_results_empty(self):
        """Testar parse com resultado vazio."""
        from bs4 import BeautifulSoup
        soup = BeautifulSoup("<html></html>", "html.parser")
        results = self.scraper.parse_results(soup)
        self.assertEqual(len(results), 0)
    
    def test_output_file_creation(self):
        """Testar que arquivo JSONL é criado."""
        from pathlib import Path
        results = self.scraper.run(pages=1)
        self.assertTrue(Path(self.scraper.output_file).exists())

if __name__ == "__main__":
    unittest.main()
```

## 📚 Adicionar Novo Scraper

Passo a passo para criar um novo scraper.

### 1. Criar Arquivo

`src/journals/novo_journal.py`:

```python
"""Novo Journal Scraper."""
from __future__ import annotations

from typing import List
from urllib.parse import quote
import requests
from bs4 import BeautifulSoup

from src.journals.base import BaseHttpScraper
from src.logger import get_logger
from src.models import Article

_log = get_logger(__name__)


class NovoJournalScraper(BaseHttpScraper):
    """Scraper do Novo Journal.
    
    Suporta buscas por:
    - query: termo de busca
    - year_from: ano mínimo
    - year_to: ano máximo
    - sort_by: "relevance" ou "date"
    """
    
    SOURCE = "novo_journal"
    BASE_URL = "https://api.novojournal.com/search"
    
    def __init__(
        self,
        query: str,
        year_from: int | None = None,
        year_to: int | None = None,
        sort_by: str = "relevance",
    ):
        super().__init__(query, year_from, year_to, sort_by)
        self.results_per_page = 10
    
    def build_url(self, page: int = 1) -> str:
        """Construir URL com parâmetros."""
        offset = (page - 1) * self.results_per_page
        url = f"{self.BASE_URL}?q={quote(self.query)}&offset={offset}&limit={self.results_per_page}"
        
        if self.year_from:
            url += f"&year_from={self.year_from}"
        if self.year_to:
            url += f"&year_to={self.year_to}"
        if self.sort_by:
            url += f"&sort={self.sort_by}"
        
        return url
    
    def parse_results(self, response: requests.Response) -> List[Article]:
        """Parse JSON response e extrai artigos."""
        try:
            data = response.json()
        except Exception as exc:
            _log.error("[%s] Failed to parse JSON: %s", self.SOURCE, exc)
            return []
        
        articles: List[Article] = []
        
        for item in data.get("results", []):
            try:
                article = Article(
                    title=item.get("title", ""),
                    link=item.get("url", ""),
                    description=item.get("abstract"),
                    date=item.get("year"),
                    citation=item.get("citations"),
                    authors=[a.get("name") for a in item.get("authors", [])] or None,
                    doi=item.get("doi"),
                    source=self.SOURCE,
                )
                articles.append(article)
            except Exception as exc:
                _log.warning("[%s] Skipping item: %s", self.SOURCE, exc)
                continue
        
        return articles
```

### 2. Registrar no CLI

`src/cli.py`:

```python
from src.journals.novo_journal import NovoJournalScraper

SCRAPERS = {
    # ... others ...
    "novo_journal": NovoJournalScraper,
}
```

### 3. Adicionar ao _build_kwargs()

```python
def _build_kwargs(source: str, args: argparse.Namespace) -> dict:
    # ... outros sources ...
    
    if source == "novo_journal":
        return {
            "query": args.query,
            "year_from": args.year_from,
            "year_to": args.year_to,
            "sort_by": args.sort_by,
        }
```

### 4. Testar

```bash
# CLI
python main.py "test query" --source novo_journal --pages 1

# Python
from src.journals.novo_journal import NovoJournalScraper
scraper = NovoJournalScraper(query="test")
results = scraper.run(pages=1)
print(f"Artigos: {len(results)}")
```

### 5. Documentar

Adicione à tabela de fontes em README.md:

```markdown
| **novo_journal** | API Rest | 500K+ papers | Sem limite | ✅ Novo |
```

## 🔍 Sistema de Review

### Code Review Checklist

Ao revisar PRs, verificar:

- [ ] **Funcionalidade**: Código resolve o problema?
- [ ] **Testes**: Existem testes? Passam?
- [ ] **Documentação**: README/docstring atualizados?
- [ ] **Style**: Segue code guidelines?
- [ ] **Type Hints**: Tipos corretamente anotados?
- [ ] **Performance**: Não degrada?
- [ ] **Security**: Sem vulnerabilidades?
- [ ] **Commits**: Histórico claro?

## 🎓 Recursos

### Para Entender o Projeto

- [ARCHITECTURE.md](ARCHITECTURE.md) — Design geral
- [README.md](README.md) — Visão geral
- [src/journals/base.py](src/journals/base.py) — Classe base

### Ferramentas

- [Git](https://git-scm.com/doc)
- [Black](https://black.readthedocs.io/)
- [Pytest](https://docs.pytest.org/)
- [Conventional Commits](https://www.conventionalcommits.org/)

### Web Scraping

- [BeautifulSoup4](https://www.crummy.com/software/BeautifulSoup/bs4/doc/)
- [Requests](https://requests.readthedocs.io/)
- [Playwright](https://playwright.dev/python/)

## ❓ FAQ

**P: Quanto tempo até meu PR ser revisado?**
R: 2-7 dias. Dependemos de revisores voluntários.

**P: Preciso colocar comentários em cada linha?**
R: Não. Código legível é melhor que comentários. Use docstrings para métodos.

**P: Posso contribuir documentação em português?**
R: Sim! Mantêm em pt-BR onde faz sentido.

**P: Qual é o roadmap?**
R: Ver [ROADMAP.md](ROADMAP.md) ou [GitHub Projects](https://github.com/seu-usuario/systematic-search/projects).

## 🚫 Não Faremos

- ❌ Adicionar sistemas completos de pagamento
- ❌ Armazenar credenciais de usuários
- ❌ Violar ToS de websites
- ❌ Features não relacionadas a scraping acadêmico

## 🙏 Obrigado!

Obrigado por contribuir para manter o Systematic Search melhor! 🎉

---

**Dúvidas?** Abra uma [Discussion](https://github.com/seu-usuario/systematic-search/discussions)
