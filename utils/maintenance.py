from db import pool as P
from config import HISTORY_DAYS, HISTORY_KEEP

async def cleanup(keep: int = HISTORY_KEEP):
    a = await P.pool.execute(
        "DELETE FROM history WHERE created_at < now() - make_interval(days => $1)", HISTORY_DAYS)
    b = await P.pool.execute(
        """DELETE FROM history WHERE id IN (
             SELECT id FROM (SELECT id, row_number() OVER
               (PARTITION BY discord_id ORDER BY created_at DESC) rn FROM history) t
             WHERE rn > $1)""", keep)
    c = await P.pool.execute("DELETE FROM usage_daily WHERE day < current_date - 7")
    d = await P.pool.execute(
        "DELETE FROM teacher_requests WHERE status<>'pending' AND created_at < now() - interval '30 days'")
    return " | ".join([a, b, c, d])

async def db_size_mb() -> float:
    return await P.pool.fetchval("SELECT pg_database_size(current_database())") / 1048576

async def table_counts():
    out = []
    for t in ("guild_settings", "students", "teacher_requests", "users", "history", "usage_daily"):
        out.append((t, await P.pool.fetchval(f"SELECT count(*) FROM {t}")))
    return out