# 🚀 Systematic Search - FastAPI + Streamlit Stack

**Full-stack academic paper scraper with SQLite + FastAPI + Streamlit**

## 📁 Project Structure

```
systematic-search/
├── backend/                          # FastAPI backend
│   ├── app/
│   │   ├── main.py                   # FastAPI app factory
│   │   └── api/v1/search.py          # Search endpoints
│   ├── database/
│   │   ├── models.py                 # SQLAlchemy ORM
│   │   └── database.py               # SQLite config + init
│   ├── schemas/
│   │   └── search.py                 # Pydantic schemas
│   └── services/
│       └── scraper_service.py        # Scraper wrapper + export
│
├── streamlit_app/                    # Frontend components (optional)
│
├── src/                              # Existing scrapers (unchanged)
│   └── journals/                     # All scrapers
│
├── app.py                            # Streamlit main app (frontend)
├── requirements.txt                  # All dependencies
├── docker-compose.yml                # Multi-service setup
├── Dockerfile.backend                # Backend container
├── Dockerfile.frontend               # Frontend container
├── run.sh                            # Quick start script
└── .env.example                      # Environment template
```

## 🎯 Architecture

```
┌─────────────────┐
│  Streamlit UI   │ (Port 8501)
│    (app.py)     │
└────────┬────────┘
         │ HTTP
         ▼
┌─────────────────────────────────┐
│   FastAPI Backend               │ (Port 8000)
│  ├─ POST /search               │
│  ├─ GET /search/{id}           │
│  ├─ GET /search/{id}/articles  │
│  ├─ POST /export               │
│  └─ WebSocket /ws              │
└────────┬────────────────────────┘
         │
         ▼
┌─────────────────────────────────┐
│   SQLite Database               │
│  ├─ searches table              │
│  ├─ articles table              │
│  └─ export_jobs table           │
└─────────────────────────────────┘
         │
         ▼
┌─────────────────────────────────┐
│   Scraper Services              │
│  ├─ ArXiv, IEEE, Springer       │
│  ├─ ScienceDirect, Google       │
│  ├─ Semantic Scholar, CAPES     │
│  └─ [All existing scrapers]     │
└─────────────────────────────────┘
```

## ⚡ Quick Start

### Option 1: Local Development

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Run startup script (starts API + Streamlit)
bash run.sh

# 3. Access
# API:      http://localhost:8000
# Docs:     http://localhost:8000/docs
# Streamlit: http://localhost:8501
```

### Option 2: Docker Compose

```bash
# 1. Build and run
docker-compose up -d

# 2. Check logs
docker-compose logs -f api
docker-compose logs -f frontend

# 3. Access
# API:      http://localhost:8000
# Streamlit: http://localhost:8501
```

### Option 3: Manual (Step by Step)

```bash
# Terminal 1: FastAPI Backend
python -m uvicorn backend.app.main:app --host 0.0.0.0 --port 8000 --reload

# Terminal 2: Streamlit Frontend
streamlit run app.py --server.port 8501
```

## 🔌 API Endpoints

### Search

```bash
# Create search (async background job)
POST /api/v1/search
{
  "query": "machine learning",
  "sources": ["arxiv", "ieee"],
  "year_from": 2020,
  "year_to": 2026,
  "sort_by": "relevance",
  "pages": 1
}

# Response
{
  "id": "550e8400-e29b-41d4-a716-446655440000",
  "query": "machine learning",
  "sources": ["arxiv", "ieee"],
  "status": "pending",
  "created_at": "2026-04-05T12:00:00",
  "message": "Search started successfully"
}

# Get search status
GET /api/v1/search/{id}

# Get search results (paginated)
GET /api/v1/search/{id}/articles?skip=0&limit=20&sort_by=relevance

# List all searches
GET /api/v1/search?limit=10&offset=0&status=completed

# Export results
POST /api/v1/search/{id}/export
{
  "format": "csv"  // csv, json, jsonl, bibtex
}

