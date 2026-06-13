# PLANS.md

Living plan for the mini OpenAI infra lab.

## Current Baseline

The repository contains a small FastAPI service with:

- `/healthz` liveness endpoint.
- `/readyz` readiness endpoint.
- `/version` service metadata endpoint.
- PostgreSQL-backed users and events.
- Docker Compose local environment.
- Basic pytest coverage.
- Early JSON logging and request context work.
- Placeholder docs/load-test areas for Day 2 work.

## Guiding Principle

Improve one production concern at a time. Each day should leave the service more correct, more observable, or easier to operate without making the architecture much larger.

## Day 2 Focus: Observability And Reliability

- Wire `configure_logging()` into app startup if it is not already active.
- Ensure every request log includes method, path, status code, duration, and request ID.
- Add or finish request ID middleware using `ContextVar`.
- Add tests for `/version`, unknown route behavior, and request ID/logging behavior where practical.
- Fill in `docs/slo.md` with a simple first SLO: availability target, latency target, measurement notes, and known limitations.
- Add a small load test script that hits `/healthz`, `/readyz`, `/version`, and one user flow.

## Day 3 Focus: Database Confidence

- Add focused tests for user upsert, user lookup, missing user, event creation, and validation errors.
- Add one real Postgres integration path using Docker Compose or a clearly documented local workflow.
- Confirm JSONB event properties return as an object, not an encoded JSON string.
- Keep schema setup simple, but document that real migrations are future work.

## Day 4 Focus: Operational Hygiene

- Improve README with local run, Docker run, smoke test, and troubleshooting sections.
- Document common failure modes: Docker daemon not running, Postgres port conflict, missing virtualenv dependencies.
- Review Dockerfile for low-risk hardening: non-root user, pinned base image variant, and clear `.dockerignore`.
- Keep Compose local-only credentials clearly marked as local development defaults.

## Day 5 Focus: Release And Maintenance Basics

- Add a small changelog or release notes section.
- Add a simple GitHub Actions workflow for tests and lint if desired.
- Decide whether app version should come from `pyproject.toml` or stay manually set in `main.py`.
- Tighten comments that are now obvious and keep comments that explain infra concepts.

## Backlog

- Split route handlers from `main.py` only when the file becomes hard to navigate.
- Make database pool settings configurable.
- Add safer readiness responses that log detailed errors but return generic client messages.
- Add basic metrics later, after logs and SLO docs are stable.
- Consider real migrations later, after schema changes become frequent.

## Explicitly Not Yet

- No Redis.
- No Kubernetes.
- No queues.
- No distributed tracing.
- No cloud deployment automation.
- No major framework or architecture rewrite.
