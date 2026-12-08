"""Servicio base de caché aplicando el patrón Cache-Aside sobre Redis.

Operaciones soportadas: ``GET``, ``SET`` con expiración (TTL), ``TTL``, ``DEL``
e invalidación por patrón usando ``SCAN``. Diferencia explícitamente una clave
ausente (``CACHE_MISS``) de valores vacíos válidos como ``[]`` o ``{}``, y ofrece
degradación segura (fallback a la fuente original) si Redis falla.
"""

from __future__ import annotations

import json
import logging
import time
from collections.abc import Callable
from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal
from typing import Any, TypeVar

import redis
from redis.exceptions import RedisError

from feature.persistence.redis.connection import get_shared_redis_client

logger = logging.getLogger(__name__)

T = TypeVar("T")


class _CacheMissSentinel:
    """Centinela único para distinguir MISS real de resultados vacíos ([] o {})."""

    def __repr__(self) -> str:
        return "CACHE_MISS"


CACHE_MISS = _CacheMissSentinel()


def _json_default(obj: Any) -> Any:
    if isinstance(obj, (datetime, date)):
        return obj.isoformat()
    if isinstance(obj, Decimal):
        return int(obj) if obj == int(obj) else float(obj)
    raise TypeError(f"Tipo no serializable a JSON: {type(obj).__name__}")


def normalizar_para_json(valor: Any) -> Any:
    """Normaliza recursivamente estructuras Python (ej. datetime) a tipos JSON nativos."""
    if isinstance(valor, (datetime, date)):
        return valor.isoformat()
    if isinstance(valor, Decimal):
        return int(valor) if valor == int(valor) else float(valor)
    if isinstance(valor, dict):
        return {k: normalizar_para_json(v) for k, v in valor.items()}
    if isinstance(valor, list):
        return [normalizar_para_json(item) for item in valor]
    return valor


@dataclass
class CacheStats:
    """Contadores reproducibles de comportamiento del caché."""

    hits: int = 0
    misses: int = 0
    db_queries: int = 0
    errors: int = 0
    invalidations: int = 0

    def reset(self) -> None:
        self.hits = 0
        self.misses = 0
        self.db_queries = 0
        self.errors = 0
        self.invalidations = 0

    def to_dict(self) -> dict[str, int]:
        return {
            "hits": self.hits,
            "misses": self.misses,
            "db_queries": self.db_queries,
            "errors": self.errors,
            "invalidations": self.invalidations,
        }


