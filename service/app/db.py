"""
DB operations are I/O-bound. Most time is spent waiting for network communication, PostgreSQL processing, and connection establishment. Async/await allows the server to handle many concurrent requests. FastAPI is built around asynchronous request handling.
"""

from pathlib import Path

# talking to PostgreSQL asynchronously
import asyncpg

SCHEMA_PATH = Path(__file__).with_name("schema.sql")


# create pool of PostgreSQL connections
# opens 1-5 reusable DB connections with 5s timeout
# instead of opening a new connection for each request, we can reuse existing connections from the pool
# async means that the function can be paused and resumed later (useful for I/O-bound DB queries)
async def create_pool(
    database_url: str,
    command_timeout_seconds: float,
) -> asyncpg.Pool:
    return await asyncpg.create_pool(
        database_url,
        min_size=1,
        max_size=5,
        command_timeout=command_timeout_seconds,
    )


async def initialize_database(
    pool: asyncpg.Pool,
    acquire_timeout_seconds: float,
    command_timeout_seconds: float,
) -> None:
    schema = SCHEMA_PATH.read_text()
    async with pool.acquire(timeout=acquire_timeout_seconds) as conn:
        # sends SQL commands to PostgreSQL
        await conn.execute(schema, timeout=command_timeout_seconds)
