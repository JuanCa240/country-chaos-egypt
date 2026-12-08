"""Verificacion de conectividad de servicios y metricas del cache Redis."""

from __future__ import annotations

from typing import Any

from neo4j import GraphDatabase

from feature.backend.config.settings import get_settings
from feature.backend.services.cache_provider import get_cache_service
from feature.persistence.postgres.connection import check_connection as check_postgres_connection
from feature.persistence.redis.connection import check_redis_connection


def _check_postgres() -> dict[str, Any]:
    """Comprueba conectividad con PostgreSQL."""
    try:
        ok = check_postgres_connection()
        return {"ok": ok, "detail": "connected" if ok else "unreachable"}
    except Exception as exc:
        return {"ok": False, "detail": f"{type(exc).__name__}: {exc}"}


def _check_redis() -> dict[str, Any]:
    """Comprueba conectividad con Redis."""
    ok = check_redis_connection()
    return {"ok": ok, "detail": "connected" if ok else "unreachable"}


def _check_neo4j() -> dict[str, Any]:
    """Comprueba conectividad con Neo4j usando la configuracion del entorno."""
    settings = get_settings()
    driver = None
    try:
        driver = GraphDatabase.driver(
            settings.neo4j_uri,
            auth=(settings.neo4j_user, settings.neo4j_password),
            connection_timeout=2.0,
        )
        driver.verify_connectivity()
        return {"ok": True, "detail": "connected"}
    except Exception as exc:
        return {"ok": False, "detail": f"{type(exc).__name__}: {exc}"}
    finally:
        if driver is not None:
            driver.close()


def obtener_estado_salud() -> dict[str, Any]:
    """Evalua la disponibilidad de PostgreSQL, Redis y Neo4j."""
    services = {
        "postgres": _check_postgres(),
        "redis": _check_redis(),
        "neo4j": _check_neo4j(),
    }
    status = "ok" if all(item["ok"] for item in services.values()) else "degraded"
    return {"status": status, "services": services}


def obtener_metricas_cache() -> dict[str, Any]:
    """Calcula el resumen de hits, misses, errores e invalidaciones en Redis."""
    stats = get_cache_service().stats.to_dict()
    total_lecturas = stats["hits"] + stats["misses"]
    hit_ratio = round(stats["hits"] / total_lecturas, 4) if total_lecturas > 0 else 0.0
    return {**stats, "hit_ratio": hit_ratio}
