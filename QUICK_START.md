🚀 **QUICK START** - Systematic Search

## ⚡ Iniciar Tudo de Uma Vez (Recomendado)

```bash
make run
```

Isso irá:
1. ✅ Criar virtual environment (se não houver)
2. ✅ Instalar dependências
3. ✅ Inicializar banco de dados
4. ✅ Iniciar FastAPI em background (porta 8000)
5. ✅ Iniciar Streamlit (porta 8501)

**Acesse:**
- 🎨 Frontend: http://localhost:8501
- 📊 API Docs: http://localhost:8000/docs

---

## 🛑 Parar Todos os Serviços

```bash
make stop
```

---

## 📋 Comandos Disponíveis

```bash
# Setup & Installation
make setup         # Configuração inicial (venv + deps + db)
make install       # Instalar dependências apenas
make init-db       # Inicializar banco de dados

# Rodando
make run           # 🚀 Tudo junto (API + Streamlit) 
make api           # Apenas FastAPI
make frontend      # Apenas Streamlit
make run-all       # API em background + Streamlit

# Desenvolvimento
make stop          # Parar todos os serviços
make logs          # Ver logs da API
make status        # Status dos serviços
make clean         # Limpar arquivos gerados

# Database
make db-reset      # Resetar banco de dados
make db-shell      # Abrir shell SQLite

# Docker
make docker-run    # Rodar com Docker Compose
make docker-stop   # Parar containers Docker

# Testes
make test-api      # Testar health do API
make test-search   # Testar endpoint de busca
```

---

## 🎯 Seu Primeiro Teste

Depois de rodar `make run`:

### 1. Abra o Streamlit
```
http://localhost:8501
```

### 2. Busque por Papers
- Digite uma query (ex: "machine learning")
- Selecione fontes (arxiv, google scholar, etc)
- Clique em "Search"

### 3. Acesse API Docs
```
http://localhost:8000/docs
```

---

## 🔧 Troubleshooting

### Porta 8000/8501 em uso?
```bash
# Linux/Mac: Ver qual processo
lsof -i :8000
lsof -i :8501

# Matar processo
pkill -f uvicorn
pkill -f streamlit
```

### API não inicia?
```bash
make logs
```

### Resetar tudo?
```bash
make clean
make setup
make run
```

---

## 📊 Arquitetura

```
┌─────────────────┐
│  Streamlit UI   │ :8501
├─────────────────┤
│  FastAPI API    │ :8000
├─────────────────┤
│  SQLite DB      │
├─────────────────┤
│  Scrapers       │
└─────────────────┘
```

---

**Made with ❤️ for academic research**
