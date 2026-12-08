"""Servicio de coordinacion para el historial y ranking de partidas."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

import psycopg

from feature.backend.services.cache_provider import get_game_cache_service
from feature.backend.services.exceptions import (
    NotFoundError,
    ServiceUnavailableError,
    ValidationDomainError,
)
from feature.persistence.postgres.repositories.ranking_repository import (
    obtener_ranking_partida_por_id,
)


def consultar_historial_ranking(
    tipo_agente: str | None = None,
    estado_partida: str | Sequence[str] | None = None,
    limit: int | None = None,
    offset: int = 0,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Obtiene el historial y ranking aplicando cache Cache-Aside en Redis."""
    game_cache = get_game_cache_service()
    try:
        return game_cache.obtener_historial_ranking_con_meta(
            tipo_agente=tipo_agente,
            estado_partida=estado_partida,
            limit=limit,
            offset=offset,
        )
    except ValueError as exc:
        raise ValidationDomainError(str(exc)) from exc
    except psycopg.Error as exc:
        raise ServiceUnavailableError(f"Error al consultar el ranking en PostgreSQL: {exc}") from exc


def consultar_ranking_por_partida(id_partida: int) -> dict[str, Any]:
    """Obtiene la fila de ranking correspondiente a una partida especifica."""
    if id_partida <= 0:
        raise ValidationDomainError("id_partida debe ser un entero positivo.")
    try:
        fila = obtener_ranking_partida_por_id(id_partida)
    except psycopg.Error as exc:
        raise ServiceUnavailableError(f"Error al consultar la partida en PostgreSQL: {exc}") from exc

    if fila is None:
        raise NotFoundError(f"No existe una partida con id_partida={id_partida}.")
    return fila
