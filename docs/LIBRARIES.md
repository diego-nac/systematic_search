# 📚 Libraries & Dependencies Reference

Documentação das bibliotecas utilizadas no Systematic Search.

## 🎯 Dependências Principais

### Core HTTP & Parsing

#### `requests` ≥2.31.0
**Web:** https://requests.readthedocs.io/  
**Uso:** HTTP requests simples

```python
import requests

response = requests.get(url, headers={...}, timeout=10)
if response.status_code == 200:
    data = response.json()  # Parse JSON
```

**Por quê:** Standard de facto para HTTP em Python

---

#### `beautifulsoup4` ≥4.14.3
**Web:** https://www.crummy.com/software/BeautifulSoup/  
**Uso:** HTML parsing e extract de dados

```python
from bs4 import BeautifulSoup

soup = BeautifulSoup(html, "html.parser")
articles = soup.find_all("div", class_="result")

for article in articles:
    title = article.find("h3").text
    link = article.find("a")["href"]
```

**Parsers suportados:**
- `html.parser` — Built-in Python (default)
- `lxml` — Mais rápido, suporta XPath
- `html5lib` — Mais tolerante, mais lento

**Usamos:** `html.parser` (compatível) + `lxml` (fallback)

---

#### `lxml` ≥6.0.2
**Web:** https://lxml.de/  
**Uso:** XML/HTML parsing de alto performance

```python
from lxml import etree, html

# XML (arXiv)
root = etree.fromstring(response.text, parser=etree.XMLParser())
entries = root.findall('atom:entry', ns)

# HTML (XPath)
doc = html.fromstring(page_content)
items = doc.xpath('//div[@class="result"]')
```

**Vantagens:** Rápido, suporta namespaces, XPath

---

### Browser Automation

#### `playwright` ≥1.58.0
**Web:** https://playwright.dev/python/  
**Uso:** Browser automation, JavaScript rendering, reCAPTCHA detection

```python
from playwright.async_api import async_playwright

async def fetch_page(url):
    async with async_playwright() as p:
        browser = await p.chromium.launch()
        page = await browser.new_page()
        await page.goto(url, wait_until="networkidle")
        content = await page.content()
        await browser.close()
        return content
```

**Recursos:**
- ✅ Multi-browser: Chromium, Firefox, WebKit
- ✅ Async/await
- ✅ Esperar por carregamento JS
- ✅ Interceptar requests
- ✅ Screenshots, PDFs

**Usamos para:** Google Scholar (com reCAPTCHA)

---

#### `drissionpage` ≥4.1.1.2
**Web:** https://gitee.com/drissionpage/DrissionPage  
**Uso:** Browser automation (alternativa a Playwright) com suporte a reCAPTCHA

```python
from DrissionPage import ChromiumPage

page = ChromiumPage()
page.get(url)
souп = page.ele('tag:div').children()
```

**Vantagens:**
- ✅ Maneja reCAPTCHA automaticamente
- ✅ API mais simples que Playwright
- ✅ Switching fácil entre browser e requests

**Usamos para:** Google Scholar (fallback primário)

---

#### `cloudscraper` ≥1.2.71
**Web:** https://github.com/VeNoMouS/cloudscraper  
**Uso:** Bypass de proteção Cloudflare

```python
import cloudscraper

scraper = cloudscraper.create_scraper()
response = scraper.get(url, headers={...})
```

**Protege contra:**
- Cloudflare JS challenge
- Anti-bot detection básico

**Usamos para:** Fallback cuando Playwright é lento

---

### Data Validation

#### `pydantic` ≥2.0.0
**Web:** https://docs.pydantic.dev/  
**Uso:** Data validation e type hints

```python
from pydantic import BaseModel, field_validator

class Article(BaseModel):
    title: str
    link: str
    citation: int | None = None
    
    @field_validator("title")
    def normalize_title(cls, v):
        return v.strip().lower()
```

**Vantagens:**
- ✅ Type safety
- ✅ Validação automática
- ✅ JSON serialization
- ✅ Config management

**Usamos para:** `Article` model

---

#### `pydantic-settings` ≥2.13.1
**Web:** https://docs.pydantic.dev/latest/concepts/pydantic_settings/  
**Uso:** Configuration management com `.env`

```python
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    HEADLESS: bool = False
    REQUEST_TIMEOUT: int = 10
    
    class Config:
        env_file = ".env"

settings = Settings()  # Carrega de .env automaticamente
```

**Usamos para:** `src/config/settings.py`

---

### APIs Específicas

#### `arxiv` ≥2.4.1
**Web:** https://github.com/leonid-s/arxiv  
**Uso:** Cliente oficial da API arXiv

```python
import arxiv

client = arxiv.Client()
results = client.results(
    arxiv.Search(query="machine learning", max_results=10)
)

for result in results:
    print(result.title)
    print(result.authors)
    print(result.summary)
```

**Vantagens:**
- ✅ Official arXiv API
- ✅ Sem rate limit
- ✅ Feed parsing automático
- ✅ Bem mantido

**Usamos para:** `ArXivScraper`

---

### Async Support

#### `nest-asyncio` ≥1.6.0
**Web:** https://github.com/erdewit/nest_asyncio  
**Uso:** Permitir async/await em Jupyter notebooks

```python
import nest_asyncio
nest_asyncio.apply()

# Agora pode usar asyncio em notebook
import asyncio
result = await some_async_function()
```

