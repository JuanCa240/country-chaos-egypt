"""Servicio orquestador del ciclo de vida de partidas, turnos y mutaciones."""

from __future__ import annotations

from typing import Any

import psycopg

from feature.backend.engine.graph_port import get_graph_port
from feature.backend.engine.simulator import simular_dia
from feature.backend.services.cache_provider import get_game_cache_service
from feature.backend.services.exceptions import (
    ConflictError,
    NotFoundError,
    ServiceUnavailableError,
    ValidationDomainError,
)
from feature.persistence.postgres.repositories.historial_diario_ciudad_repository import (
    listar_historial_ciudades_por_dia,
)
from feature.persistence.postgres.repositories.historial_diario_global_repository import (
    listar_historial_global_por_partida,
)
from feature.persistence.postgres.repositories.partidas_repository import (
    ESTADOS_FINALES,
    listar_partidas,
)
from feature.persistence.postgres.repositories.ranking_repository import (
    obtener_ranking_partida_por_id,
)

# Cantidad inicial de personas infectadas en la ciudad paciente cero.
INFECTADOS_INICIALES_PACIENTE_CERO = 10


def _evaluar_arbol_mutaciones(
    tipo_agente: str,
    adquiridas_registros: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Calcula el estado actual (ADQUIRIDA, DISPONIBLE o BLOQUEADA) de cada mutacion."""
    graph = get_graph_port()
    catalogo = graph.listar_mutaciones(tipo_agente)
    adquiridas_ids = {item["id_mutacion"] for item in adquiridas_registros}

    # Conjunto de mutaciones bloqueadas por exclusion mutua con alguna ya adquirida.
    excluidas_activas: set[str] = set()
    for mut in catalogo:
        if mut["id"] in adquiridas_ids:
            excluidas_activas.update(mut.get("excluye", []))

    resultado: list[dict[str, Any]] = []
    for mut in catalogo:
        mut_id = mut["id"]
        prereqs = mut.get("prerrequisitos", [])
        excluye = set(mut.get("excluye", []))

        if mut_id in adquiridas_ids:
            estado = "ADQUIRIDA"
        elif mut_id in excluidas_activas or bool(excluye & adquiridas_ids):
            estado = "BLOQUEADA"
        elif all(req in adquiridas_ids for req in prereqs):
            estado = "DISPONIBLE"
        else:
            estado = "BLOQUEADA"

        resultado.append({**mut, "estado": estado})
    return resultado


def _armar_ciudades_estado(
    ciudades_catalogo: list[dict[str, Any]],
    registros_dia: list[dict[str, Any]],
    ciudad_paciente_cero: str,
) -> tuple[list[dict[str, Any]], dict[str, dict[str, int]]]:
    """Combina los atributos estaticos de cada ciudad con su snapshot epidemiologico."""
    por_id = {row["ciudad_nombre"]: row for row in registros_dia}
    ciudades_respuesta: list[dict[str, Any]] = []
    mapa_simple: dict[str, dict[str, int]] = {}

    for meta in ciudades_catalogo:
        cid = meta["id"]
        poblacion_total = int(meta["poblacion_total"])
        fila = por_id.get(cid)

        if fila is not None:
            sanos = int(fila["sanos"])
            infectados = int(fila["infectados"])
            muertos = int(fila["muertos"])
            puntos_ganados = int(fila["puntos_ganados"])
        elif cid == ciudad_paciente_cero:
            infectados = min(INFECTADOS_INICIALES_PACIENTE_CERO, poblacion_total)
            sanos = poblacion_total - infectados
            muertos = 0
            puntos_ganados = 0
        else:
            sanos = poblacion_total
            infectados = 0
            muertos = 0
            puntos_ganados = 0

        mapa_simple[cid] = {
            "sanos": sanos,
            "infectados": infectados,
            "muertos": muertos,
        }
        ciudades_respuesta.append(
            {
                "id": cid,
                "nombre": meta["nombre"],
                "x": meta["x"],
                "y": meta["y"],
                "poblacion": sanos + infectados + muertos,
                "sanos": sanos,
                "infectados": infectados,
                "muertos": muertos,
                "puntos_ganados": puntos_ganados,
                "clima": meta["clima"],
                "altitud": meta["altitud"],
                "higiene": meta["higiene"],
                "agua": meta["agua"],
                "hospitales": meta["hospitales"],
                "densidad": meta["densidad"],
            }
        )

    return ciudades_respuesta, mapa_simple


def crear_nueva_partida(
    *,
    nombre_jugador: str,
    nombre_enfermedad: str,
    tipo_agente: str,
    ciudad_paciente_cero: str,
) -> dict[str, Any]:
    """Crea una partida en PostgreSQL, registra su dia 0 e inicializa su grafo dinamico."""
    graph = get_graph_port()
    game_cache = get_game_cache_service()

    agente = graph.obtener_agente(tipo_agente)
    if agente is None:
        raise ValidationDomainError(f"Tipo de agente invalido: {tipo_agente!r}.")

    ciudad_cero = graph.obtener_ciudad(ciudad_paciente_cero)
    if ciudad_cero is None:
        raise ValidationDomainError(f"Ciudad paciente cero desconocida: {ciudad_paciente_cero!r}.")

    ciudades_catalogo = graph.listar_ciudades()
    ciudad_cero_id = str(ciudad_cero["id"])

    try:
        creacion = game_cache.iniciar_nueva_partida_con_invalidacion(
            nombre_jugador=nombre_jugador,
            nombre_enfermedad=nombre_enfermedad,
            tipo_agente=agente["tipo_agente"],
            ciudad_paciente_cero=ciudad_cero_id,
            estado_inicial="EN_CURSO",
            puntos_iniciales=0,
        )
        id_partida = int(creacion["partida"]["id_partida"])

        # Construye el estado inicial (dia 0) de todas las ciudades de Egipto.
        registros_dia_cero: list[dict[str, Any]] = []
        for meta in ciudades_catalogo:
            pob = int(meta["poblacion_total"])
            if meta["id"] == ciudad_cero_id:
                inf = min(INFECTADOS_INICIALES_PACIENTE_CERO, pob)
                registros_dia_cero.append(
                    {
                        "ciudad_nombre": meta["id"],
                        "sanos": pob - inf,
                        "infectados": inf,
                        "muertos": 0,
                        "puntos_ganados": 0,
                    }
                )
            else:
                registros_dia_cero.append(
                    {
                        "ciudad_nombre": meta["id"],
                        "sanos": pob,
                        "infectados": 0,
                        "muertos": 0,
                        "puntos_ganados": 0,
                    }
                )

        noticia_inicial = [
            {
                "titulo": f"Brote inicial en {ciudad_cero['nombre']}",
                "descripcion": (
                    f"El agente {nombre_enfermedad} ({agente['nombre']}) creado en el laboratorio "
                    f"de Simon aparece silenciosamente en {ciudad_cero['nombre']}."
                ),
            }
        ]

        game_cache.registrar_avance_dia_con_invalidacion(
            id_partida=id_partida,
            dia=0,
            puntos_saldo=0,
            nivel_alerta="NORMAL",
            progreso_cura=0,
            registros_ciudades=registros_dia_cero,
            noticias=noticia_inicial,
            estado_partida="EN_CURSO",
        )
    except ValueError as exc:
        raise ValidationDomainError(str(exc)) from exc
    except psycopg.Error as exc:
        raise ServiceUnavailableError(f"Error al crear la partida en PostgreSQL: {exc}") from exc

    graph.inicializar_estado_partida(id_partida, agente["tipo_agente"])
    return obtener_estado_partida(id_partida)


def listar_partidas_registradas(
    id_jugador: int | None = None,
    estado_partida: str | None = None,
    limit: int = 100,
    offset: int = 0,
) -> list[dict[str, Any]]:
    """Lista las partidas registradas con filtros opcionales."""
    try:
        return listar_partidas(
            id_jugador=id_jugador,
            estado_partida=estado_partida,
            limit=limit,
            offset=offset,
        )
    except ValueError as exc:
        raise ValidationDomainError(str(exc)) from exc
    except psycopg.Error as exc:
        raise ServiceUnavailableError(f"Error al listar partidas en PostgreSQL: {exc}") from exc


def obtener_estado_partida(id_partida: int) -> dict[str, Any]:
    """Combina persistencia relacional, cache Redis y grafo dinamico en una sola vista."""
    if id_partida <= 0:
        raise ValidationDomainError("id_partida debe ser un entero positivo.")

    graph = get_graph_port()
    game_cache = get_game_cache_service()

    try:
        detalle, _ = game_cache.obtener_detalle_partida_con_meta(id_partida)
        if detalle is None:
            raise NotFoundError(f"No existe la partida con id_partida={id_partida}.")

        dia_actual = int(detalle["dia_actual"])
        registros_dia = listar_historial_ciudades_por_dia(id_partida, dia_actual)
        totales_dia, _ = game_cache.obtener_totales_nacionales_dia_con_meta(id_partida, dia_actual)
        noticias, _ = game_cache.listar_noticias_partida_con_meta(id_partida)
    except NotFoundError:
        raise
    except psycopg.Error as exc:
        raise ServiceUnavailableError(f"Error al leer la partida en PostgreSQL: {exc}") from exc

    ciudades_catalogo = graph.listar_ciudades()
    ciudades_estado, _ = _armar_ciudades_estado(
        ciudades_catalogo=ciudades_catalogo,
        registros_dia=registros_dia,
        ciudad_paciente_cero=str(detalle["ciudad_paciente_cero"]),
    )

    # Si no existia historial para el dia, calcula totales desde el arreglo de ciudades.
    if int(totales_dia.get("ciudades_registradas", 0)) > 0:
        poblacion_total = int(totales_dia["poblacion_total"])
        sanos_total = int(totales_dia["sanos"])
        infectados_total = int(totales_dia["infectados"])
        muertos_total = int(totales_dia["muertos"])
        puntos_ganados_dia = int(totales_dia["puntos_ganados"])
    else:
        poblacion_total = sum(c["poblacion"] for c in ciudades_estado)
        sanos_total = sum(c["sanos"] for c in ciudades_estado)
        infectados_total = sum(c["infectados"] for c in ciudades_estado)
        muertos_total = sum(c["muertos"] for c in ciudades_estado)
        puntos_ganados_dia = 0

    tipo_agente = str(detalle["tipo_agente"])
    adquiridas = graph.obtener_mutaciones_adquiridas(id_partida)
    mutaciones = _evaluar_arbol_mutaciones(tipo_agente, adquiridas)
    rutas = graph.listar_rutas(id_partida=id_partida)
    cadena_contagio = graph.obtener_cadena_contagio(id_partida)

    return {
        "partida": detalle,
        "indicadores": {
            "dia_actual": dia_actual,
            "poblacion": poblacion_total,
            "sanos": sanos_total,
            "infectados": infectados_total,
            "muertos": muertos_total,
            "progreso_cura": int(detalle["progreso_cura"]),
            "puntos": int(detalle["puntos"]),
            "puntos_ganados_dia": puntos_ganados_dia,
            "nivel_alerta": str(detalle["nivel_alerta"]),
        },
        "ciudades": ciudades_estado,
        "rutas": rutas,
        "mutaciones": mutaciones,
        "noticias": noticias,
        "cadena_contagio": cadena_contagio,
    }


def avanzar_turnos_partida(id_partida: int, dias: int = 1) -> dict[str, Any]:
    """Ejecuta uno o varios dias de simulacion, actualiza el grafo y persiste en PostgreSQL."""
    if id_partida <= 0:
        raise ValidationDomainError("id_partida debe ser un entero positivo.")
    if dias < 1 or dias > 30:
        raise ValidationDomainError("dias debe estar entre 1 y 30.")

    graph = get_graph_port()
    game_cache = get_game_cache_service()

    try:
        detalle = game_cache.obtener_detalle_partida(id_partida)
        if detalle is None:
            raise NotFoundError(f"No existe la partida con id_partida={id_partida}.")
        if detalle["estado_partida"] in ESTADOS_FINALES:
            raise ConflictError(
                f"La partida {id_partida} ya finalizo con estado {detalle['estado_partida']}."
            )

        tipo_agente = str(detalle["tipo_agente"])
        agente = graph.obtener_agente(tipo_agente)
        if agente is None:
            raise ValidationDomainError(f"Agente desconocido: {tipo_agente!r}.")

        ciudades_catalogo = graph.listar_ciudades()
        dia_actual = int(detalle["dia_actual"])
        puntos_actuales = int(detalle["puntos"])
        nivel_alerta = str(detalle["nivel_alerta"])
        progreso_cura = int(detalle["progreso_cura"])

        registros_previos = listar_historial_ciudades_por_dia(id_partida, dia_actual)
        _, estados_ciudades = _armar_ciudades_estado(
            ciudades_catalogo=ciudades_catalogo,
            registros_dia=registros_previos,
            ciudad_paciente_cero=str(detalle["ciudad_paciente_cero"]),
        )

        # Obtiene los objetos completos de las mutaciones ya adquiridas.
        adquiridas_ids = {item["id_mutacion"] for item in graph.obtener_mutaciones_adquiridas(id_partida)}
        mutaciones_activas = [
            mut for mut in graph.listar_mutaciones(tipo_agente) if mut["id"] in adquiridas_ids
        ]

        for _ in range(dias):
            dia_siguiente = dia_actual + 1
            rutas_actuales = graph.listar_rutas(id_partida=id_partida)

            resultado_dia = simular_dia(
                dia_siguiente=dia_siguiente,
                agente=agente,
                mutaciones_adquiridas=mutaciones_activas,
                ciudades_catalogo=ciudades_catalogo,
                estados_ciudades_previo=estados_ciudades,
                rutas_partida=rutas_actuales,
                puntos_actuales=puntos_actuales,
                nivel_alerta_actual=nivel_alerta,
                progreso_cura_actual=progreso_cura,
            )

            game_cache.registrar_avance_dia_con_invalidacion(
                id_partida=id_partida,
                dia=dia_siguiente,
                puntos_saldo=resultado_dia["puntos_saldo"],
                nivel_alerta=resultado_dia["nivel_alerta"],
                progreso_cura=resultado_dia["progreso_cura"],
                registros_ciudades=resultado_dia["registros_ciudades"],
                noticias=resultado_dia["noticias"],
                estado_partida=resultado_dia["estado_partida"],
            )

            # Sincroniza cambios de flujo y cadena de contagio en el puerto de grafo.
            for ruta_mod in resultado_dia["rutas_modificadas"]:
                graph.actualizar_ruta_partida(
                    id_partida=id_partida,
                    id_ruta=ruta_mod["id_ruta"],
                    flujo=ruta_mod["flujo"],
                    estado=ruta_mod["estado"],
                )
            for contagio in resultado_dia["contagios_nuevos"]:
                graph.registrar_contagio_ciudad(
                    id_partida=id_partida,
                    origen=contagio["origen"],
                    destino=contagio["destino"],
                    dia=contagio["dia"],
                )

            # Actualiza variables locales para la siguiente iteracion si dias > 1.
            dia_actual = dia_siguiente
            puntos_actuales = int(resultado_dia["puntos_saldo"])
            nivel_alerta = str(resultado_dia["nivel_alerta"])
            progreso_cura = int(resultado_dia["progreso_cura"])
            estados_ciudades = {
                row["ciudad_nombre"]: {
                    "sanos": int(row["sanos"]),
                    "infectados": int(row["infectados"]),
                    "muertos": int(row["muertos"]),
                }
                for row in resultado_dia["registros_ciudades"]
            }

            if resultado_dia["estado_partida"] in ESTADOS_FINALES:
                break

    except (NotFoundError, ConflictError, ValidationDomainError):
        raise
    except ValueError as exc:
        raise ValidationDomainError(str(exc)) from exc
    except psycopg.Error as exc:
        raise ServiceUnavailableError(f"Error al persistir el avance del turno: {exc}") from exc

    return obtener_estado_partida(id_partida)


def obtener_mutaciones_partida(id_partida: int) -> list[dict[str, Any]]:
    """Lista las mutaciones del agente de una partida con su estado actual."""
    if id_partida <= 0:
        raise ValidationDomainError("id_partida debe ser un entero positivo.")

    game_cache = get_game_cache_service()
    graph = get_graph_port()

    try:
        detalle = game_cache.obtener_detalle_partida(id_partida)
    except psycopg.Error as exc:
        raise ServiceUnavailableError(f"Error al consultar la partida: {exc}") from exc

    if detalle is None:
        raise NotFoundError(f"No existe la partida con id_partida={id_partida}.")

    adquiridas = graph.obtener_mutaciones_adquiridas(id_partida)
    return _evaluar_arbol_mutaciones(str(detalle["tipo_agente"]), adquiridas)


def comprar_mutacion_partida(id_partida: int, id_mutacion: str) -> dict[str, Any]:
    """Valida prerrequisitos, descuenta puntos y registra la mutacion en la partida."""
    if id_partida <= 0:
        raise ValidationDomainError("id_partida debe ser un entero positivo.")

    game_cache = get_game_cache_service()
    graph = get_graph_port()

    try:
        detalle = game_cache.obtener_detalle_partida(id_partida)
    except psycopg.Error as exc:
        raise ServiceUnavailableError(f"Error al consultar la partida: {exc}") from exc

    if detalle is None:
        raise NotFoundError(f"No existe la partida con id_partida={id_partida}.")
    if detalle["estado_partida"] in ESTADOS_FINALES:
        raise ConflictError("No se pueden comprar mutaciones en una partida finalizada.")

    tipo_agente = str(detalle["tipo_agente"])
    adquiridas = graph.obtener_mutaciones_adquiridas(id_partida)
    arbol = _evaluar_arbol_mutaciones(tipo_agente, adquiridas)

    objetivo = next((m for m in arbol if m["id"] == id_mutacion), None)
    if objetivo is None:
        raise NotFoundError(f"La mutacion {id_mutacion!r} no existe para el agente {tipo_agente}.")
    if objetivo["estado"] == "ADQUIRIDA":
        raise ConflictError(f"La mutacion {id_mutacion!r} ya fue adquirida.")
    if objetivo["estado"] == "BLOQUEADA":
        raise ConflictError(
            f"La mutacion {id_mutacion!r} esta bloqueada por prerrequisitos o exclusion mutua."
        )

    puntos_actuales = int(detalle["puntos"])
    costo = int(objetivo["costo"])
    if puntos_actuales < costo:
        raise ConflictError(
            f"Puntos insuficientes: disponibles {puntos_actuales}, requeridos {costo}."
        )

    nuevo_saldo = puntos_actuales - costo
    try:
        actualizada = game_cache.actualizar_puntos_partida_con_invalidacion(
            id_partida=id_partida,
            puntos=nuevo_saldo,
        )
        if actualizada is None:
            raise NotFoundError(f"No existe la partida con id_partida={id_partida}.")
    except NotFoundError:
        raise
    except psycopg.Error as exc:
        raise ServiceUnavailableError(f"Error al actualizar puntos en PostgreSQL: {exc}") from exc

    graph.registrar_mutacion_adquirida(
        id_partida=id_partida,
        id_mutacion=id_mutacion,
        dia=int(detalle["dia_actual"]),
    )
    adquiridas_actualizadas = graph.obtener_mutaciones_adquiridas(id_partida)
    arbol_actualizado = _evaluar_arbol_mutaciones(tipo_agente, adquiridas_actualizadas)
    mutacion_actualizada = next(m for m in arbol_actualizado if m["id"] == id_mutacion)

    return {
        "id_partida": id_partida,
        "mutacion": mutacion_actualizada,
        "puntos_restantes": nuevo_saldo,
        "mutaciones": arbol_actualizado,
    }


def obtener_noticias_partida(
    id_partida: int,
    dia: int | None = None,
    limit: int = 100,
    offset: int = 0,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Consulta las noticias de una partida usando cache Redis."""
    if id_partida <= 0:
        raise ValidationDomainError("id_partida debe ser un entero positivo.")

    game_cache = get_game_cache_service()
    try:
        detalle = game_cache.obtener_detalle_partida(id_partida)
        if detalle is None:
            raise NotFoundError(f"No existe la partida con id_partida={id_partida}.")
        return game_cache.listar_noticias_partida_con_meta(
            id_partida=id_partida,
            dia=dia,
            limit=limit,
            offset=offset,
        )
    except (NotFoundError, ValidationDomainError):
        raise
    except ValueError as exc:
        raise ValidationDomainError(str(exc)) from exc
    except psycopg.Error as exc:
        raise ServiceUnavailableError(f"Error al consultar noticias: {exc}") from exc


def obtener_historial_partida(id_partida: int, dia: int | None = None) -> dict[str, Any]:
    """Obtiene la evolucion global diaria y el detalle por ciudad de un dia."""
    if id_partida <= 0:
        raise ValidationDomainError("id_partida debe ser un entero positivo.")

    game_cache = get_game_cache_service()
    try:
        detalle = game_cache.obtener_detalle_partida(id_partida)
        if detalle is None:
            raise NotFoundError(f"No existe la partida con id_partida={id_partida}.")

        dia_objetivo = int(detalle["dia_actual"]) if dia is None else dia
        if dia_objetivo < 0:
            raise ValidationDomainError("dia debe ser un entero >= 0.")

        historial_global = listar_historial_global_por_partida(id_partida)
        ciudades_dia = listar_historial_ciudades_por_dia(id_partida, dia_objetivo)
    except (NotFoundError, ValidationDomainError):
        raise
    except psycopg.Error as exc:
        raise ServiceUnavailableError(f"Error al consultar el historial: {exc}") from exc

    return {
        "id_partida": id_partida,
        "dia_consultado": dia_objetivo,
        "historial_global": historial_global,
        "ciudades_dia": ciudades_dia,
    }


def obtener_resumen_final_partida(id_partida: int) -> dict[str, Any]:
    """Arma el resumen consolidado de cierre para la pantalla de fin de partida."""
    if id_partida <= 0:
        raise ValidationDomainError("id_partida debe ser un entero positivo.")

    game_cache = get_game_cache_service()
    graph = get_graph_port()

    try:
        detalle = game_cache.obtener_detalle_partida(id_partida)
        if detalle is None:
            raise NotFoundError(f"No existe la partida con id_partida={id_partida}.")

        dia_actual = int(detalle["dia_actual"])
        totales = game_cache.obtener_totales_nacionales_dia(id_partida, dia_actual)
        ranking_fila = obtener_ranking_partida_por_id(id_partida)
        historial_global = listar_historial_global_por_partida(id_partida)
    except NotFoundError:
        raise
    except psycopg.Error as exc:
        raise ServiceUnavailableError(f"Error al obtener resumen final: {exc}") from exc

    adquiridas = graph.obtener_mutaciones_adquiridas(id_partida)
    cadena_contagio = graph.obtener_cadena_contagio(id_partida)

    return {
        "id_partida": id_partida,
        "nombre_jugador": str(detalle["nombre_jugador"]),
        "nombre_enfermedad": str(detalle["nombre_enfermedad"]),
        "tipo_agente": str(detalle["tipo_agente"]),
        "estado_partida": str(detalle["estado_partida"]),
        "dia_actual": dia_actual,
        "poblacion_total": int(totales.get("poblacion_total", 0)),
        "sanos": int(totales.get("sanos", 0)),
        "infectados": int(totales.get("infectados", 0)),
        "muertos": int(totales.get("muertos", 0)),
        "progreso_cura": int(detalle["progreso_cura"]),
        "puntos_restantes": int(detalle["puntos"]),
        "puntos_totales": int(ranking_fila["puntos_totales"]) if ranking_fila else 0,
        "mutaciones_adquiridas": len(adquiridas),
        "evolucion_mutaciones": adquiridas,
        "cadena_contagio": cadena_contagio,
        "historial_global": historial_global,
    }


def finalizar_partida_manual(id_partida: int, estado_final: str) -> dict[str, Any]:
    """Cierra una partida activa como VICTORIA o DERROTA e invalida su cache."""
    if id_partida <= 0:
        raise ValidationDomainError("id_partida debe ser un entero positivo.")

    game_cache = get_game_cache_service()
    try:
        actual = game_cache.obtener_detalle_partida(id_partida)
        if actual is None:
            raise NotFoundError(f"No existe la partida con id_partida={id_partida}.")
        if actual["estado_partida"] in ESTADOS_FINALES:
            raise ConflictError(
                f"La partida {id_partida} ya se encuentra finalizada ({actual['estado_partida']})."
            )

        game_cache.finalizar_partida_con_invalidacion(
            id_partida=id_partida,
            estado_final=estado_final,
        )
    except (NotFoundError, ConflictError):
        raise
    except ValueError as exc:
        raise ValidationDomainError(str(exc)) from exc
    except psycopg.Error as exc:
        raise ServiceUnavailableError(f"Error al finalizar la partida: {exc}") from exc

    return obtener_resumen_final_partida(id_partida)


def eliminar_partida_registrada(id_partida: int) -> None:
    """Elimina una partida, sus historiales en PostgreSQL, su cache y su estado en grafo."""
    if id_partida <= 0:
        raise ValidationDomainError("id_partida debe ser un entero positivo.")

    game_cache = get_game_cache_service()
    graph = get_graph_port()
    try:
        eliminada = game_cache.eliminar_partida_con_invalidacion(
            id_partida=id_partida,
            eliminar_dependencias=True,
        )
    except psycopg.Error as exc:
        raise ServiceUnavailableError(f"Error al eliminar la partida: {exc}") from exc

    if not eliminada:
        raise NotFoundError(f"No existe la partida con id_partida={id_partida}.")

    graph.limpiar_estado_partida(id_partida)
