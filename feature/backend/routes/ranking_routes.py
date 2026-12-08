"""Rutas HTTP para consultar el historial y ranking de partidas."""

from __future__ import annotations

from fastapi import APIRouter, Query, Response

from feature.backend.models.ranking import RankingItemResponse
from feature.backend.services.ranking_service import (
    consultar_historial_ranking,
    consultar_ranking_por_partida,
)

router = APIRouter(prefix="/api/ranking", tags=["Historial y Ranking"])


@router.get("", response_model=list[RankingItemResponse], summary="Listar historial y ranking")
def listar_ranking(
    response: Response,
    tipo_agente: str | None = Query(
        default=None,
        description="Filtro por agente: TODOS, VIRUS, BACTERIA, HONGO o PARASITO.",
    ),
    estado_partida: str | None = Query(
        default=None,
        description="Filtro por estado: TODOS, ESPERANDO, EN_CURSO, VICTORIA o DERROTA.",
    ),
    limit: int | None = Query(default=None, ge=0, le=500),
    offset: int = Query(default=0, ge=0),
) -> list[dict[str, object]]:
    """Retorna una fila por partida con sus puntos acumulados y cabeceras de cache."""
    registros, meta = consultar_historial_ranking(
        tipo_agente=tipo_agente,
        estado_partida=estado_partida,
        limit=limit,
        offset=offset,
    )
    response.headers["X-Cache-Hit"] = str(bool(meta.get("hit", False))).lower()
    response.headers["X-Cache-Source"] = str(meta.get("source", "unknown"))
    response.headers["X-Cache-Elapsed-Ms"] = str(meta.get("elapsed_ms", 0))
    return registros


@router.get(
    "/{id_partida}",
    response_model=RankingItemResponse,
    summary="Consultar ranking de una partida",
)
def detalle_ranking_partida(id_partida: int) -> dict[str, object]:
    """Retorna el resumen de ranking para una partida especifica."""
    return consultar_ranking_por_partida(id_partida)
