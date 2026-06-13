# AGENTS.md

Guidance for coding agents working in this repository.

## Project Context

This is a small infrastructure learning lab, not a production platform. The goal is to practice production systems fundamentals with a simple FastAPI service, PostgreSQL, Docker Compose, health/readiness checks, structured logs, basic tests, and lightweight load testing.

Prefer clear, boring changes over large architecture moves. Keep the project understandable for a new engineer learning infra step by step.

## Working Rules

- Read the relevant files before editing.
- Keep changes minimal and scoped to the requested day or topic.
- Do not add Redis, Kubernetes, queues, service meshes, distributed tracing, or cloud infrastructure unless the user explicitly asks for future planning.
- Do not rewrite the app structure unless the existing file has become genuinely hard to maintain.
- Preserve local learning comments when they help explain concepts, but avoid adding long comments that restate obvious code.
- Do not commit generated files, virtualenvs, caches, or local database state.

## Useful Commands

Use the local virtualenv when available:

```bash
.venv/bin/python -m pytest
```

Standard project commands:

```bash
make install
make test
make lint
make format
make up
make down
make reset
make logs
make smoke
```

If `python` is not on PATH, prefer `.venv/bin/python` or `python3` based on the user's environment.

## Code Style

- Python version target: 3.11+.
- Keep FastAPI handlers async.
- Use `asyncpg` directly for database access.
- Keep request/response models small and close to the route code until there is enough complexity to justify extraction.
- Use parameterized SQL placeholders with `asyncpg`; do not build SQL with string interpolation.
- Keep app configuration in `service/app/config.py`.
- Keep database schema setup in `service/app/schema.sql` and `service/app/db.py`.
- Keep observability code simple: JSON logs, request IDs, request duration, health/readiness status.

## Testing Expectations

For any behavior change, add or update focused tests. Prefer fast tests that do not require Docker unless the change specifically affects real PostgreSQL behavior.

Current test mode uses:

```bash
APP_ENV=test
```

In test mode, the app skips real database pool creation. If testing DB lifecycle behavior, use fakes and monkeypatching rather than requiring a live database.

## Operational Boundaries

This lab currently runs locally with Docker Compose. Treat Docker Compose as the main operational environment.

Good near-term infra work:

- Better readiness and startup behavior.
- Clearer JSON logs and request IDs.
- Basic SLO documentation.
- Small load tests.
- Safer Docker and dependency hygiene.
- Focused integration tests.

Out of scope for now:

- Kubernetes manifests.
- Redis or caching layers.
- Background queues.
- Distributed tracing.
- Multi-service decomposition.
- Cloud deployment automation.

## Review Priorities

When reviewing changes, prioritize:

1. Correctness and failure behavior.
2. Test coverage for changed behavior.
3. Operational clarity.
4. Observability usefulness.
5. Simplicity and maintainability.

Avoid optimizing for scale before the basic service behavior is reliable and observable.
