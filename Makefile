.PHONY: help install setup init run stop clean lint format test

# ============================================================================
# SISTEMÁTICA SEARCH MAKEFILE
# ============================================================================

# Default target
help:
	@echo "🔍 Systematic Search - Makefile Commands"
	@echo ""
	@echo "Setup & Installation:"
	@echo "  make install       - Install all dependencies"
	@echo "  make setup         - Complete setup (venv + install + db)"
	@echo "  make init-db       - Initialize SQLite database"
	@echo ""
	@echo "Running:"
	@echo "  make run           - 🚀 Start everything (API + Streamlit)"
	@echo "  make api           - Start FastAPI server only"
	@echo "  make frontend      - Start Streamlit frontend only"
	@echo ""
	@echo "Development:"
	@echo "  make stop          - Stop all services"
	@echo "  make logs          - View logs"
	@echo "  make clean         - Remove generated files"
	@echo "  make lint          - Run linter (flake8)"
	@echo "  make format        - Format code (black)"
	@echo ""
	@echo "Docker:"
	@echo "  make docker-build  - Build Docker images"
	@echo "  make docker-run    - Run with Docker Compose"
	@echo "  make docker-stop   - Stop Docker containers"
	@echo ""

# ============================================================================
# VARIABLES
# ============================================================================

VENV := venv
PYTHON := $(VENV)/bin/python
PIP := $(VENV)/bin/pip
STREAMLIT := $(VENV)/bin/streamlit
UVICORN := $(VENV)/bin/uvicorn

# ============================================================================
# SETUP COMMANDS
# ============================================================================

install: $(VENV)
	@echo "📦 Installing dependencies..."
	$(PIP) install --upgrade pip setuptools wheel
	$(PIP) install -r requirements.txt
	@echo "✅ Dependencies installed!"

$(VENV):
	@echo "🔧 Creating virtual environment..."
	python3 -m venv $(VENV)
	@echo "✅ Virtual environment created!"

setup: $(VENV) install init-db
	@echo "✅ Setup complete! Run 'make run' to start"

init-db: $(PYTHON)
	@echo "💾 Initializing database..."
	$(PYTHON) -c "from backend.database.database import init_db; init_db()"
	mkdir -p exports logs
	@echo "✅ Database initialized!"

# ============================================================================
# RUNNING COMMANDS
# ============================================================================

run: setup run-all
	@true

run-all: run-background-api run-frontend

check-api-ready:
	@test -f $(PYTHON) || (echo "❌ Python not found. Run 'make setup' first" && exit 1)

api: check-api-ready
	@echo "🔧 Checking for existing process on port 8000..."
	@fuser -k 8000/tcp 2>/dev/null || true
	@sleep 1
	@echo "🔧 Starting FastAPI server..."
	@echo "📊 API Docs at http://localhost:8000/docs"
	@mkdir -p logs
	$(UVICORN) backend.app.main:app --host 0.0.0.0 --port 8000 --reload

frontend: check-api-ready
	@echo "🎨 Starting Streamlit frontend..."
	@echo "🎨 Frontend at http://localhost:8501"
	$(STREAMLIT) run app.py --server.port 8501 --logger.level=info

run-background-api: check-api-ready
	@echo "🔧 Checking for existing process on port 8000..."
	@fuser -k 8000/tcp 2>/dev/null || true
	@sleep 1
	@echo "🔧 Starting FastAPI in background..."
	@mkdir -p logs
	@$(UVICORN) backend.app.main:app --host 0.0.0.0 --port 8000 > logs/api.log 2>&1 &
	@sleep 3
	@echo "⏳ Checking API health..."
	@for i in {1..30}; do \
		if curl -s http://localhost:8000/health > /dev/null 2>&1; then \
			echo "✅ API is healthy!"; \
			break; \
		fi; \
		echo "  Attempt $$i/30..."; \
		sleep 1; \
	done

run-frontend: check-api-ready
	@echo ""
	@echo "🚀 Starting Systematic Search (Full Stack)..."
	@echo ""
	@echo "📊 API         → http://localhost:8000"
	@echo "📊 API Docs    → http://localhost:8000/docs"
	@echo "🎨 Frontend    → http://localhost:8501"
	@echo ""
	@echo "Press Ctrl+C to stop all services"
	@echo ""
	@$(STREAMLIT) run app.py --server.port 8501 --logger.level=info

stop:
	@echo "🛑 Stopping services..."
	@pkill -f "uvicorn" || true
	@pkill -f "streamlit" || true
	@sleep 1
	@echo "✅ Services stopped!"

