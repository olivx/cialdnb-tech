.PHONY: help install lint lint-fix test test-cov run docker-up docker-down docker-logs clean migrate

help:
	@echo "Available commands:"
	@echo "  make install      - Install dependencies with poetry"
	@echo "  make lint         - Run ruff linter"
	@echo "  make lint-fix     - Run ruff linter and fix issues"
	@echo "  make test         - Run tests with pytest"
	@echo "  make test-cov     - Run tests with coverage (min 80%)"
	@echo "  make run          - Run application locally"
	@echo "  make docker-up    - Start docker containers"
	@echo "  make docker-down  - Stop docker containers"
	@echo "  make docker-logs  - Show docker logs"
	@echo "  make clean        - Remove cache and temp files"
	@echo "  make migrate      - Run database migrations"

install:
	@echo "Installing dependencies..."
	poetry install

lint:
	@echo "Running ruff linter..."
	poetry run ruff check app/ tests/

lint-fix:
	@echo "Running ruff linter with auto-fix..."
	poetry run ruff check --fix app/ tests/
	poetry run ruff format app/ tests/

test:
	@echo "Running tests..."
	poetry run pytest tests/ -v

test-cov:
	@echo "Running tests with coverage..."
	poetry run pytest tests/ \
		--cov=app \
		--cov-report=term-missing \
		--cov-report=html \
		--cov-fail-under=80 \
		-v

run:
	@echo "Starting application..."
	poetry run python -m app.host.api.main

docker-up:
	@echo "Starting docker containers..."
	docker-compose up --build  -d
	@echo "Waiting for services to be ready..."
	@sleep 5
	@echo "Services are up! API: http://localhost:8000/docs"

docker-down:
	@echo "Stopping docker containers..."
	docker-compose down

docker-logs:
	@echo "Showing docker logs..."
	docker-compose logs -f app

docker-rebuild:
	@echo "Rebuilding docker containers..."
	docker-compose up -d --build

clean:
	@echo "Cleaning cache and temp files..."
	find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name ".pytest_cache" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name ".ruff_cache" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name "htmlcov" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name ".coverage" -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete 2>/dev/null || true
	find . -type f -name ".coverage.*" -delete 2>/dev/null || true
	@echo "Clean complete!"

migrate:
	@echo "Running database migrations..."
	poetry run alembic upgrade head
