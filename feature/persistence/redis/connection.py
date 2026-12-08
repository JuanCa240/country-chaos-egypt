"""Conexión a Redis usando la librería `redis` y variables de entorno de `.env`.

Configura ``decode_responses=True``, timeouts cortos y verificación segura de salud
para que una caída de Redis nunca bloquee las consultas hacia PostgreSQL.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import redis
from dotenv import load_dotenv
from redis.backoff import NoBackoff
from redis.exceptions import RedisError
from redis.retry import Retry

_PROJECT_ROOT = Path(__file__).resolve().parents[3]
_ENV_FILE = _PROJECT_ROOT / ".env"
load_dotenv(dotenv_path=_ENV_FILE, override=False)

DEFAULT_SOCKET_TIMEOUT = 1.0
DEFAULT_SOCKET_CONNECT_TIMEOUT = 1.0

_shared_client: redis.Redis | None = None


def get_redis_config() -> dict[str, Any]:
    """Carga los parámetros de conexión a Redis desde `.env`."""
    load_dotenv(dotenv_path=_ENV_FILE, override=False)

    host = os.getenv("REDIS_HOST", "localhost")
    port_raw = os.getenv("REDIS_PORT", "6379")
    db_raw = os.getenv("REDIS_DB", "0")
    password = os.getenv("REDIS_PASSWORD") or None

    try:
        port = int(port_raw)
    except ValueError as exc:
        raise ValueError(f"REDIS_PORT debe ser un entero válido, recibido: {port_raw!r}") from exc

    try:
        db = int(db_raw)
    except ValueError as exc:
        raise ValueError(f"REDIS_DB debe ser un entero válido, recibido: {db_raw!r}") from exc

    return {
        "host": host,
        "port": port,
        "db": db,
        "password": password,
    }


def get_redis_client(
    host: str | None = None,
    port: int | None = None,
    db: int | None = None,
    password: str | None = None,
    socket_timeout: float = DEFAULT_SOCKET_TIMEOUT,
    socket_connect_timeout: float = DEFAULT_SOCKET_CONNECT_TIMEOUT,
) -> redis.Redis:
    """Crea un cliente Redis con ``decode_responses=True`` y timeouts cortos."""
    config = get_redis_config()
    return redis.Redis(
        host=config["host"] if host is None else host,
        port=config["port"] if port is None else port,
        db=config["db"] if db is None else db,
        password=config["password"] if password is None else password,
        decode_responses=True,
        socket_timeout=socket_timeout,
        socket_connect_timeout=socket_connect_timeout,
        retry=Retry(NoBackoff(), 0),
    )


def get_shared_redis_client() -> redis.Redis:
    """Retorna un cliente Redis compartido respaldado por su ConnectionPool."""
    global _shared_client
    if _shared_client is None:
        _shared_client = get_redis_client()
    return _shared_client


def reset_shared_redis_client() -> None:
    """Cierra y reinicia el cliente Redis compartido (útil para pruebas o reconexión)."""
    global _shared_client
    if _shared_client is not None:
        try:
            _shared_client.close()
        except (RedisError, OSError):
            pass
        _shared_client = None


def check_redis_connection(client: redis.Redis | None = None) -> bool:
    """Verifica conectividad con Redis sin propagar excepciones si está caído."""
    active_client = client if client is not None else get_shared_redis_client()
    try:
        return bool(active_client.ping())
    except (RedisError, OSError):
        return False


def get_safe_redis_client(client: redis.Redis | None = None) -> redis.Redis | None:
    """Retorna un cliente Redis disponible o ``None`` si Redis no responde.

    Permite implementar degradación segura (fallback a PostgreSQL) sin lanzar
    excepciones de red cuando el contenedor de Redis está detenido o inaccesible.
    """
    active_client = client if client is not None else get_shared_redis_client()
    return active_client if check_redis_connection(active_client) else None
