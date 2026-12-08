"""PostgreSQL connection and transaction management using psycopg."""

from __future__ import annotations

import os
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


def get_postgres_config() -> dict[str, Any]:
    """Load PostgreSQL connection parameters from environment variables."""
    load_dotenv(dotenv_path=_ENV_FILE, override=False)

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


def get_connection() -> psycopg.Connection[dict[str, Any]]:
    """Create a new PostgreSQL connection returning rows as dictionaries."""
    config = get_postgres_config()
    return psycopg.connect(**config, row_factory=dict_row)


@contextmanager
def managed_connection(
    conn: psycopg.Connection[Any] | None = None,
) -> Iterator[psycopg.Connection[Any]]:
    """Reuse an external connection or open a short-lived transactional connection.

    - If ``conn`` is passed, the caller owns its transaction and lifecycle.
    - If ``conn`` is None, opens a new connection, wraps execution in a transaction
      (commit on success, rollback on error), and closes the connection on exit.
    """
    if conn is not None:
        yield conn
        return

    with get_connection() as new_conn:
        with new_conn.transaction():
            yield new_conn


@contextmanager
def transaction(
    conn: psycopg.Connection[Any] | None = None,
) -> Iterator[psycopg.Connection[Any]]:
    """Execute multiple repository operations atomically in a single transaction.

    Supports nested transactions (savepoints) if an active connection is supplied.
    """
    if conn is not None:
        with conn.transaction():
            yield conn
        return

    with get_connection() as new_conn:
        with new_conn.transaction():
            yield new_conn


def check_connection() -> bool:
    """Verify that PostgreSQL is reachable with the configured credentials."""
    with get_connection() as conn:
        with conn.cursor(row_factory=dict_row) as cur:
            cur.execute("SELECT 1 AS ok")
            row = cur.fetchone()
            return bool(row and row["ok"] == 1)
