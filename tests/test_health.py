import asyncio
import os
from types import SimpleNamespace

os.environ.setdefault("APP_ENV", "test")

import pytest  # noqa: E402
from fastapi import FastAPI  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

import service.app.main as main_module  # noqa: E402
from service.app.main import app  # noqa: E402

client = TestClient(app)


def test_healthz_returns_ok() -> None:
    response = client.get("/healthz")

    assert response.status_code == 200
    body = response.json()

    assert body["status"] == "ok"
    assert body["service"] == "mini-openai-infra-lab"
    assert body["environment"] == "test"


def test_readyz_returns_ok_in_test_mode() -> None:
    response = client.get("/readyz")

    assert response.status_code == 200
    body = response.json()

    assert body["status"] == "ok"
    assert body["dependencies"]["database"] == "skipped"


def test_lifespan_closes_pool_when_schema_initialization_fails(monkeypatch) -> None:
    # Fakepool simulates a DB connection pool and records whether close() was called
    class FakePool:
        def __init__(self) -> None:
            self.closed = False

        async def close(self) -> None:
            self.closed = True

    created_pools: list[FakePool] = []

    # simulates successful pool creation
    async def fake_create_pool(database_url: str) -> FakePool:
        assert database_url == "postgresql://example"
        pool = FakePool()
        created_pools.append(pool)
        return pool

    # simulates schema initialization failure
    async def fake_initialize_database(pool: FakePool) -> None:
        raise RuntimeError("schema failed")

    async def no_sleep(seconds: int) -> None:
        assert seconds == 1

    # replaces real functions and settings with our fakes for testing
    monkeypatch.setattr(
        main_module,
        "settings",
        SimpleNamespace(app_env="dev", database_url="postgresql://example"),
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
    response = client.get("/does-not-exist")
    assert response.status_code == 404