class CacheService:
    """Implementación reutilizable del patrón Cache-Aside con tolerancia a fallos."""

    def __init__(self, client: redis.Redis | None = None) -> None:
        self._client = client
        self.stats = CacheStats()

    @property
    def client(self) -> redis.Redis:
        if self._client is not None:
            return self._client
        return get_shared_redis_client()

    @staticmethod
    def _validar_clave(key: str) -> str:
        if not isinstance(key, str) or not key.strip():
            raise ValueError("La clave Redis debe ser un texto no vacío.")
        return key.strip()

    @staticmethod
    def _validar_ttl(ttl_seconds: int) -> int:
        if not isinstance(ttl_seconds, int) or isinstance(ttl_seconds, bool) or ttl_seconds <= 0:
            raise ValueError(
                f"ttl_seconds debe ser un entero positivo (> 0), recibido: {ttl_seconds!r}."
            )
        return ttl_seconds

    def get(self, key: str) -> Any:
        """Lee y deserializa una clave de Redis.

        Retorna ``CACHE_MISS`` si la clave no existe o si ocurre un fallo en Redis.
        Si la clave existe con valor ``[]`` o ``{}``, retorna exactamente ``[]`` o ``{}``.
        """
        clave = self._validar_clave(key)
        try:
            raw = self.client.get(clave)
        except (RedisError, OSError) as exc:
            self.stats.errors += 1
            logger.warning("Redis GET falló para '%s' (fallback a origen): %s", clave, exc)
            return CACHE_MISS

        if raw is None:
            return CACHE_MISS

        try:
            return json.loads(raw)
        except json.JSONDecodeError as exc:
            self.stats.errors += 1
            logger.warning("JSON corrupto en clave Redis '%s', tratando como MISS: %s", clave, exc)
            return CACHE_MISS

    def set(self, key: str, value: Any, ttl_seconds: int) -> bool:
        """Serializa a JSON y guarda un valor en Redis con expiración explícita (EX)."""
        clave = self._validar_clave(key)
        ttl = self._validar_ttl(ttl_seconds)
        payload = json.dumps(value, default=_json_default, ensure_ascii=False)
        try:
            return bool(self.client.set(clave, payload, ex=ttl))
        except (RedisError, OSError) as exc:
            self.stats.errors += 1
            logger.warning("Redis SET falló para '%s' (continuando sin caché): %s", clave, exc)
            return False

    def ttl(self, key: str) -> int | None:
        """Consulta el TTL restante en segundos (``-2`` ausente, ``-1`` sin expiración, ``None`` si falla Redis)."""
        clave = self._validar_clave(key)
        try:
            return int(self.client.ttl(clave))
        except (RedisError, OSError) as exc:
            self.stats.errors += 1
            logger.warning("Redis TTL falló para '%s': %s", clave, exc)
            return None

    def delete(self, *keys: str) -> int:
        """Elimina una o más claves exactas en Redis (DEL)."""
        claves_limpias = [self._validar_clave(k) for k in keys if k]
        if not claves_limpias:
            return 0
        try:
            eliminadas = int(self.client.delete(*claves_limpias))
            self.stats.invalidations += eliminadas
            return eliminadas
        except (RedisError, OSError) as exc:
            self.stats.errors += 1
            logger.warning("Redis DEL falló para %s: %s", claves_limpias, exc)
            return 0

    def delete_by_pattern(self, pattern: str) -> int:
        """Invalida claves por patrón usando ``SCAN`` (no bloqueante) + ``DEL``."""
        patron = self._validar_clave(pattern)
        eliminadas = 0
        try:
            lote: list[str] = []
            for key in self.client.scan_iter(match=patron, count=100):
                lote.append(key)
                if len(lote) >= 100:
                    eliminadas += int(self.client.delete(*lote))
                    lote.clear()
            if lote:
                eliminadas += int(self.client.delete(*lote))
            self.stats.invalidations += eliminadas
            return eliminadas
        except (RedisError, OSError) as exc:
            self.stats.errors += 1
            logger.warning("Redis SCAN/DEL falló para patrón '%s': %s", patron, exc)
            return 0

    def get_or_load(
        self,
        key: str,
        loader: Callable[[], T],
        ttl_seconds: int,
        *,
        cache_none: bool = False,
        normalize_json: bool = True,
    ) -> tuple[T, dict[str, Any]]:
        """Ejecuta el flujo completo Cache-Aside y retorna ``(dato, metadata)``.

        1. Intenta leer de Redis (``GET``).
        2. Si existe (incluyendo ``[]`` o ``{}``), retorna HIT inmediato desde Redis.
        3. Si hay MISS o error de Redis, consulta la fuente original (``loader``),
           intenta guardar el resultado con TTL y retorna el dato sin interrumpir el flujo.
        """
        clave = self._validar_clave(key)
        ttl = self._validar_ttl(ttl_seconds)
        inicio = time.perf_counter()

        redis_fallo = False
        try:
            raw = self.client.get(clave)
        except (RedisError, OSError) as exc:
            redis_fallo = True
            raw = None
            self.stats.errors += 1
            logger.warning("Redis no disponible en GET '%s' -> fallback a PostgreSQL: %s", clave, exc)

        if raw is not None:
            try:
                dato_cache = json.loads(raw)
                self.stats.hits += 1
                elapsed_ms = (time.perf_counter() - inicio) * 1000.0
                return dato_cache, {
                    "hit": True,
                    "source": "redis",
                    "key": clave,
                    "elapsed_ms": round(elapsed_ms, 3),
                    "fallback": False,
                }
            except json.JSONDecodeError as exc:
                self.stats.errors += 1
                logger.warning("JSON inválido en Redis para '%s': %s", clave, exc)

        # MISS o fallback por caída de Redis -> consultar fuente original (PostgreSQL)
        self.stats.misses += 1
        self.stats.db_queries += 1
        resultado = loader()
        if normalize_json and resultado is not None:
            resultado = normalizar_para_json(resultado)

        cached = False
        if not redis_fallo and (resultado is not None or cache_none):
            cached = self.set(clave, resultado, ttl_seconds=ttl)

        elapsed_ms = (time.perf_counter() - inicio) * 1000.0
        return resultado, {
            "hit": False,
            "source": "postgres_fallback" if redis_fallo else "postgres",
            "key": clave,
            "elapsed_ms": round(elapsed_ms, 3),
            "fallback": redis_fallo,
            "cached": cached,
        }
