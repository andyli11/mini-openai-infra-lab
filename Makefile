.PHONY: install test lint format up down reset logs smoke

install:
	pip install -e ".[dev]"

test:
	APP_ENV=test python -m pytest

lint:
	ruff check .

format:
	ruff format .

up:
	docker compose up --build

down:
	docker compose down

reset:
	docker compose down -v

logs:
	docker compose logs -f

smoke:
	curl -s http://localhost:8000/healthz
	@echo ""
	curl -s http://localhost:8000/readyz
	@echo ""
	curl -s -X PUT http://localhost:8000/users/andy \
		-H "Content-Type: application/json" \
		-d '{"name":"Andy"}'
	@echo ""
	curl -s http://localhost:8000/users/andy
	@echo ""