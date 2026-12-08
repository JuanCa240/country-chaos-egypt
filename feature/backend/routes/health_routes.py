"""Rutas HTTP para verificar salud de servicios y metricas del cache Redis."""

from __future__ import annotations

from fastapi import APIRouter

from feature.backend.models.common import CacheStatsResponse, HealthResponse
from feature.backend.services.health_service import (
    obtener_estado_salud,
    obtener_metricas_cache,
)

router = APIRouter(prefix="/api", tags=["Sistema"])


@router.get("/health", response_model=HealthResponse, summary="Estado de los servicios")
def health_check() -> dict[str, object]:
    """Verifica conectividad con PostgreSQL, Redis y Neo4j."""
    return obtener_estado_salud()


@router.get("/cache/stats", response_model=CacheStatsResponse, summary="Metricas de cache Redis")
def cache_stats() -> dict[str, object]:
    """Devuelve hits, misses, consultas a base de datos e invalidaciones de Redis."""
    return obtener_metricas_cache()
