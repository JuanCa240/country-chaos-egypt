"""Rutas HTTP para consultar los catalogos del juego."""

from __future__ import annotations

from fastapi import APIRouter, Response

from feature.backend.models.catalogo import (
    AgenteCatalogoResponse,
    CiudadCatalogoResponse,
    MutacionItemResponse,
    RutaResponse,
)
from feature.backend.services.catalogo_service import (
    listar_agentes_catalogo,
    listar_ciudades_catalogo,
    listar_mutaciones_catalogo,
    listar_rutas_catalogo,
)

router = APIRouter(prefix="/api/catalogo", tags=["Catalogo"])


def _adjuntar_headers_cache(response: Response, meta: dict[str, object]) -> None:
    """Agrega cabeceras informativas sobre el origen y tiempo de lectura del cache."""
    response.headers["X-Cache-Hit"] = str(bool(meta.get("hit", False))).lower()
    response.headers["X-Cache-Source"] = str(meta.get("source", "unknown"))
    response.headers["X-Cache-Elapsed-Ms"] = str(meta.get("elapsed_ms", 0))


@router.get("/agentes", response_model=list[AgenteCatalogoResponse], summary="Listar agentes")
def obtener_agentes(response: Response) -> list[dict[str, object]]:
    """Devuelve los cuatro tipos de agentes y sus estadisticas base."""
    datos, meta = listar_agentes_catalogo()
    _adjuntar_headers_cache(response, meta)
    return datos


@router.get("/ciudades", response_model=list[CiudadCatalogoResponse], summary="Listar ciudades")
def obtener_ciudades(response: Response) -> list[dict[str, object]]:
    """Devuelve las ciudades de Egipto con sus coordenadas y atributos."""
    datos, meta = listar_ciudades_catalogo()
    _adjuntar_headers_cache(response, meta)
    return datos


@router.get("/rutas", response_model=list[RutaResponse], summary="Listar rutas base")
def obtener_rutas(response: Response) -> list[dict[str, object]]:
    """Devuelve las conexiones de transporte entre las ciudades de Egipto."""
    datos, meta = listar_rutas_catalogo()
    _adjuntar_headers_cache(response, meta)
    return datos


@router.get(
    "/mutaciones/{tipo_agente}",
    response_model=list[MutacionItemResponse],
    summary="Listar arbol de mutaciones por agente",
)
def obtener_mutaciones_por_agente(
    tipo_agente: str,
    response: Response,
) -> list[dict[str, object]]:
    """Devuelve el catalogo base de mutaciones del agente solicitado."""
    datos, meta = listar_mutaciones_catalogo(tipo_agente)
    _adjuntar_headers_cache(response, meta)
    return datos