**Por quê:** Jupyter não permite asyncio por padrão

---

## 🔧 Dependências Adicionais

### Brasil (Academic Rankings)

#### `py-qualis-capes`
**Source:** https://github.com/ApoenaX/py-qualis-capes  
**Uso:** Rankings de journals brasileiros (CAPES)

```python
from py_qualis_capes import QualisAPI

api = QualisAPI()
journals = api.search(name="Nature")
```

**Usamos para:** `CapesScraper`

---

### Audio/Video (Futuro)

#### `openai-whisper` ≥20250625
**Web:** https://github.com/openai/whisper  
**Uso:** Speech-to-text (planejado para voice queries)

#### `pydub` ≥0.25.1
**Web:** https://github.com/jiaaro/pydub  
**Uso:** Audio processing

#### `SpeechRecognition` ≥3.10.4
**Web:** https://github.com/Uberi/speech_recognition  
**Uso:** Voice input

---

### Notebook Support

#### `nbconvert` ≥7.17.0
**Web:** https://nbconvert.readthedocs.io/  
**Uso:** Converter notebooks para outros formatos

#### `nbformat` ≥5.10.4
**Web:** https://nbformat.readthedocs.io/  
**Uso:** Trabalhar com arquivos .ipynb

---

## 📊 Graph de Dependências

```
systematic-search
├── HTTP & Parsing
│   ├── requests
│   ├── beautifulsoup4 → lxml
│   └── arxiv
├── Browser Automation
│   ├── playwright (Chromium)
│   ├── drissionpage
│   └── cloudscraper
├── Data Management
│   ├── pydantic
│   └── pydantic-settings
├── Async
│   └── nest-asyncio
├── Brasil
│   └── py-qualis-capes
└── Notebooks
    ├── nbconvert
    └── nbformat
```

## 🚀 Performance Comparison

### HTTP Clients

| Library | Velocidade | Suporta JS | Anti-Bot | Use Case |
|---------|-----------|-----------|---------|----------|
| `requests` | ⚡⚡⚡ Rápido | ❌ Não | ❌ Não | APIs, HTML simples |
| `cloudscraper` | ⚡⚡ Médio | ❌ Não | ✅ Cloudflare | Sites CloudFront |
| `playwright` | ⚡ Lento | ✅ Sim | ⚠️ Parcial | JavaScript, reCAPTCHA |
| `drissionpage` | ⚡ Lento | ✅ Sim | ✅ Sim | Browser automation |

**Estratégia:** Try requests → Cloudscraper → Playwright/Drission

---

## 🔑 Versões Exatas

```toml
# pyproject.toml
arxiv = ">=2.4.1"
beautifulsoup4 = ">=4.14.3"
cloudscraper = ">=1.2.71"
drissionpage = ">=4.1.1.2"
google-search-results = ">=2.4.2"
lxml = ">=6.0.2"
nbconvert = ">=7.17.0"
nbformat = ">=5.10.4"
nest-asyncio = ">=1.6.0"
openai-whisper = ">=20250625"
playwright = ">=1.58.0"
playwright-recaptcha = ">=0.5.1"
py-qualis-capes = { git = "https://github.com/ApoenaX/py-qualis-capes.git" }
pydantic-settings = ">=2.13.1"
pydub = ">=0.25.1"
speechrecognition = ">=3.10.4"
```

---

## ⚙️ Configuração por Biblioteca

### Playwright

**Drivers:** Downloadar na primeira execução
```bash
python -m playwright install chromium
```

**Config:** `src/config/settings.py`
```python
BROWSER_TIMEOUT = 60000  # ms
HEADLESS = True          # No browser window
VIEWPORT_WIDTH = 1280
VIEWPORT_HEIGHT = 720
```

---

### Pydantic Settings

**Carregar de `.env`:**
```bash
# .env
SEMANTIC_SCHOLAR_API_KEY=xxx
HEADLESS=true
REQUEST_TIMEOUT=20
```

**Usar:**
```python
from src.config.settings import get_env

cfg = get_env()  # Lê .env automaticamente
print(cfg.HEADLESS)
```

---

### BeautifulSoup

**Diferentes parsers:**
```python
# html.parser — Built-in
soup = BeautifulSoup(html, "html.parser")

# lxml — Rápido
soup = BeautifulSoup(html, "lxml")

# Detectar automaticamente
soup = BeautifulSoup(html, "html.parser", from_encoding="utf-8")
```

---

## 🐛 Debugging

### Check Installed Versions

```bash
pip show requests beautifulsoup4 playwright

# Ou
pip list | grep -E "requests|beautifulsoup|playwright"
```

### Verify Imports

```python
try:
    import requests
    print(f"✅ requests {requests.__version__}")
except ImportError as e:
    print(f"❌ requests: {e}")

try:
    import bs4
    print(f"✅ beautifulsoup4 {bs4.__version__}")
except ImportError as e:
    print(f"❌ beautifulsoup4: {e}")
```

---

## 📝 Licenças

| Library | License |
|---------|---------|
| requests | Apache 2.0 |
| beautifulsoup4 | BSD |
| lxml | BSD |
| playwright | Apache 2.0 |
| drissionpage | BSD 3-Clause |
| cloudscraper | MIT |
| arxiv | MIT |
| pydantic | MIT |
| nest-asyncio | BSD 2-Clause |

---

**Última Atualização:** Abril 2026  
**Python:** 3.13+
