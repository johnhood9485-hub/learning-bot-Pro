import pathlib
import asyncpg
from config import DATABASE_URL

pool: asyncpg.Pool | None = None

async def init():
    global pool
    pool = await asyncpg.create_pool(
        DATABASE_URL, min_size=0, max_size=3,
        max_inactive_connection_lifetime=60, statement_cache_size=0)
    sql = (pathlib.Path(__file__).parent / "schema.sql").read_text()
    async with pool.acquire() as c:
        await c.execute(sql)

async def close():
    if pool:
        await pool.close()
