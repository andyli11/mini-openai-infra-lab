import asyncio
import json
import logging
import time
import uuid
from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI, HTTPException, Request

# pydantic validates request JSON for FastAPI
from pydantic import BaseModel, Field

from service.app.config import settings
from service.app.db import create_pool, initialize_database
from service.app.logging_config import configure_logging
from service.app.request_context import request_id_var

configure_logging()
logger = logging.getLogger("infra_lab")


class UserPayload(BaseModel):
    # pydantic will validate that "name" field is present in request JSON and is a string between 1 and 200 characters
    name: str = Field(min_length=1, max_length=200)


class EventPayload(BaseModel):
    event_type: str = Field(min_length=1, max_length=100)
    properties: dict[str, Any] = Field(default_factory=dict)


# asynccontextmanager allows us to define setup and teardown logic for the app's lifespan (startup and shutdown)
@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.db_pool = None  # initial app state

    if settings.app_env == "test":
        logger.info("starting in test mode; skipping database pool creation")
        # in test mode, we skip database initialization to speed up tests and avoid external dependencies. Tests can mock the database pool as needed.
        yield
        return

    last_error: Exception | None = None

    for attempt in range(1, 11):
        # if DB startup fails, retry
        pool = None
        try:
            logger.info(
                "creating_database_pool",
                extra={
                    "attempt": attempt,
                    "connect_timeout_seconds": settings.database_connect_timeout_seconds,
                    "acquire_timeout_seconds": settings.database_acquire_timeout_seconds,
                    "query_timeout_seconds": settings.database_query_timeout_seconds,
                },
            )
            pool = await asyncio.wait_for(
                create_pool(
                    settings.database_url,
                    settings.database_query_timeout_seconds,
                ),
                timeout=settings.database_connect_timeout_seconds,
            )
            await initialize_database(
                pool,
                settings.database_acquire_timeout_seconds,
                settings.database_query_timeout_seconds,
            )
            # pool is only published when pool creation and schema initialization succeed
            app.state.db_pool = pool
            logger.info("database_initialized")
            break
        except Exception as exc:
            # log the error and retry after a short delay
            last_error = exc
            # if we created a pool but failed to initialize the schema, we should close the pool before retrying to avoid leaking connections
            if pool is not None:
                await pool.close()
            logger.warning(
                "database_initialization_failed",
                extra={
                    "attempt": attempt,
                    "error": str(exc),
                },
            )
            await asyncio.sleep(1)

    if app.state.db_pool is None:
        raise RuntimeError(f"could not initialize database: {last_error}")

    try:
        # Before yield  -> Startup/setup phase
        # yield         -> Hand control to FastAPI
        # After yield   -> Shutdown/cleanup phase
        yield
    finally:
        # in all cases, we want to clean up the database pool on shutdown
        await app.state.db_pool.close()
        logger.info("database_pool_closed")


app = FastAPI(
    title="mini-openai-infra-lab",
    version="0.2.0",
    lifespan=lifespan,
)


# middleware is a function that runs before and/or after each request. Here we use it to log request details and duration
@app.middleware("http")
async def request_context_middleware(request: Request, call_next):
    request_id = request.headers.get("X-Request-ID", "").strip() or str(uuid.uuid4())
    token = request_id_var.set(request_id)
    start = time.perf_counter()  # record start time of the request

    try:
        # call next runs the actual request handler. We await it because it may be an async function.
        response = await call_next(request)
    except Exception:
        duration_ms = (time.perf_counter() - start) * 1000

        logger.exception(
            "request_failed",
            extra={
                "method": request.method,
                "path": request.url.path,
                "duration_ms": round(duration_ms, 2),
            },
        )
        raise
    else:
        duration_ms = (time.perf_counter() - start) * 1000
        response.headers["X-Request-ID"] = request_id
        response.headers["Server-Timing"] = f"app;dur={duration_ms:.2f}"

        log_level = (
            logging.WARNING
            if duration_ms >= settings.slow_request_threshold_ms
            else logging.INFO
        )

        logger.log(
            log_level,
            "request_complete",
            extra={
                "method": request.method,
                "path": request.url.path,
                "status_code": response.status_code,
                "duration_ms": round(duration_ms, 2),
                "slow_request_threshold_ms": settings.slow_request_threshold_ms,
            },
        )

        return response
    finally:
        request_id_var.reset(token)


