.PHONY: install test lint format up down reset logs smoke loadtest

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
	curl -s http://localhost:8000/version
	@echo ""
	curl -s -X PUT http://localhost:8000/users/andy \
		-H "Content-Type: application/json" \
		-H "X-Request-ID: smoke-put-user" \
		-d '{"name":"Andy"}'
	@echo ""
	curl -s http://localhost:8000/users/andy \
		-H "X-Request-ID: smoke-get-user"
	@echo ""

loadtest:
	command -v k6 >/dev/null || (echo "k6 is required. Install it before running make loadtest." && exit 1)
	k6 run loadtests/day2_baseline.js
