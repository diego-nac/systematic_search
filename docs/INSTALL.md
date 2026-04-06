# 📦 Installation Guide

Guias detalhados de instalação para diferentes cenários.

## 📋 Pré-requisitos

- **Python 3.13+** ([Download](https://www.python.org/downloads/))
- **Git** ([Download](https://git-scm.com/))
- **Gerenciador de Pacotes**: `pip` (incluído) ou `uv` (recomendado)
- **SO Suportados**: Linux, macOS, Windows

## ⚡ Instalação Rápida (Recomendada)

### Opção 1: Com `uv` (Mais Rápido)

```bash
# 1. Clone o repositório
git clone https://github.com/seu-usuario/systematic-search.git
cd systematic-search

# 2. Instale dependências
uv sync

# 3. Verifique
python main.py --help

# 4. Teste rápido
python main.py "machine learning" --source arxiv --pages 1
```

**Tempo estimado:** ~2 minutos

### Opção 2: Com `pip` + Venv

```bash
# 1. Clone
git clone https://github.com/seu-usuario/systematic-search.git
cd systematic-search

# 2. Crie ambiente virtual
python3.13 -m venv venv

# 3. Ative
# Linux/macOS:
source venv/bin/activate
# Windows:
venv\Scripts\activate

# 4. Instale dependências
pip install --upgrade pip setuptools wheel
pip install -e .

# 5. Verifique
python main.py --help
```

**Tempo estimado:** ~5 minutos

## 🔧 Instalação Detalhada

### Linux (Ubuntu/Debian)

```bash
# 1. Atualizar sistema
sudo apt update
sudo apt upgrade -y

# 2. Instalar Python 3.13
sudo apt install -y python3.13 python3.13-venv python3.13-dev
sudo apt install -y git

# 3. Clone e configure
git clone https://github.com/seu-usuario/systematic-search.git
cd systematic-search

# 4. Crie venv com Python 3.13
python3.13 -m venv venv
source venv/bin/activate

# 5. Instale
pip install -e .

# 6. Teste
python main.py "test" --source arxiv
```

### macOS

```bash
# 1. Instale Homebrew (se não tiver)
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"

# 2. Instale Python 3.13
brew install python@3.13

# 3. Clone
git clone https://github.com/seu-usuario/systematic-search.git
cd systematic-search

# 4. Venv
python3.13 -m venv venv
source venv/bin/activate

# 5. Instale
pip install -e .

# 6. Teste
python main.py "test" --source arxiv
```

### Windows (PowerShell)

```powershell
# 1. Instale Python 3.13 de https://www.python.org/downloads/

# 2. Clone (ou use Git Bash)
git clone https://github.com/seu-usuario/systematic-search.git
cd systematic-search

# 3. Crie venv
python -m venv venv

# 4. Ative (PowerShell)
.\venv\Scripts\Activate

# 5. Instale
pip install -e .

# 6. Teste
python main.py "test" --source arxiv
```

## 📥 Gerenciador `uv` (Alternativa)

`uv` é **40x mais rápido** que pip. Recomendado para desenvolvimento.

### Instalar `uv`

```bash
# Linux/macOS
curl -LsSf https://astral.sh/uv/install.sh | sh

# Windows (PowerShell)
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"

# Ou via pip
pip install uv
```

### Usar `uv`

```bash
# Instalar dependências do pyproject.toml
uv sync

# Adicionar novo pacote
uv add nome-do-pacote

# Remover pacote
uv remove nome-do-pacote

# Executar comando
uv run python main.py "query" --source arxiv

# Criar lock file
uv lock
```

## 🛠️ Dependências do Projeto

### Obrigatórias

```
arxiv>=2.4.1                    # API do arXiv
beautifulsoup4>=4.14.3         # HTML parsing
lxml>=6.0.2                    # XML/HTML parsing
requests>=2.31.0               # HTTP requests
playwright>=1.58.0             # Browser automation
pydantic-settings>=2.13.1      # Configurações
```

### Browser Automation

```
drissionpage>=4.1.1.2          # Alternativa ao Playwright (com reCAPTCHA)
cloudscraper>=1.2.71           # Anti-Cloudflare
playwright-recaptcha>=0.5.1    # reCAPTCHA solver (optional)
```

### Dados Brasileiros

```
py-qualis-capes                # CAPES integration (git package)
```

### Opcionais

```
nbconvert>=7.17.0              # Jupyter conversions
nbformat>=5.10.4               # Notebook format
nest-asyncio>=1.6.0            # Async in Jupyter
openai-whisper>=20250625       # Speech (future)
pydub>=0.25.1                  # Audio processing (future)
speechrecognition>=3.10.4      # Voice input (future)
google-search-results>=2.4.2   # SerpAPI (alternative)
```

Ver [pyproject.toml](pyproject.toml) para versões exatas.

## ✅ Verificar Instalação

```bash
# Teste as dependências principais
python -c "import arxiv; print('✅ arxiv')"
python -c "import requests; print('✅ requests')"
python -c "import bs4; print('✅ beautifulsoup4')"
python -c "import playwright; print('✅ playwright')"
python -c "import pydantic_settings; print('✅ pydantic-settings')"

# Teste o CLI
python main.py --help

# Teste com arXiv (sem browser)
python main.py "machine learning" --source arxiv --pages 1
```

Se tudo passar: ✅ **Instalação concluída com sucesso!**

## 🔑 Configuração Pós-Instalação

### 1. Configurar Browsers (para Google Scholar)

Playwright baixa browsers automaticamente. Na primeira execução:

```bash
python main.py "test" --source google_scholar --pages 1
```

Isso fará download de Chromium (~200-300 MB).

Para fazer download manual:

```bash
python -m playwright install chromium
```

### 2. Semantic Scholar API Key (Opcional)

Para melhor rate limiting:

1. Acesse: https://www.semanticscholar.org/product/api#api-key-form
2. Preencha formulário
3. Crie arquivo `.env`:

```bash
echo "SEMANTIC_SCHOLAR_API_KEY=sua_chave_aqui" > .env
```

4. Pronto! Agora usa 3x mais requests/min.

Ver: [SEMANTIC_SCHOLAR_SETUP.md](SEMANTIC_SCHOLAR_SETUP.md)

### 3. Configuração (Opcional)

Crie `.env` para customizar:

```bash
# Browser settings
HEADLESS=true                          # Hide browser
BROWSER_TIMEOUT=120000                 # 120s timeout
VIEWPORT_WIDTH=1920

# Rate limiting
DELAY_SECONDS=5.0                     # Delay entre requests
NUM_RETRIES=3
REQUEST_TIMEOUT=15

# API Keys
SEMANTIC_SCHOLAR_API_KEY=xxx

# Output
DATA_DIR=results                      # Onde salvar JSONL
```

## 🐛 Problemas Comuns

### ❌ "Python 3.13 not found"

```bash
# Verificar versão
python --version

# Se for 3.12 ou menor, instale 3.13
# https://www.python.org/downloads/

# Ou use específico
python3.13 -m venv venv
```

### ❌ "No module named 'playwright'"

```bash
# Instalar novamente
pip install playwright>=1.58.0

# Ou via uv
uv add playwright
```

### ❌ "Permission denied" (Linux/Mac)

```bash
# Dar permissão
chmod +x main.py

# Ou execute com python
python main.py ...
```

### ❌ Playwright não baixa browsers

```bash
# Download manual
python -m playwright install chromium

# Ou force
python -m playwright install
```

### ❌ ImportError no Windows

```powershell
# Tente reativar venv
.\venv\Scripts\Deactivate
.\venv\Scripts\Activate
pip install -e .
```

### ❌ "Timeout" ou "Rate Limited"

```bash
# Aumentar delays e timeout
export DELAY_SECONDS=10
export REQUEST_TIMEOUT=30

python main.py "query" --source semantic_scholar
```

## 🔄 Atualizações

### Atualizar Dependências

```bash
# Com uv
uv sync --upgrade

# Com pip
pip install --upgrade -e .
pip list --outdated
```

### Atualizar o Projeto

```bash
git pull origin main
uv sync
```

## 📦 Estrutura de Directorios Pós-Instalação

```
systematic-search/
├── .venv/                 # (se pip) Ambiente virtual
├── venv/                  # (se pip) Alternativa to venv
├── data/                  # Outputs JSONL (criado automaticamente)
│   ├── arxiv_*.jsonl
│   ├── google_scholar_*.jsonl
│   └── ...
├── src/                   # Código-fonte
├── journals/              # Notebooks de teste
├── pyproject.toml         # Dependências
├── main.py                # Ponto de entrada
└── README.md              # Este repositório
```

## 🚀 Pronto para Usar!

```bash
# Teste básico
python main.py "machine learning" --source arxiv

# Com múltiplas páginas
python main.py "deep learning" --source arxiv --pages 2

# Google Scholar
python main.py "graph neural networks" --source google_scholar --pages 1

# Todos os scrapers
python main.py "survey" --source all --pages 1
```

## 📚 Próximos Passos

1. Leia [README.md](README.md) para exemplos de uso
2. Explore [CLI_USAGE.md](CLI_USAGE.md) para todos os argumentos
3. Veja [ARCHITECTURE.md](ARCHITECTURE.md) para entender o código
4. Consulte [CONTRIBUTING.md](CONTRIBUTING.md) para desenvolver

---

**Precisa de ajuda?** Abra uma [Issue](https://github.com/seu-usuario/systematic-search/issues)
