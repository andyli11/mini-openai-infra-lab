# mini-openai-infra-lab

A small infrastructure learning lab for practicing production systems fundamentals.

## Day 1 features

- FastAPI service
- `/healthz` liveness endpoint
- `/readyz` readiness endpoint
- Postgres database
- Docker Compose local environment
- Basic tests
- Structured request logging
- Database-backed user and event endpoints

## Run locally with Python

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
APP_ENV=test python -m pytest
```
