"""Servicio de consulta de catalogos (agentes, ciudades, rutas y mutaciones)."""

from __future__ import annotations

from typing import Any

from neo4j.exceptions import Neo4jError

from feature.backend.engine.graph_port import get_graph_port
from feature.backend.services.cache_provider import get_cache_service
from feature.backend.services.exceptions import ServiceUnavailableError, ValidationDomainError
from feature.persistence.postgres.repositories.enfermedades_repository import TIPOS_AGENTE_VALIDOS

# Tiempo de vida en Redis para catalogos estaticos del juego.
TTL_CATALOGO_SECONDS = 300


def listar_agentes_catalogo() -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Retorna los cuatro tipos de agentes con sus parametros base."""
    cache = get_cache_service()
    graph = get_graph_port()
    try:
        return cache.get_or_load(
            key="catalogo:agentes",
            loader=graph.listar_agentes,
            ttl_seconds=TTL_CATALOGO_SECONDS,
        )
    except (Neo4jError, OSError) as exc:
        raise ServiceUnavailableError(f"Error al consultar agentes en Neo4j: {exc}") from exc


def listar_ciudades_catalogo() -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Retorna el listado de ciudades de Egipto y sus atributos."""
    cache = get_cache_service()
    graph = get_graph_port()
    try:
        return cache.get_or_load(
            key="catalogo:ciudades",
            loader=graph.listar_ciudades,
            ttl_seconds=TTL_CATALOGO_SECONDS,
        )
    except (Neo4jError, OSError) as exc:
        raise ServiceUnavailableError(f"Error al consultar ciudades en Neo4j: {exc}") from exc


def listar_rutas_catalogo() -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Retorna las rutas base configuradas entre ciudades de Egipto."""
    cache = get_cache_service()
    graph = get_graph_port()
    try:
        return cache.get_or_load(
            key="catalogo:rutas",
            loader=lambda: graph.listar_rutas(id_partida=None),
            ttl_seconds=TTL_CATALOGO_SECONDS,
        )
    except (Neo4jError, OSError) as exc:
        raise ServiceUnavailableError(f"Error al consultar rutas en Neo4j: {exc}") from exc


def listar_mutaciones_catalogo(tipo_agente: str) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Retorna el arbol base de mutaciones disponible para un tipo de agente."""
    codigo = tipo_agente.strip().upper()
    if codigo not in TIPOS_AGENTE_VALIDOS:
        raise ValidationDomainError(
            f"tipo_agente invalido: {tipo_agente!r}. Valores permitidos: {', '.join(TIPOS_AGENTE_VALIDOS)}."
        )

    cache = get_cache_service()
    graph = get_graph_port()

    def _cargar_con_estado_inicial() -> list[dict[str, Any]]:
        mutaciones = graph.listar_mutaciones(codigo)
        resultado: list[dict[str, Any]] = []
        for mut in mutaciones:
            estado = "DISPONIBLE" if not mut.get("prerrequisitos") else "BLOQUEADA"
            resultado.append({**mut, "estado": estado})
        return resultado

    try:
        return cache.get_or_load(
            key=f"catalogo:mutaciones:{codigo.lower()}",
            loader=_cargar_con_estado_inicial,
            ttl_seconds=TTL_CATALOGO_SECONDS,
        )
    except (Neo4jError, OSError) as exc:
        raise ServiceUnavailableError(f"Error al consultar mutaciones en Neo4j: {exc}") from exc