def get_database_pool(request: Request):
    pool = request.app.state.db_pool

    if pool is None:
        # no logging here because this is likely to be called when the database is unavailable and we don't want to flood logs with errors in that case
        raise HTTPException(status_code=503, detail="database unavailable")

    return pool


# healthz endpoint for liveness checks by Kubernetes or other orchestrators
@app.get("/healthz")
async def healthz() -> dict[str, str]:
    return {
        "status": "ok",
        "service": settings.service_name,
        "environment": settings.app_env,
    }


# readyz endpoint for readiness checks by verifying database connection and running a simple query
@app.get("/readyz")
async def readyz(request: Request) -> dict[str, Any]:
    if settings.app_env == "test":
        return {
            "status": "ok",
            "dependencies": {
                "database": "skipped",
            },
        }

    pool = get_database_pool(request)

    try:
        async with pool.acquire(
            timeout=settings.database_acquire_timeout_seconds
        ) as conn:
            result = await conn.fetchval(
                "SELECT 1",
                timeout=settings.database_query_timeout_seconds,
            )

        if result != 1:
            raise RuntimeError("unexpected database readiness result")

        return {
            "status": "ok",
            "dependencies": {
                "database": "ok",
            },
        }
    except Exception as exc:
        logger.exception("readiness_check_failed")
        raise HTTPException(
            status_code=503, detail=f"database not ready: {exc}"
        ) from exc


@app.get("/version")
async def version() -> dict[str, str]:
    return {
        "service": settings.service_name,
        "version": app.version,
        "environment": settings.app_env,
    }


# create or update a user record in the database
@app.put("/users/{user_id}")
async def upsert_user(
    user_id: str,
    payload: UserPayload,
    request: Request,
) -> dict[str, Any]:
    pool = get_database_pool(request)

    async with pool.acquire(timeout=settings.database_acquire_timeout_seconds) as conn:
        # upsert means update + insert
        row = await conn.fetchrow(
            """
            INSERT INTO users (id, name)
            VALUES ($1, $2)
            ON CONFLICT (id)
            DO UPDATE SET name = EXCLUDED.name, updated_at = now()
            RETURNING id, name, created_at, updated_at
            """,
            user_id,
            payload.name,
            timeout=settings.database_query_timeout_seconds,
        )

    return {
        "id": row["id"],
        "name": row["name"],
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
    }


# retrieve a user record from the database by user_id
@app.get("/users/{user_id}")
async def get_user(user_id: str, request: Request) -> dict[str, Any]:
    pool = get_database_pool(request)

    async with pool.acquire(timeout=settings.database_acquire_timeout_seconds) as conn:
        row = await conn.fetchrow(
            """
            SELECT id, name, created_at, updated_at
            FROM users
            WHERE id = $1
            """,
            user_id,
            timeout=settings.database_query_timeout_seconds,
        )

    if row is None:
        raise HTTPException(status_code=404, detail="user not found")

    return {
        "id": row["id"],
        "name": row["name"],
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
    }


# create an event record in the database with event_type and properties JSON
@app.post("/events")
async def create_event(payload: EventPayload, request: Request) -> dict[str, Any]:
    pool = get_database_pool(request)

    async with pool.acquire(timeout=settings.database_acquire_timeout_seconds) as conn:
        row = await conn.fetchrow(
            """
            INSERT INTO events (event_type, properties)
            VALUES ($1, $2::jsonb)
            RETURNING id, event_type, properties, created_at
            """,
            payload.event_type,
            json.dumps(payload.properties),
            timeout=settings.database_query_timeout_seconds,
        )

    return {
        "id": row["id"],
        "event_type": row["event_type"],
        "properties": row["properties"],
        "created_at": row["created_at"],
    }


# simulate a slow request by sleeping. Only enabled in non-prod environments
@app.get("/debug/sleep/{milliseconds}")
async def debug_sleep(milliseconds: int) -> dict[str, Any]:
    if settings.app_env == "prod":
        raise HTTPException(status_code=404, detail="not found")

    if milliseconds < 0 or milliseconds > 5000:
        raise HTTPException(
            status_code=400,
            detail="milliseconds must be between 0 and 5000",
        )

    await asyncio.sleep(milliseconds / 1000)

    return {
        "slept_ms": milliseconds,
    }
