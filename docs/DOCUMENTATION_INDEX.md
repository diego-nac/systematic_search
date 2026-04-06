# 📚 Documentation Index

Guia completo de toda a documentação do Systematic Search.

## 🚀 Comece Aqui

### Seus Primeiros 5 Minutos

1. **[README.md](README.md)** - Visão geral do projeto
   - O que é? Por quê usar?
   - Quick start
   - Exemplos básicos

2. **[INSTALL.md](INSTALL.md)** - Instalar em sua máquina
   - Pré-requisitos
   - Instalação passo-a-passo
   - Troubleshooting

3. **[CLI_USAGE.md](CLI_USAGE.md)** - Usar a ferramenta
   - Exemplos de uso
   - Todos os argumentos
   - Filtros disponíveis

## 📖 Documentação por Público

### 👨‍💻 Desenvolvedores

#### Entender o Código

1. **[ARCHITECTURE.md](ARCHITECTURE.md)** - Design do projeto
   - Camadas e componentes
   - Data flow
   - Como estender

2. **[LIBRARIES.md](LIBRARIES.md)** - Referência de bibliotecas
   - Cada dependência explicada
   - Performance comparison
   - Configuração por biblioteca

#### Contribuir

1. **[CONTRIBUTING.md](CONTRIBUTING.md)** - Guia de contribuição
   - Como ajudar
   - Code guidelines
   - Processo de PR
   - Criar novo scraper (tutorial)

2. **[CHANGELOG.md](CHANGELOG.md)** - História do projeto
   - O que foi feito
   - Roadmap futuro
   - Versioning

### 📊 Pesquisadores/Usuários Avançados

