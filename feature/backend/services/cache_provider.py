"""Instancia compartida del servicio de cache para los modulos del backend."""

from __future__ import annotations

from feature.persistence.redis.services.cache_service import CacheService
from feature.persistence.redis.services.game_cache_service import GameCacheService

# Instancias compartidas para mantener metricas consistentes de hits y misses.
_shared_cache_service = CacheService()
_shared_game_cache_service = GameCacheService(cache=_shared_cache_service)


def get_cache_service() -> CacheService:
    """Retorna el servicio generico de cache Redis."""
    return _shared_cache_service


def get_game_cache_service() -> GameCacheService:
    """Retorna el servicio de cache de dominio del juego."""
    return _shared_game_cache_service
