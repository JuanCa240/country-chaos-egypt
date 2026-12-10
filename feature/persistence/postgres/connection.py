"""Gestion de conexiones, pool ligero y transacciones en PostgreSQL con psycopg."""

from __future__ import annotations

import atexit
import os
import queue
import threading
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any

import psycopg
from dotenv import load_dotenv
from psycopg.rows import dict_row

_PROJECT_ROOT = Path(__file__).resolve().parents[3]
_ENV_FILE = _PROJECT_ROOT / ".env"
load_dotenv(dotenv_path=_ENV_FILE, override=False)

_POOL_MAX_SIZE = 8
_POOL_LOCK = threading.Lock()
_POOLS: dict[tuple[str, int, str, str], queue.LifoQueue[psycopg.Connection[Any]]] = {}


def get_postgres_config() -> dict[str, Any]:
    """Lee los parametros de conexion a PostgreSQL desde variables de entorno."""
    host = os.getenv("POSTGRES_HOST", "localhost")
    port_raw = os.getenv("POSTGRES_PORT", "5432")
    dbname = os.getenv("POSTGRES_DB", "country_chaos")
    user = os.getenv("POSTGRES_USER", "postgres")
    password = os.getenv("POSTGRES_PASSWORD", "")

    try:
        port = int(port_raw)
    except ValueError as exc:
        raise ValueError(f"POSTGRES_PORT debe ser un entero válido, recibido: {port_raw!r}") from exc

    return {
        "host": host,
        "port": port,
        "dbname": dbname,
        "user": user,
        "password": password,
    }


def _pool_key(config: dict[str, Any]) -> tuple[str, int, str, str]:
    """Genera una clave estable de pool segun destino y usuario."""
    return (
        str(config["host"]),
        int(config["port"]),
        str(config["dbname"]),
        str(config["user"]),
    )


def _get_pool(config: dict[str, Any]) -> queue.LifoQueue[psycopg.Connection[Any]]:
    """Obtiene o crea la cola de conexiones reutilizables para una configuracion."""
    key = _pool_key(config)
    with _POOL_LOCK:
        pool = _POOLS.get(key)
        if pool is None:
            pool = queue.LifoQueue(maxsize=_POOL_MAX_SIZE)
            _POOLS[key] = pool
        return pool


def _acquire_pooled_connection() -> tuple[psycopg.Connection[dict[str, Any]], queue.LifoQueue[psycopg.Connection[Any]]]:
    """Toma una conexion saludable del pool o abre una nueva si no hay disponibles."""
    config = get_postgres_config()
    pool = _get_pool(config)

    while True:
        try:
            conn = pool.get_nowait()
        except queue.Empty:
            return psycopg.connect(**config, row_factory=dict_row), pool

        if conn.closed or conn.broken:
            continue
        return conn, pool


def _release_pooled_connection(
    conn: psycopg.Connection[Any],
    pool: queue.LifoQueue[psycopg.Connection[Any]],
) -> None:
    """Limpia estado pendiente y devuelve la conexion al pool o la cierra si esta llena."""
    if conn.closed or conn.broken:
        return
    try:
        if conn.info.transaction_status != psycopg.pq.TransactionStatus.IDLE:
            conn.rollback()
        pool.put_nowait(conn)
    except (queue.Full, psycopg.Error):
        try:
            conn.close()
        except Exception:
            pass


def close_pools() -> None:
    """Cierra todas las conexiones abiertas en los pools al finalizar el proceso."""
    with _POOL_LOCK:
        for pool in _POOLS.values():
            while True:
                try:
                    conn = pool.get_nowait()
                except queue.Empty:
                    break
                try:
                    conn.close()
                except Exception:
                    pass
        _POOLS.clear()


atexit.register(close_pools)


def get_connection() -> psycopg.Connection[dict[str, Any]]:
    """Abre una conexion directa a PostgreSQL devolviendo filas como diccionarios."""
    config = get_postgres_config()
    return psycopg.connect(**config, row_factory=dict_row)


@contextmanager
def managed_connection(
    conn: psycopg.Connection[Any] | None = None,
) -> Iterator[psycopg.Connection[Any]]:
    """Reutiliza una conexion externa o toma una conexion del pool en transaccion."""
    if conn is not None:
        yield conn
        return

    pooled_conn, pool = _acquire_pooled_connection()
    try:
        with pooled_conn.transaction():
            yield pooled_conn
    finally:
        _release_pooled_connection(pooled_conn, pool)


@contextmanager
def transaction(
    conn: psycopg.Connection[Any] | None = None,
) -> Iterator[psycopg.Connection[Any]]:
    """Ejecuta varias operaciones de forma atomica dentro de una misma transaccion."""
    if conn is not None:
        with conn.transaction():
            yield conn
        return

    pooled_conn, pool = _acquire_pooled_connection()
    try:
        with pooled_conn.transaction():
            yield pooled_conn
    finally:
        _release_pooled_connection(pooled_conn, pool)


def check_connection() -> bool:
    """Verifica conectividad real contra PostgreSQL usando el pool activo."""
    with managed_connection() as conn:
        with conn.cursor(row_factory=dict_row) as cur:
            cur.execute("SELECT 1 AS ok")
            row = cur.fetchone()
            return bool(row and row["ok"] == 1)