1. **[README.md](README.md#-uso-em-python)** - Usar em seus scripts Python
   - Exemplos de código
   - Integração com Pandas
   - Análise de dados

2. **[CLI_USAGE.md](CLI_USAGE.md)** - Exemplos avançados
   - Filtros complexos
   - Múltiplas fontes
   - Batch processing

3. **[SEMANTIC_SCHOLAR_SETUP.md](SEMANTIC_SCHOLAR_SETUP.md)** - Configurar API keys
   - Obter API key grátis
   - Configurar `.env`
   - Rate limiting mitigation

### 🛠️ DevOps/Infra

1. **[INSTALL.md](INSTALL.md)** - Deploy em diferentes ambientes
   - VPS Linux
   - Docker (em breve)
   - Cloud platforms (em breve)

## 📑 Todas as Docs

### Core Documentation

| Arquivo | Propósito | Público |
|---------|----------|---------|
| [README.md](README.md) | Visão geral do projeto | Todos |
| [INSTALL.md](INSTALL.md) | Instalação e setup | Usuários |
| [CLI_USAGE.md](CLI_USAGE.md) | Exemplos de uso | Usuários |
| [ARCHITECTURE.md](ARCHITECTURE.md) | Design técnico | Devs |
| [LIBRARIES.md](LIBRARIES.md) | Referência de libs | Devs |
| [CONTRIBUTING.md](CONTRIBUTING.md) | Guia de contribuição | Contribuidores |
| [CHANGELOG.md](CHANGELOG.md) | Histórico & roadmap | Todos |
| [LICENSE](LICENSE) | MIT License | Legal |

### Specialized Documentation

| Arquivo | Tópico |
|---------|--------|
| [SEMANTIC_SCHOLAR_SETUP.md](SEMANTIC_SCHOLAR_SETUP.md) | Configurar API Semantic Scholar |
| [IMPLEMENTATION_SUMMARY.md](IMPLEMENTATION_SUMMARY.md) | Resumo técnico |
| [.github/ISSUE_TEMPLATE/bug_report.yml](example-path) | Template de bug report |
| [.github/PULL_REQUEST_TEMPLATE.md](example-path) | Template de PR |

## 🎯 Use Cases

### "Quero buscar papers sobre Machine Learning"

```
1. Instale: [INSTALL.md](INSTALL.md)
2. Use CLI: [CLI_USAGE.md](CLI_USAGE.md)
3. Resultado: Arquivo JSONL em data/
```

### "Quero integrar no meu código Python"

```
1. Instale: [INSTALL.md](INSTALL.md)
2. Leia exemplo: [README.md#-uso-em-python](README.md)
3. Estenda: [ARCHITECTURE.md#-adicionar-novo-scraper](ARCHITECTURE.md)
```

### "Quero entender como funciona"

```
1. Visão geral: [README.md#-características](README.md)
2. Arquitetura: [ARCHITECTURE.md](ARCHITECTURE.md)
3. Código: [src/journals/base.py](src/journals/base.py)
```

### "Quero adicionar um novo scraper"

```
1. Entenda o design: [ARCHITECTURE.md](ARCHITECTURE.md)
2. Tutorial: [CONTRIBUTING.md#-adicionar-novo-scraper](CONTRIBUTING.md)
3. Guidelines: [CONTRIBUTING.md#-padrões-de-código](CONTRIBUTING.md)
```

### "Encontrei um bug"

```
1. Verifique troubleshooting: [README.md#-troubleshooting](README.md)
2. Se ainda não funciona: [CONTRIBUTING.md#-reportar-bugs](CONTRIBUTING.md)
3. Abra issue com template
```

### "Quero configurar API keys"

```
1. Semantic Scholar: [SEMANTIC_SCHOLAR_SETUP.md](SEMANTIC_SCHOLAR_SETUP.md)
2. Configuração geral: [INSTALL.md#-configuração-pós-instalação](INSTALL.md)
```

## 🗂️ Estrutura da Documentação

```
systematic-search/
├── README.md                          # 📌 START HERE
├── INSTALL.md                         # Instalação passo-a-passo
├── CLI_USAGE.md                       # Exemplos de CLI
├── ARCHITECTURE.md                    # Design técnico detalhado
├── LIBRARIES.md                       # Referência de dependências
├── CONTRIBUTING.md                    # Guia de contribuição
├── CHANGELOG.md                       # Histórico e roadmap
├── SEMANTIC_SCHOLAR_SETUP.md          # API key setup
├── IMPLEMENTATION_SUMMARY.md          # Sumário técnico
├── LICENSE                            # MIT License
├── DOCUMENTATION_INDEX.md             # Este arquivo
│
├── .github/
│   ├── ISSUE_TEMPLATE/
│   │   └── bug_report.yml            # Template de bug
│   └── PULL_REQUEST_TEMPLATE.md      # Template de PR
│
├── src/
│   ├── cli.py                        # Interface CLI
│   ├── models.py                     # Pydantic models
│   ├── logger.py                     # Logging config
│   ├── config/
│   │   └── settings.py               # Settings class
│   ├── journals/
│   │   ├── base.py                   # BaseScraper abstrato
│   │   ├── arxiv.py                  # ArXiv scraper
│   │   ├── google_scholar.py         # Google Scholar scraper
│   │   ├── semantic_scholar.py       # Semantic Scholar scraper
│   │   └── ...                       # Outros scrapers
│   └── tools/
│       └── playwright_client.py      # Browser automation
│
├── journals/
│   └── teste.ipynb                   # Notebook de testes
│
└── pyproject.toml                    # Configuração do projeto
```

## 🔗 Quick Links

### Setup
- 🚀 [Quick Start](README.md#-quick-start)
- 📦 [Installation](INSTALL.md)
- 🔑 [API Keys](SEMANTIC_SCHOLAR_SETUP.md)

### Usage
- 💻 [CLI Examples](CLI_USAGE.md)
- 🐍 [Python Examples](README.md#-uso-em-python)
- 🎯 [Use Cases](README.md#-exemplos-de-comandos-avançados)

### Development
- 🏗️ [Architecture](ARCHITECTURE.md)
- 📚 [Libraries Reference](LIBRARIES.md)
- 🤝 [Contributing Guide](CONTRIBUTING.md)
- 📝 [Add New Scraper](CONTRIBUTING.md#-adicionar-novo-scraper)

### Troubleshooting
- 🐛 [Common Issues](README.md#-troubleshooting)
- ⚙️ [Configuration](INSTALL.md#-configuração-pós-instalação)
- 🔧 [Debugging Tips](LIBRARIES.md#-debugging)

### Project Info
- 📋 [Changelog](CHANGELOG.md)
- 🗺️ [Roadmap](CHANGELOG.md#-roadmap-v02)
- 📜 [License](LICENSE)

## 📚 External Resources

### Official APIs
- [arXiv API](https://arxiv.org/help/api)
- [Semantic Scholar API](https://www.semanticscholar.org/product/api)
- [Google Scholar](https://scholar.google.com)
- [CAPES](https://sucupira.capes.gov.br)

### Libraries
- [Requests](https://requests.readthedocs.io/)
- [BeautifulSoup4](https://www.crummy.com/software/BeautifulSoup/)
- [Playwright](https://playwright.dev/python/)
- [Pydantic](https://docs.pydantic.dev/)

### Tools
- [Git](https://git-scm.com/doc)
- [Python](https://docs.python.org/3.13/)
- [uv Package Manager](https://docs.astral.sh/uv/)

## 🆘 Help & Support

### Getting Help

| Pergunta | Resposta |
|----------|----------|
| Como faço para...? | [README.md](README.md) ou [CLI_USAGE.md](CLI_USAGE.md) |
| Por que não funciona? | [Troubleshooting](README.md#-troubleshooting) |
| Como contribuir? | [CONTRIBUTING.md](CONTRIBUTING.md) |
| Como funciona? | [ARCHITECTURE.md](ARCHITECTURE.md) |

### Reporting Issues

1. Procure em [Issues](https://github.com/seu-usuario/systematic-search/issues)
2. Consulte [Troubleshooting](README.md#-troubleshooting)
3. [Abra uma Issue](https://github.com/seu-usuario/systematic-search/issues/new) com template

### Ask Questions

[Discussions](https://github.com/seu-usuario/systematic-search/discussions)

---

## 🎓 Learning Path

### Iniciante (0-30 min)
1. Leia [README.md](README.md) (5 min)
2. [INSTALL.md](INSTALL.md) e instale (10 min)
3. Execute exemplos do [CLI_USAGE.md](CLI_USAGE.md) (15 min)

### Intermediário (1-2 horas)
1. Estude [README - Uso em Python](README.md#-uso-em-python)
2. Leia [ARCHITECTURE.md](ARCHITECTURE.md) básica
3. Execute exemplos Python em notebooks

### Avançado (3-5 horas)
1. Mergulhe em [ARCHITECTURE.md](ARCHITECTURE.md) completa
2. Estude [LIBRARIES.md](LIBRARIES.md)
3. Leia o [código-fonte](src/)
4. Pronto para contribuir!

---

**Última Versão:** Abril 2026  
**Status:** Complete & Production Ready
