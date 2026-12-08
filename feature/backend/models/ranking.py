"""Modelos Pydantic para el historial y ranking de partidas."""

from __future__ import annotations

from pydantic import BaseModel, Field

from feature.backend.models.common import EstadoPartida, TipoAgente


class RankingItemResponse(BaseModel):
    """Representa una fila del historial y ranking de partidas."""

    id_partida: int = Field(ge=1)
    nombre_jugador: str
    nombre_enfermedad: str
    tipo_agente: TipoAgente
    estado_partida: EstadoPartida
    dia_actual: int = Field(ge=0)
    puntos_totales: int = Field(ge=0)
