.PHONY: help build start stop restart logs clean test lint format

# Default target
help:
	@echo "Available commands:"
	@echo "  build      - Build all Docker containers"
	@echo "  start      - Start all services"
	@echo "  stop       - Stop all services"
	@echo "  restart    - Restart all services"
	@echo "  logs       - Show logs from all services"
	@echo "  clean      - Remove all containers and volumes"
	@echo "  test       - Run tests"
	@echo "  lint       - Run linting"
	@echo "  format     - Format code"
	@echo "  setup      - Setup development environment"
	@echo "  migrate    - Run database migrations"
	@echo "  shell      - Open backend shell"

# Docker commands
build:
	docker-compose build

start:
	docker-compose up -d

stop:
	docker-compose down

restart: stop start

logs:
	docker-compose logs -f

clean:
	docker-compose down -v --remove-orphans
	docker system prune -f

# Development commands
setup:
	@echo "Setting up development environment..."
	@if [ ! -f .env ]; then cp .env.example .env; echo "Created .env file from template"; fi
	@echo "Please edit .env file with your configuration"
	@echo "Then run: make build && make start"

migrate:
	docker-compose exec backend alembic upgrade head

shell:
	docker-compose exec backend python -c "from app.database import SessionLocal; from app.models import *; db = SessionLocal(); print('Database session available as db')"

# Backend commands
test-backend:
	docker-compose exec backend pytest

lint-backend:
	docker-compose exec backend flake8 app/
	docker-compose exec backend mypy app/

format-backend:
	docker-compose exec backend black app/
	docker-compose exec backend isort app/

# Frontend commands
test-frontend:
	docker-compose exec frontend npm test

lint-frontend:
	docker-compose exec frontend npm run lint

format-frontend:
	docker-compose exec frontend npm run format

# Combined commands
test: test-backend test-frontend

lint: lint-backend lint-frontend

format: format-backend format-frontend

# Production commands
prod-build:
	docker-compose -f docker-compose.yml -f docker-compose.prod.yml build

prod-start:
	docker-compose -f docker-compose.yml -f docker-compose.prod.yml up -d

prod-stop:
	docker-compose -f docker-compose.yml -f docker-compose.prod.yml down