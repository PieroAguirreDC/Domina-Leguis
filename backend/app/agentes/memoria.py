"""Memoria compartida de los Deep Agents: un solo checkpointer de Postgres para todos."""
from functools import lru_cache

from langgraph.checkpoint.postgres import PostgresSaver
from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool

from app.config import settings


@lru_cache
def checkpointer() -> PostgresSaver:
    """Se crea la primera vez que un agente lo necesita (así el backend arranca aunque falte DATABASE_URL)."""
    if not settings.database_url:
        raise RuntimeError("Falta DATABASE_URL en el .env")
    pool = ConnectionPool(
        settings.database_url,
        min_size=1,
        max_size=4,
        check=ConnectionPool.check_connection,
        kwargs={"autocommit": True, "prepare_threshold": 0, "row_factory": dict_row},
    )
    memoria = PostgresSaver(pool)
    memoria.setup()  # crea las tablas checkpoints* la primera vez
    return memoria
