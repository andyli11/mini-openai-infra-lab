import asyncio
import os
from types import SimpleNamespace

os.environ.setdefault("APP_ENV", "test")

import pytest  # noqa: E402
from fastapi import FastAPI  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

import service.app.main as main_module  # noqa: E402
from service.app.config import _float_env  # noqa: E402
from service.app.main import app  # noqa: E402

client = TestClient(app)


# check if the service is alive
def test_healthz_returns_ok() -> None:
    response = client.get("/healthz")

    assert response.status_code == 200
    body = response.json()

    assert body["status"] == "ok"
    assert body["service"] == "mini-openai-infra-lab"
    assert body["environment"] == "test"


# check ready to receive traffic
def test_readyz_returns_ok_in_test_mode() -> None:
    response = client.get("/readyz")

    assert response.status_code == 200
    body = response.json()

    assert body["status"] == "ok"
    assert body["dependencies"]["database"] == "skipped"


# check ready to receive traffic in non-test mode
def test_request_id_is_generated_when_missing() -> None:
    response = client.get("/healthz")

    assert response.status_code == 200
    assert response.headers.get("X-Request-ID")
    assert response.headers.get("Server-Timing")


def test_request_id_is_propagated_when_provided() -> None:
    response = client.get(
        "/healthz",
        headers={
            "X-Request-ID": "day2-test-request-id",
        },
    )

    assert response.status_code == 200
    assert response.headers["X-Request-ID"] == "day2-test-request-id"


def test_version_returns_service_metadata() -> None:
    response = client.get("/version")

    assert response.status_code == 200
    body = response.json()

    assert body["service"] == "mini-openai-infra-lab"
    assert body["version"] == "0.2.0"
    assert body["environment"] == "test"


def test_debug_sleep_rejects_large_sleep() -> None:
    response = client.get(
        "/debug/sleep/6000",
        headers={
            "X-Request-ID": "debug-sleep-too-large",
        },
    )

    assert response.status_code == 400
    assert response.headers["X-Request-ID"] == "debug-sleep-too-large"


def test_lifespan_closes_pool_when_schema_initialization_fails(monkeypatch) -> None:
    # Fakepool simulates a DB connection pool and records whether close() was called
    class FakePool:
        def __init__(self) -> None:
            self.closed = False

        async def close(self) -> None:
            self.closed = True

    created_pools: list[FakePool] = []

    # simulates successful pool creation
    async def fake_create_pool(
        database_url: str, command_timeout_seconds: float
    ) -> FakePool:
        assert database_url == "postgresql://example"
        assert command_timeout_seconds == 2.0
        pool = FakePool()
        created_pools.append(pool)
        return pool

    # simulates schema initialization failure
    async def fake_initialize_database(
        pool: FakePool,
        acquire_timeout_seconds: float,
        command_timeout_seconds: float,
    ) -> None:
        assert acquire_timeout_seconds == 2.0
        assert command_timeout_seconds == 2.0
        raise RuntimeError("schema failed")

    async def no_sleep(seconds: int) -> None:
        assert seconds == 1

    # replaces real functions and settings with our fakes for testing
    monkeypatch.setattr(
        main_module,
        "settings",
        SimpleNamespace(
            app_env="dev",
            database_url="postgresql://example",
            database_connect_timeout_seconds=5.0,
            database_acquire_timeout_seconds=2.0,
            database_query_timeout_seconds=2.0,
        ),
    )
    monkeypatch.setattr(main_module, "create_pool", fake_create_pool)
    monkeypatch.setattr(main_module, "initialize_database", fake_initialize_database)
    monkeypatch.setattr(main_module.asyncio, "sleep", no_sleep)

    async def run_lifespan() -> None:
        test_app = FastAPI()

        with pytest.raises(RuntimeError, match="could not initialize database"):
            async with main_module.lifespan(test_app):
                pass

        assert test_app.state.db_pool is None

    asyncio.run(run_lifespan())

    assert len(created_pools) == 10
    assert all(pool.closed for pool in created_pools)


def test_unknown_route_returns_404() -> None:
    response = client.get(
        "/does-not-exist",
        headers={
            "X-Request-ID": "missing-route",
        },
    )

    assert response.status_code == 404
    assert response.headers["X-Request-ID"] == "missing-route"


def test_float_env_rejects_non_positive_values(monkeypatch) -> None:
    monkeypatch.setenv("EXAMPLE_TIMEOUT_SECONDS", "0")

    with pytest.raises(ValueError, match="must be greater than 0"):
        _float_env("EXAMPLE_TIMEOUT_SECONDS", 1.0)
