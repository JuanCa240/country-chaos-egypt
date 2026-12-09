"""Modelos de validacion y respuesta compartidos en la API."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

# Codigos oficiales usados en la base de datos y en la API.
TipoAgente = Literal["VIRUS", "BACTERIA", "HONGO", "PARASITO"]
EstadoPartida = Literal["ESPERANDO", "EN_CURSO", "VICTORIA", "DERROTA"]
EstadoFinalPartida = Literal["VICTORIA", "DERROTA"]
NivelAlerta = Literal["NORMAL", "VIGILANCIA", "ALERTA", "EMERGENCIA"]
CategoriaMutacion = Literal["INFECCION", "RESISTENCIA", "LETALIDAD"]
EstadoMutacion = Literal["ADQUIRIDA", "DISPONIBLE", "BLOQUEADA"]
TipoRuta = Literal["CARRETERA", "AEREO", "FLUVIAL", "MARITIMO"]
EstadoRuta = Literal["ABIERTA", "RESTRINGIDA", "CASI_CERRADA", "CERRADA"]


class ErrorResponse(BaseModel):
    """Formato estandar de respuesta para errores HTTP."""

    detail: str
    code: str = "error"


class ServiceHealthItem(BaseModel):
    """Estado individual de un servicio externo."""

    ok: bool
    detail: str


class HealthResponse(BaseModel):
    """Resumen de conectividad de la API y sus bases de datos."""

    status: Literal["ok", "degraded"]
    services: dict[str, ServiceHealthItem]


class CacheStatsResponse(BaseModel):
    """Metricas acumuladas de uso del cache Redis."""

    hits: int = Field(ge=0)
    misses: int = Field(ge=0)
    db_queries: int = Field(ge=0)
    errors: int = Field(ge=0)
    invalidations: int = Field(ge=0)
    hit_ratio: float = Field(ge=0.0, le=1.0)