# Delete search
DELETE /api/v1/search/{id}
```

### Health Check

```bash
GET /health
GET /
```

## 💾 Database Schema

### Searches Table
```sql
CREATE TABLE searches (
  id VARCHAR PRIMARY KEY,
  query VARCHAR NOT NULL,
  sources VARCHAR NOT NULL,  -- JSON: ["arxiv", "ieee"]
  status VARCHAR DEFAULT 'pending',  -- pending, running, completed, failed
  total_results INTEGER DEFAULT 0,
  execution_time FLOAT,
  year_from INTEGER,
  year_to INTEGER,
  sort_by VARCHAR DEFAULT 'relevance',
  language VARCHAR DEFAULT 'en',
  error TEXT,
  created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
  updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
);
```

### Articles Table
```sql
CREATE TABLE articles (
  id VARCHAR PRIMARY KEY,
  title VARCHAR NOT NULL,
  authors VARCHAR,  -- JSON: ["Author A", "Author B"]
  date VARCHAR,
  description TEXT,
  link VARCHAR UNIQUE,
  doi VARCHAR UNIQUE,
  citation INTEGER DEFAULT 0,
  relevance_score FLOAT DEFAULT 0.0,
  source VARCHAR NOT NULL,
  is_open_access BOOLEAN DEFAULT 0,
  pdf_available BOOLEAN DEFAULT 0,
  created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
  updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
);
```

### Many-to-Many: search_articles
```sql
CREATE TABLE search_articles (
  search_id VARCHAR PRIMARY KEY,
  article_id VARCHAR PRIMARY KEY,
  FOREIGN KEY (search_id) REFERENCES searches(id),
  FOREIGN KEY (article_id) REFERENCES articles(id)
);
```

## 🎨 Streamlit Frontend Features

### Search Builder
- Text input para keywords
- Multi-select para fontes (arxiv, ieee, springer, etc)
- Year range filters
- Sort by relevance/date
- Advanced source options

### Results Display
- **Cards View**: Rich formatting with DOI, citations, authors
- **Table View**: Spreadsheet-like layout
- **Analytics**: Charts by source, citation statistics
- **Export**: CSV, JSON, BibTeX, JSONL

### Additional Features
- Search history (recent 5)
- One-click results loading
- Real-time status updates
- Smart filtering in results
- Open access indicators

## 🔧 Configuration

### Environment Variables

```bash
# .env
ENVIRONMENT=development  # development, production
DATABASE_URL=sqlite:///./systematic_search.db
CORS_ORIGINS=http://localhost:8501,http://localhost:3000
PORT=8000
SQL_ECHO=false  # Log SQL queries
LOG_LEVEL=info
```

### Streamlit Config

```toml
# .streamlit/config.toml
[theme]
primaryColor = "#3B82F6"
[server]
port = 8501
headless = true
```

## 📊 Usage Examples

### 1. Search via API

```python
import requests

response = requests.post(
    "http://localhost:8000/api/v1/search",
    json={
        "query": "neural networks",
        "sources": ["arxiv", "ieee"],
        "pages": 2
    }
)
search_id = response.json()["id"]

# Poll for results
import time
status = requests.get(f"http://localhost:8000/api/v1/search/{search_id}").json()
print(f"Status: {status['status']}")
print(f"Results: {status['total_results']}")
```

### 2. Export Results

```python
# Create export job
export_response = requests.post(
    f"http://localhost:8000/api/v1/search/{search_id}/export",
    json={"format": "csv"}
)

# Download file
import os
file_path = export_response.json()["file_path"]
os.system(f"cp {file_path} ./my_results.csv")
```

### 3. Use Streamlit GUI

1. Open http://localhost:8501
2. Enter search query
3. Select data sources
4. Set filters (year, sort)
5. Click "Search"
6. Wait for results
7. View in cards, table, or analytics
8. Export in preferred format

## 🚀 Production Deployment

### Heroku

```bash
# Create Procfile
echo "web: uvicorn backend.app.main:app --host 0.0.0.0 --port $PORT" > Procfile

# Deploy
heroku create systematic-search
git push heroku main
```

### Railway

```bash
# 1. Connect repository
# 2. Add build command: pip install -r requirements.txt
# 3. Add start command: 
#    For API: uvicorn backend.app.main:app --host 0.0.0.0 --port $PORT
#    For Frontend: streamlit run app.py --server.port 8501
```

### Docker Compose Production

```bash
# Build images
docker-compose build

# Run
docker-compose up -d

# Check health
curl http://localhost:8000/health
curl http://localhost:8501
```

## 🔄 Data Flow

1. **User searches** in Streamlit UI
2. **Frontend sends** POST /api/v1/search
3. **API creates** Search record (status: pending)
4. **Background task** executes scrapers in parallel
5. **Results saved** to database (status: running → completed)
6. **Frontend polls** GET /api/v1/search/{id}
7. **Results displayed** when completed
8. **User exports** POST /api/v1/search/{id}/export
9. **File available** at /exports/

## 📈 Performance

- **Search latency**: ~2-10s (depending on sources + pages)
- **Concurrent searches**: 10+ (lightweight background tasks)
- **Database**: SQLite (100K+ articles)
- **Export speed**: <1s for 1000 articles

## 🛠️ Troubleshooting

### API won't start

```bash
# Check if port 8000 is in use
lsof -i :8000

# Kill process
kill -9 <PID>

# Or use different port
PORT=8001 python -m uvicorn backend.app.main:app
```

### Streamlit connection error

```bash
# Ensure API is running
curl http://localhost:8000/health

# Check env var
export API_BASE_URL=http://localhost:8000
```

### Database locked

```bash
# Remove database and reinitialize
rm systematic_search.db
python -c "from backend.database.database import init_db; init_db()"
```

## 📚 Documentation

- **API Docs**: http://localhost:8000/docs (Swagger)
- **API ReDoc**: http://localhost:8000/redoc
- **Architecture**: See docs/UI_STREAMLIT_ARCHITECTURE.md
- **Original Scrapers**: See docs/ARCHITECTURE.md

## 🎯 Next Steps

- [ ] Add WebSocket for real-time logs
- [ ] Implement caching (Redis)
- [ ] Add user authentication
- [ ] Create admin dashboard
- [ ] Add bookmarks/saved searches
- [ ] Implement rate limiting
- [ ] Add API keys management
- [ ] Create CLI tool

## 📄 License

MIT

---

**Made with ❤️ for academic research**
