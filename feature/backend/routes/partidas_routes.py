"""Rutas HTTP para crear, simular, mutar y consultar partidas."""

from __future__ import annotations

from fastapi import APIRouter, Query, Response, status

from feature.backend.models.catalogo import MutacionItemResponse
from feature.backend.models.partida import (
    AvanzarDiaRequest,
    ComprarMutacionRequest,
    CrearPartidaRequest,
    EstadoJuegoResponse,
    EvolucionEnfermedadResponse,
    FinalizarPartidaRequest,
    HistorialPartidaResponse,
    MutacionAdquiridaResponse,
    NoticiaResponse,
    PartidaResumenResponse,
    ResumenFinalPartidaResponse,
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

router = APIRouter(prefix="/api/partidas", tags=["Partidas y Simulacion"])


@router.post(
    "",
    response_model=EstadoJuegoResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Crear e iniciar nueva partida",
)
def crear_partida(payload: CrearPartidaRequest) -> dict[str, object]:
    """Registra jugador, enfermedad, partida y su dia 0 inicial."""
    return crear_nueva_partida(
        nombre_jugador=payload.nombre_jugador,
        nombre_enfermedad=payload.nombre_enfermedad,
        tipo_agente=payload.tipo_agente,
        ciudad_paciente_cero=payload.ciudad_paciente_cero,
    )


@router.get("", response_model=list[PartidaResumenResponse], summary="Listar partidas")
def listar_partidas(
    id_jugador: int | None = Query(default=None, ge=1),
    estado_partida: str | None = Query(default=None),
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
) -> list[dict[str, object]]:
    """Lista partidas registradas con filtros opcionales."""
    return listar_partidas_registradas(
        id_jugador=id_jugador,
        estado_partida=estado_partida,
        limit=limit,
        offset=offset,
    )


@router.get(
    "/{id_partida}",
    response_model=EstadoJuegoResponse,
    summary="Obtener estado actual de la partida",
)
def detalle_partida(id_partida: int) -> dict[str, object]:
    """Devuelve el estado completo en vivo de una partida."""
    return obtener_estado_partida(id_partida)


@router.get(
    "/{id_partida}/estado",
    response_model=EstadoJuegoResponse,
    summary="Consultar estado vivo de la partida",
)
def estado_partida(id_partida: int) -> dict[str, object]:
    """Devuelve indicadores globales, ciudades, rutas, mutaciones y noticias."""
    return obtener_estado_partida(id_partida)


@router.post(
    "/{id_partida}/avanzar-dia",
    response_model=EstadoJuegoResponse,
    summary="Avanzar uno o varios dias de simulacion",
)
def avanzar_dia(
    id_partida: int,
    payload: AvanzarDiaRequest | None = None,
) -> dict[str, object]:
    """Ejecuta el motor de simulacion y respuesta autonoma del pais."""
    dias = payload.dias if payload is not None else 1
    return avanzar_turnos_partida(id_partida=id_partida, dias=dias)


@router.get(
    "/{id_partida}/mutaciones",
    response_model=list[MutacionItemResponse],
    summary="Consultar arbol de mutaciones de la partida",
)
def listar_mutaciones_de_partida(
    id_partida: int,
    response: Response,
) -> list[dict[str, object]]:
    """Devuelve las mutaciones disponibles, adquiridas y bloqueadas de la partida."""
    datos, meta = obtener_mutaciones_partida(id_partida)
    response.headers["X-Cache-Hit"] = str(bool(meta.get("hit", False))).lower()
    response.headers["X-Cache-Source"] = str(meta.get("source", "unknown"))
    response.headers["X-Cache-Elapsed-Ms"] = str(meta.get("elapsed_ms", 0))
    return datos


@router.get(
    "/{id_partida}/evolucion",
    response_model=EvolucionEnfermedadResponse,
    summary="Consultar grafo de evolucion de la enfermedad en Neo4j",
)
def evolucion_partida(id_partida: int) -> dict[str, object]:
    """Devuelve las mutaciones adquiridas en orden y la cadena de contagio."""
    return obtener_evolucion_partida(id_partida)


@router.post(
    "/{id_partida}/mutaciones",
    response_model=MutacionAdquiridaResponse,
    summary="Adquirir una mutacion en la partida",
)
def comprar_mutacion(
    id_partida: int,
    payload: ComprarMutacionRequest,
) -> dict[str, object]:
    """Descuenta puntos y aplica la mutacion elegida a la enfermedad activa."""
    return comprar_mutacion_partida(id_partida=id_partida, id_mutacion=payload.id_mutacion)


@router.get(
    "/{id_partida}/noticias",
    response_model=list[NoticiaResponse],
    summary="Listar noticias de la partida",
)
def listar_noticias(
    id_partida: int,
    response: Response,
    dia: int | None = Query(default=None, ge=0),
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
) -> list[dict[str, object]]:
    """Devuelve el feed de noticias y eventos del pais para la partida."""
    noticias, meta = obtener_noticias_partida(
        id_partida=id_partida,
        dia=dia,
        limit=limit,
        offset=offset,
    )
    response.headers["X-Cache-Hit"] = str(bool(meta.get("hit", False))).lower()
    response.headers["X-Cache-Source"] = str(meta.get("source", "unknown"))
    response.headers["X-Cache-Elapsed-Ms"] = str(meta.get("elapsed_ms", 0))
    return noticias


@router.get(
    "/{id_partida}/historial",
    response_model=HistorialPartidaResponse,
    summary="Consultar historial diario de la partida",
)
def historial_partida(
    id_partida: int,
    dia: int | None = Query(default=None, ge=0),
) -> dict[str, object]:
    """Devuelve la evolucion global por dia y el estado por ciudad de un dia."""
    return obtener_historial_partida(id_partida=id_partida, dia=dia)


@router.get(
    "/{id_partida}/resumen-final",
    response_model=ResumenFinalPartidaResponse,
    summary="Obtener resumen final de la partida",
)
def resumen_final(id_partida: int) -> dict[str, object]:
    """Devuelve los indicadores consolidados para la pantalla de fin de partida."""
    return obtener_resumen_final_partida(id_partida)


@router.post(
    "/{id_partida}/finalizar",
    response_model=ResumenFinalPartidaResponse,
    summary="Finalizar manualmente una partida activa",
)
def finalizar_partida(
    id_partida: int,
    payload: FinalizarPartidaRequest,
) -> dict[str, object]:
    """Marca la partida como VICTORIA o DERROTA y retorna su resumen final."""
    return finalizar_partida_manual(
        id_partida=id_partida,
        estado_final=payload.estado_final,
    )


@router.delete(
    "/{id_partida}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Eliminar una partida y sus registros asociados",
)
def eliminar_partida(id_partida: int) -> Response:
    """Borra la partida junto con sus historiales, noticias y cache."""
    eliminar_partida_registrada(id_partida)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