logs:
	@echo "📋 API Logs (last 50 lines):"
	@tail -50 logs/api.log 2>/dev/null || echo "No API logs yet"

api-logs:
	@tail -100 logs/api.log

status:
	@echo "📊 Service Status:"
	@if curl -s http://localhost:8000/health > /dev/null 2>&1; then \
		echo "✅ API is running"; \
	else \
		echo "❌ API is offline"; \
	fi
	@if pgrep -f "streamlit" > /dev/null 2>&1; then \
		echo "✅ Streamlit is running"; \
	else \
		echo "❌ Streamlit is offline"; \
	fi

# ============================================================================
# DEVELOPMENT COMMANDS
# ============================================================================

clean:
	@echo "🧹 Cleaning up..."
	rm -rf $(VENV)
	rm -rf systematic_search.db
	rm -rf __pycache__
	rm -rf .pytest_cache
	rm -rf .mypy_cache
	rm -rf *.egg-info
	rm -rf dist build
	rm -rf logs/*.log
	find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete
	@echo "✅ Cleanup complete!"

clean-all: clean stop
	@echo "🗑️ Removing exports and database..."
	rm -rf exports/*.csv exports/*.json exports/*.bib
	rm -rf systematic_search.db

lint:
	@echo "🔍 Running linter..."
	$(PIP) install flake8 2>/dev/null || true
	$(VENV)/bin/flake8 backend/ app.py --max-line-length=100 --exclude=migrations
	@echo "✅ Lint complete!"

format:
	@echo "✨ Formatting code..."
	$(PIP) install black isort 2>/dev/null || true
	$(VENV)/bin/black backend/ app.py 2>/dev/null || true
	$(VENV)/bin/isort backend/ app.py 2>/dev/null || true
	@echo "✅ Formatting complete!"

# ============================================================================
# DATABASE COMMANDS
# ============================================================================

db-reset: stop
	@echo "⚠️ Resetting database..."
	rm -f systematic_search.db
	$(PYTHON) -c "from backend.database.database import init_db; init_db()"
	@echo "✅ Database reset!"

db-shell:
	@echo "📂 Opening SQLite shell..."
	sqlite3 systematic_search.db

# ============================================================================
# DOCKER COMMANDS
# ============================================================================

docker-build:
	@echo "🐳 Building Docker images..."
	docker-compose build
	@echo "✅ Docker images built!"

docker-run:
	@echo "🐳 Starting Docker containers..."
	docker-compose up -d
	@echo "✅ Containers started!"
	@echo ""
	@echo "📊 API         → http://localhost:8000"
	@echo "🎨 Frontend    → http://localhost:8501"
	@echo ""
	@echo "View logs: docker-compose logs -f"

docker-stop:
	@echo "🛑 Stopping Docker containers..."
	docker-compose down
	@echo "✅ Containers stopped!"

docker-logs:
	docker-compose logs -f

# ============================================================================  
# TEST COMMANDS
# ============================================================================

test-api:
	@echo "🧪 Testing API..."
	@curl -s http://localhost:8000/health | $(PYTHON) -m json.tool
	@echo ""
	@echo "✅ API test complete!"

test-search:
	@echo "🧪 Testing search endpoint..."
	@$(PYTHON) -c "\
	import requests; \
	import json; \
	response = requests.post('http://localhost:8000/api/v1/search', json={ \
		'query': 'machine learning', \
		'sources': ['arxiv'], \
		'pages': 1 \
	}); \
	print(json.dumps(response.json(), indent=2))"

# ============================================================================
# INFO COMMANDS
# ============================================================================

info:
	@echo "📊 Project Information"
	@echo ""
	@echo "Python Version:"
	@$(PYTHON) --version
	@echo ""
	@echo "Installed Packages:"
	@$(PIP) list | grep -E "fastapi|streamlit|sqlalchemy|pydantic"
	@echo ""
	@echo "Database:"
	@test -f systematic_search.db && echo "✅ Found: systematic_search.db" || echo "❌ Not initialized"
	@echo ""
	@echo "Ports:"
	@echo "  API:      8000"
	@echo "  Frontend: 8501"

# ============================================================================
# QUICK START
# ============================================================================

.DEFAULT_GOAL := help

# First time setup
first-time: setup
	@echo ""
	@echo "🎉 First time setup complete!"
	@echo ""
	@echo "To start the application, run:"
	@echo "  make run"
	@echo ""
