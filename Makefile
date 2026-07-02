.PHONY: help install install-dev lint format test test-unit test-integration \
        coverage api migrate migrate-create up down logs clean build

PYTHON ?= python
PIP ?= pip
COMPOSE ?= docker compose
APP_MODULE := billing_etl.presentation.api.main:app
ALEMBIC := alembic

help: ## Show available targets
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "\033[36m%-20s\033[0m %s\n", $$1, $$2}'

install: ## Install production dependencies
	$(PIP) install -e .

install-dev: ## Install development dependencies
	$(PIP) install -e ".[dev]"

lint: ## Run Ruff linter
	ruff check src tests alembic airflow/dags

format: ## Format code with Black and Ruff
	black src tests alembic airflow/dags
	ruff check --fix src tests alembic airflow/dags

test: ## Run all tests
	pytest tests -v

test-unit: ## Run unit tests only
	pytest tests/unit -v

test-integration: ## Run integration tests only
	pytest tests/integration -v

coverage: ## Run tests with coverage report
	pytest tests --cov=billing_etl --cov-report=term-missing --cov-report=html

api: ## Start FastAPI development server
	uvicorn $(APP_MODULE) --host 0.0.0.0 --port 8000 --reload

migrate: ## Apply database migrations
	$(ALEMBIC) upgrade head

migrate-create: ## Create a new migration (usage: make migrate-create MSG="description")
	$(ALEMBIC) revision --autogenerate -m "$(MSG)"

build: ## Build Docker images
	$(COMPOSE) build

up: ## Start all services
	$(COMPOSE) up -d

down: ## Stop all services
	$(COMPOSE) down

logs: ## Tail service logs
	$(COMPOSE) logs -f

clean: ## Remove caches and build artifacts
	rm -rf .pytest_cache .ruff_cache .coverage htmlcov dist build *.egg-info
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
