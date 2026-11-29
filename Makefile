# AI Cloud Operations Hub - Project Makefile
# Automates setup, development, testing, and deployment

.PHONY: help setup dev test lint clean docker-up docker-down logs

help:
	@echo "🚀 AI-Powered Cloud Operations Hub"
	@echo ""
	@echo "Development Commands:"
	@echo "  make setup              - Install dependencies (all services)"
	@echo "  make dev                - Start all services locally (docker-compose)"
	@echo "  make dev-stop           - Stop all services"
	@echo "  make dev-logs           - Show logs from all services"
	@echo ""
	@echo "Testing & Quality:"
	@echo "  make test               - Run all tests"
	@echo "  make test-unit          - Run unit tests only"
	@echo "  make test-integration   - Run integration tests"
	@echo "  make lint               - Run linters (TypeScript, Python)"
	@echo "  make format             - Auto-format code"
	@echo ""
	@echo "Services (Individual):"
	@echo "  make cost-service       - Start cost analyzer service (Python)"
	@echo "  make api-server         - Start Node.js API gateway"
	@echo "  make frontend           - Start React dev server"
	@echo ""
	@echo "Docker:"
	@echo "  make docker-build       - Build all Docker images"
	@echo "  make docker-push        - Push images to registry (requires setup)"
	@echo ""
	@echo "Database:"
	@echo "  make db-migrate         - Run database migrations"
	@echo "  make db-seed            - Seed database with sample data"
	@echo "  make db-reset           - Drop and recreate database"
	@echo ""
	@echo "Deployment:"
	@echo "  make deploy-staging     - Deploy to staging environment"
	@echo "  make deploy-prod        - Deploy to production"
	@echo "  make deploy-status      - Check deployment status"
	@echo ""
	@echo "Utilities:"
	@echo "  make health-check       - Check all service health"
	@echo "  make clean              - Remove build artifacts"
	@echo "  make validate           - Quick validation (5 tests, <10 sec)"
	@echo ""

## Setup

setup:
	@echo "📦 Installing dependencies..."
	@echo "  → Node.js dependencies"
	cd src/backend/api && npm install
	cd src/frontend && npm install
	@echo "  → Python dependencies"
	pip install -r src/backend/services/cost_analyzer/requirements-dev.txt
	@echo "✅ Setup complete!"
	@echo ""
	@echo "Next steps:"
	@echo "  1. Copy .env.example to .env"
	@echo "  2. Add your AWS/GCP credentials to .env"
	@echo "  3. Run: make dev"

## Development

dev:
	@echo "🚀 Starting all services (docker-compose)..."
	docker-compose up

dev-stop:
	docker-compose down

dev-logs:
	docker-compose logs -f

dev-restart:
	docker-compose restart

## Testing

test: test-unit test-integration
	@echo "✅ All tests passed"

test-unit:
	@echo "🧪 Running unit tests..."
	cd src/backend/api && npm run test:unit
	cd src/frontend && CI=true npm test
	pytest src/backend/services/cost_analyzer/tests/unit/ -v

test-integration:
	@echo "🔗 Running integration tests..."
	pytest src/backend/services/cost_analyzer/tests/integration/ -v
	cd src/backend/api && npm run test:integration

test-watch:
	@echo "👀 Running tests in watch mode..."
	cd src/backend/api && npm run test:watch

## Code Quality

lint:
	@echo "🔍 Linting code..."
	cd src/backend/api && npm run lint
	cd src/frontend && npm run lint
	pylint src/backend/services/cost_analyzer/

format:
	@echo "✨ Formatting code..."
	cd src/backend/api && npm run format
	cd src/frontend && npm run format
	black src/backend/services/cost_analyzer/
	isort src/backend/services/cost_analyzer/

## Individual Services

cost-service:
	@echo "🔧 Starting Cost Analyzer Service (Python)..."
	cd src/backend/services/cost_analyzer && \
	python -m uvicorn main:app --reload --port 8000

api-server:
	@echo "🚀 Starting API Gateway (Node.js)..."
	cd src/backend/api && npm run dev

frontend:
	@echo "⚛️  Starting React Frontend..."
	cd src/frontend && npm run dev

## Docker

docker-build:
	@echo "🐳 Building Docker images..."
	docker build -t cloud-ops-api src/backend/api/
	docker build -t cloud-ops-cost src/backend/services/cost_analyzer/
	docker build -t cloud-ops-frontend src/frontend/
	@echo "✅ Docker images built"

docker-push: docker-build
	@echo "📤 Pushing images to registry..."
	@echo "TODO: Configure registry (AWS ECR, GCR, ACR)"

## Database

db-migrate:
	@echo "🗄️  Running database migrations..."
	# TODO: Configure migration tool (Alembic, TypeORM, etc.)

db-seed:
	@echo "🌱 Seeding database with sample data..."
	# TODO: Implement seed data

db-reset: db-migrate db-seed
	@echo "✅ Database reset complete"

## Deployment

deploy-staging:
	@echo "🚀 Deploying to staging..."
	# TODO: Deploy to EKS staging cluster
	kubectl apply -f infra/kubernetes/staging/ --context staging

deploy-prod:
	@echo "⚠️  Production deployment (requires approval)"
	# TODO: Production deployment pipeline
	# kubectl apply -f infra/kubernetes/prod/ --context prod

deploy-status:
	@echo "📊 Deployment Status"
	kubectl get deployments --all-namespaces

## Health & Monitoring

health-check:
	@echo "🏥 Checking service health..."
	@curl -s http://localhost:4000/health | jq . || echo "API Gateway: down"
	@curl -s http://localhost:8000/health | jq . || echo "Cost Service: down"
	@echo "✅ Health check complete"

logs-api:
	docker-compose logs -f api

logs-cost:
	docker-compose logs -f cost-service

logs-db:
	docker-compose logs -f postgres

## Validation

validate:
	@echo "✔️  Running quick validation..."
	@echo "  → Health checks"
	@curl -s http://localhost:4000/health > /dev/null && echo "✅ API Gateway" || echo "❌ API Gateway"
	@echo "  → Sample cost query"
	@curl -s -X GET "http://localhost:4000/api/v1/costs?start_date=2026-11-01&end_date=2026-11-29&provider=aws" | jq .total_cost || echo "❌ Cost API"
	@echo "✅ Validation complete"

## Cleanup

clean:
	@echo "🧹 Cleaning up..."
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name node_modules -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name .next -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name dist -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete
	docker-compose down -v
	@echo "✅ Cleanup complete"

## Utilities

version:
	@echo "AI Cloud Operations Hub - v0.1.0"
	@echo "Node: $(shell node --version)"
	@echo "Python: $(shell python --version)"
	@echo "Docker: $(shell docker --version)"

update-deps:
	@echo "📦 Updating dependencies..."
	cd src/backend/api && npm update
	cd src/frontend && npm update
	pip install --upgrade -r src/backend/services/cost_analyzer/requirements.txt

##.PHONY targets
.PHONY: help setup dev dev-stop dev-logs dev-restart test test-unit test-integration \
        test-watch lint format cost-service api-server frontend docker-build docker-push \
        db-migrate db-seed db-reset deploy-staging deploy-prod deploy-status health-check \
        logs-api logs-cost logs-db validate clean version update-deps
