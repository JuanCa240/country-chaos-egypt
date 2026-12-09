"""Exportaciones del paquete de servicios de coordinacion del backend."""

from feature.backend.services.cache_provider import get_cache_service, get_game_cache_service
from feature.backend.services.catalogo_service import (
    listar_agentes_catalogo,
    listar_ciudades_catalogo,
    listar_mutaciones_catalogo,
    listar_rutas_catalogo,
)
from feature.backend.services.exceptions import (
    BackendError,
    ConflictError,
    NotFoundError,
    ServiceUnavailableError,
    ValidationDomainError,
)
from feature.backend.services.health_service import (
    obtener_estado_salud,
    obtener_metricas_cache,
)
from feature.backend.services.partida_service import (
    avanzar_turnos_partida,
    comprar_mutacion_partida,
    crear_nueva_partida,
    eliminar_partida_registrada,
    finalizar_partida_manual,
    listar_partidas_registradas,
    obtener_estado_partida,
    obtener_evolucion_partida,
    obtener_historial_partida,
    obtener_mutaciones_partida,
    obtener_noticias_partida,
    obtener_resumen_final_partida,
)
from feature.backend.services.ranking_service import (
    consultar_historial_ranking,
    consultar_ranking_por_partida,
)

__all__ = [
    "BackendError",
    "NotFoundError",
    "ValidationDomainError",
    "ConflictError",
    "ServiceUnavailableError",
    "get_cache_service",
    "get_game_cache_service",
    "obtener_estado_salud",
    "obtener_metricas_cache",
    "consultar_historial_ranking",
    "consultar_ranking_por_partida",
    "listar_agentes_catalogo",
    "listar_ciudades_catalogo",
    "listar_rutas_catalogo",
    "listar_mutaciones_catalogo",
    "crear_nueva_partida",
    "listar_partidas_registradas",
    "obtener_estado_partida",
    "obtener_evolucion_partida",
    "avanzar_turnos_partida",
    "obtener_mutaciones_partida",
    "comprar_mutacion_partida",
    "obtener_noticias_partida",
    "obtener_historial_partida",
    "obtener_resumen_final_partida",
    "finalizar_partida_manual",
    "eliminar_partida_registrada",
]
