# mini-openai-infra-lab

A small infrastructure learning lab for practicing production systems fundamentals.

## Run locally with Python

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
APP_ENV=test python -m pytest
```

## Run locally with Docker

```bash
make up
make smoke
```

## Load test

The load test uses k6. Install k6 first, then run:

```bash
make loadtest
```

## Day 1 features

- FastAPI service
- `/healthz` liveness endpoint
- `/readyz` readiness endpoint
- Postgres database
- Docker Compose local environment
- Basic tests
- Structured request logging
- Database-backed user and event endpoints

## Day 2 features

- Request ID middleware
- JSON structured logs
- Request duration logging
- Slow request warning logs
- Configurable database timeouts
- `X-Request-ID` response header
- `Server-Timing` response header
- k6 load test
- First SLO document
