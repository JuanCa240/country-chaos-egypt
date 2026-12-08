"""Repositorio para la tabla `partidas` y operaciones transaccionales del juego."""

from __future__ import annotations

from collections.abc import Sequence
from datetime import datetime
from typing import Any

import psycopg
from psycopg.rows import dict_row

from feature.persistence.postgres.connection import managed_connection, transaction
from feature.persistence.postgres.repositories.enfermedades_repository import crear_enfermedad
from feature.persistence.postgres.repositories.historial_diario_ciudad_repository import (
    eliminar_historial_ciudades_por_partida,
    registrar_historial_ciudades_lote,
)
from feature.persistence.postgres.repositories.historial_diario_global_repository import (
    NIVELES_ALERTA_VALIDOS,
    eliminar_historial_global_por_partida,
    registrar_historial_global,
)
from feature.persistence.postgres.repositories.jugadores_repository import obtener_o_crear_jugador
from feature.persistence.postgres.repositories.noticia_pais_repository import (
    crear_noticias_lote,
    eliminar_noticias_por_partida,
)

ESTADOS_PARTIDA_VALIDOS: tuple[str, ...] = ("ESPERANDO", "EN_CURSO", "VICTORIA", "DERROTA")
ESTADOS_ACTIVOS: tuple[str, ...] = ("ESPERANDO", "EN_CURSO")
ESTADOS_FINALES: tuple[str, ...] = ("VICTORIA", "DERROTA")


def _validar_estado_partida(estado_partida: str) -> str:
    if not isinstance(estado_partida, str) or not estado_partida.strip():
        raise ValueError("estado_partida debe ser un texto no vacío.")
    normalizado = estado_partida.strip().upper()
    if normalizado not in ESTADOS_PARTIDA_VALIDOS:
        raise ValueError(
            f"estado_partida inválido: {estado_partida!r}. "
            f"Valores permitidos: {', '.join(ESTADOS_PARTIDA_VALIDOS)}."
        )
    return normalizado


def _validar_nivel_alerta(nivel_alerta: str) -> str:
    if not isinstance(nivel_alerta, str) or not nivel_alerta.strip():
        raise ValueError("nivel_alerta debe ser un texto no vacío.")
    normalizado = nivel_alerta.strip().upper()
    if normalizado not in NIVELES_ALERTA_VALIDOS:
        raise ValueError(
            f"nivel_alerta inválido: {nivel_alerta!r}. "
            f"Valores permitidos: {', '.join(NIVELES_ALERTA_VALIDOS)}."
        )
    return normalizado


def _validar_entero_no_negativo(valor: int, campo: str) -> int:
    if not isinstance(valor, int) or isinstance(valor, bool) or valor < 0:
        raise ValueError(f"El campo '{campo}' debe ser un entero >= 0, recibido: {valor!r}.")
    return valor


def _validar_progreso_cura(progreso_cura: int) -> int:
    if (
        not isinstance(progreso_cura, int)
        or isinstance(progreso_cura, bool)
        or not (0 <= progreso_cura <= 100)
    ):
        raise ValueError(
            f"progreso_cura debe ser un entero entre 0 y 100, recibido: {progreso_cura!r}."
        )
    return progreso_cura


def _formatear_partida(row: dict[str, Any]) -> dict[str, Any]:
    """Normaliza una fila de `partidas` a un diccionario limpio para FastAPI."""
    return {
        "id_partida": int(row["id_partida"]),
        "id_jugador": int(row["id_jugador"]),
        "id_enfermedad": int(row["id_enfermedad"]),
        "fecha_inicio": row["fecha_inicio"],
        "fecha_fin": row["fecha_fin"],
        "estado_partida": row["estado_partida"],
        "dia_actual": int(row["dia_actual"]),
        "puntos": int(row["puntos"]),
        "nivel_alerta": row["nivel_alerta"],
        "progreso_cura": int(row["progreso_cura"]),
    }


def crear_partida(
    id_jugador: int,
    id_enfermedad: int,
    estado_partida: str = "ESPERANDO",
    dia_actual: int = 0,
    puntos: int = 0,
    nivel_alerta: str = "NORMAL",
    progreso_cura: int = 0,
    conn: psycopg.Connection[Any] | None = None,
) -> dict[str, Any]:
    """Crea una nueva partida activa (ESPERANDO o EN_CURSO)."""
    estado_valido = _validar_estado_partida(estado_partida)
    if estado_valido not in ESTADOS_ACTIVOS:
        raise ValueError(
            "Una partida nueva debe crearse con estado 'ESPERANDO' o 'EN_CURSO'."
        )
    dia_valido = _validar_entero_no_negativo(dia_actual, "dia_actual")
    puntos_valido = _validar_entero_no_negativo(puntos, "puntos")
    alerta_valida = _validar_nivel_alerta(nivel_alerta)
    cura_valida = _validar_progreso_cura(progreso_cura)

    query = """
        INSERT INTO partidas (
            id_jugador,
            id_enfermedad,
            estado_partida,
            dia_actual,
            puntos,
            nivel_alerta,
            progreso_cura
        )
        VALUES (%s, %s, %s, %s, %s, %s, %s)
        RETURNING
            id_partida,
            id_jugador,
            id_enfermedad,
            fecha_inicio,
            fecha_fin,
            estado_partida,
            dia_actual,
            puntos,
            nivel_alerta,
            progreso_cura
    """
    with managed_connection(conn) as active_conn:
        with active_conn.cursor(row_factory=dict_row) as cur:
            cur.execute(
                query,
                (
                    id_jugador,
                    id_enfermedad,
                    estado_valido,
                    dia_valido,
                    puntos_valido,
                    alerta_valida,
                    cura_valida,
                ),
            )
            row = cur.fetchone()
            assert row is not None
            return _formatear_partida(dict(row))


def iniciar_nueva_partida(
    nombre_jugador: str,
    nombre_enfermedad: str,
    tipo_agente: str,
    ciudad_paciente_cero: str,
    estado_inicial: str = "EN_CURSO",
    puntos_iniciales: int = 0,
    conn: psycopg.Connection[Any] | None = None,
) -> dict[str, Any]:
    """Transacción atómica que obtiene/crea el jugador, crea la enfermedad e inicia la partida."""
    with transaction(conn) as tx_conn:
        jugador = obtener_o_crear_jugador(nombre_jugador, conn=tx_conn)
        enfermedad = crear_enfermedad(
            nombre=nombre_enfermedad,
            tipo_agente=tipo_agente,
            ciudad_paciente_cero=ciudad_paciente_cero,
            conn=tx_conn,
        )
        partida = crear_partida(
            id_jugador=jugador["id_jugador"],
            id_enfermedad=enfermedad["id_enfermedad"],
            estado_partida=estado_inicial,
            dia_actual=0,
            puntos=puntos_iniciales,
            nivel_alerta="NORMAL",
            progreso_cura=0,
            conn=tx_conn,
        )
        return {
            "partida": partida,
            "jugador": jugador,
            "enfermedad": enfermedad,
        }


def obtener_partida_por_id(
    id_partida: int,
    conn: psycopg.Connection[Any] | None = None,
) -> dict[str, Any] | None:
    """Obtiene una partida por su ID serial."""
    query = """
        SELECT
            id_partida,
            id_jugador,
            id_enfermedad,
            fecha_inicio,
            fecha_fin,
            estado_partida,
            dia_actual,
            puntos,
            nivel_alerta,
            progreso_cura
        FROM partidas
        WHERE id_partida = %s
    """
    with managed_connection(conn) as active_conn:
        with active_conn.cursor(row_factory=dict_row) as cur:
            cur.execute(query, (id_partida,))
            row = cur.fetchone()
            return _formatear_partida(dict(row)) if row is not None else None


def obtener_partida_detalle(
    id_partida: int,
    conn: psycopg.Connection[Any] | None = None,
) -> dict[str, Any] | None:
    """Obtiene una partida junto con los datos del jugador y su enfermedad."""
    query = """
        SELECT
            p.id_partida,
            p.id_jugador,
            j.nombre AS nombre_jugador,
            p.id_enfermedad,
            e.nombre AS nombre_enfermedad,
            e.tipo_agente,
            e.ciudad_paciente_cero,
            p.fecha_inicio,
            p.fecha_fin,
            p.estado_partida,
            p.dia_actual,
            p.puntos,
            p.nivel_alerta,
            p.progreso_cura
        FROM partidas p
        INNER JOIN jugadores j ON j.id_jugador = p.id_jugador
        INNER JOIN enfermedades e ON e.id_enfermedad = p.id_enfermedad
        WHERE p.id_partida = %s
    """
    with managed_connection(conn) as active_conn:
        with active_conn.cursor(row_factory=dict_row) as cur:
            cur.execute(query, (id_partida,))
            row = cur.fetchone()
            return dict(row) if row is not None else None


def listar_partidas(
    id_jugador: int | None = None,
    estado_partida: str | None = None,
    limit: int = 100,
    offset: int = 0,
    conn: psycopg.Connection[Any] | None = None,
) -> list[dict[str, Any]]:
    """Lista partidas con filtros opcionales por jugador y estado."""
    filtros: list[str] = []
    params: list[Any] = []

    if id_jugador is not None:
        filtros.append("id_jugador = %s")
        params.append(id_jugador)
    if estado_partida is not None:
        filtros.append("estado_partida = %s")
        params.append(_validar_estado_partida(estado_partida))

    where_clause = f"WHERE {' AND '.join(filtros)}" if filtros else ""
    params.extend([limit, offset])

    query = f"""
        SELECT
            id_partida,
            id_jugador,
            id_enfermedad,
            fecha_inicio,
            fecha_fin,
            estado_partida,
            dia_actual,
            puntos,
            nivel_alerta,
            progreso_cura
        FROM partidas
        {where_clause}
        ORDER BY id_partida DESC
        LIMIT %s OFFSET %s
    """
    with managed_connection(conn) as active_conn:
        with active_conn.cursor(row_factory=dict_row) as cur:
            cur.execute(query, tuple(params))
            return [_formatear_partida(dict(row)) for row in cur.fetchall()]


def actualizar_estado_diario_partida(
    id_partida: int,
    dia_actual: int,
    puntos: int,
    nivel_alerta: str,
    progreso_cura: int,
    estado_partida: str | None = None,
    conn: psycopg.Connection[Any] | None = None,
) -> dict[str, Any] | None:
    """Actualiza el estado actual de una partida respetando `chk_estado_fecha_fin`."""
    dia_valido = _validar_entero_no_negativo(dia_actual, "dia_actual")
    puntos_valido = _validar_entero_no_negativo(puntos, "puntos")
    alerta_valida = _validar_nivel_alerta(nivel_alerta)
    cura_valida = _validar_progreso_cura(progreso_cura)

    if estado_partida is None:
        query = """
            UPDATE partidas
            SET dia_actual = %s,
                puntos = %s,
                nivel_alerta = %s,
                progreso_cura = %s
            WHERE id_partida = %s
            RETURNING
                id_partida,
                id_jugador,
                id_enfermedad,
                fecha_inicio,
                fecha_fin,
                estado_partida,
                dia_actual,
                puntos,
                nivel_alerta,
                progreso_cura
        """
        params: tuple[Any, ...] = (dia_valido, puntos_valido, alerta_valida, cura_valida, id_partida)
    else:
        estado_valido = _validar_estado_partida(estado_partida)
        if estado_valido in ESTADOS_FINALES:
            fecha_fin_sql = "COALESCE(fecha_fin, GREATEST(now(), fecha_inicio))"
        else:
            fecha_fin_sql = "NULL"
        query = f"""
            UPDATE partidas
            SET dia_actual = %s,
                puntos = %s,
                nivel_alerta = %s,
                progreso_cura = %s,
                estado_partida = %s,
                fecha_fin = {fecha_fin_sql}
            WHERE id_partida = %s
            RETURNING
                id_partida,
                id_jugador,
                id_enfermedad,
                fecha_inicio,
                fecha_fin,
                estado_partida,
                dia_actual,
                puntos,
                nivel_alerta,
                progreso_cura
        """
        params = (
            dia_valido,
            puntos_valido,
            alerta_valida,
            cura_valida,
            estado_valido,
            id_partida,
        )

    with managed_connection(conn) as active_conn:
        with active_conn.cursor(row_factory=dict_row) as cur:
            cur.execute(query, params)
            row = cur.fetchone()
            return _formatear_partida(dict(row)) if row is not None else None


def actualizar_puntos_partida(
    id_partida: int,
    puntos: int,
    conn: psycopg.Connection[Any] | None = None,
) -> dict[str, Any] | None:
    """Actualiza el saldo de puntos disponibles de la partida (ej. al comprar mutaciones)."""
    puntos_valido = _validar_entero_no_negativo(puntos, "puntos")
    query = """
        UPDATE partidas
        SET puntos = %s
        WHERE id_partida = %s
        RETURNING
            id_partida,
            id_jugador,
            id_enfermedad,
            fecha_inicio,
            fecha_fin,
            estado_partida,
            dia_actual,
            puntos,
            nivel_alerta,
            progreso_cura
    """
    with managed_connection(conn) as active_conn:
        with active_conn.cursor(row_factory=dict_row) as cur:
            cur.execute(query, (puntos_valido, id_partida))
            row = cur.fetchone()
            return _formatear_partida(dict(row)) if row is not None else None


def finalizar_partida(
    id_partida: int,
    estado_final: str,
    fecha_fin: datetime | None = None,
    conn: psycopg.Connection[Any] | None = None,
) -> dict[str, Any] | None:
    """Finaliza una partida como VICTORIA o DERROTA estableciendo `fecha_fin`."""
    estado_valido = _validar_estado_partida(estado_final)
    if estado_valido not in ESTADOS_FINALES:
        raise ValueError(
            f"estado_final debe ser 'VICTORIA' o 'DERROTA', recibido: {estado_final!r}."
        )

    query = """
        UPDATE partidas
        SET estado_partida = %s,
            fecha_fin = COALESCE(%s, GREATEST(now(), fecha_inicio))
        WHERE id_partida = %s
        RETURNING
            id_partida,
            id_jugador,
            id_enfermedad,
            fecha_inicio,
            fecha_fin,
            estado_partida,
            dia_actual,
            puntos,
            nivel_alerta,
            progreso_cura
    """
    with managed_connection(conn) as active_conn:
        with active_conn.cursor(row_factory=dict_row) as cur:
            cur.execute(query, (estado_valido, fecha_fin, id_partida))
            row = cur.fetchone()
            return _formatear_partida(dict(row)) if row is not None else None


def registrar_avance_dia(
    id_partida: int,
    dia: int,
    puntos_saldo: int,
    nivel_alerta: str,
    progreso_cura: int,
    registros_ciudades: Sequence[dict[str, Any]],
    noticias: Sequence[dict[str, str]] | None = None,
    estado_partida: str | None = None,
    conn: psycopg.Connection[Any] | None = None,
) -> dict[str, Any]:
    """Persiste un turno/día completo de forma atómica en las 4 tablas involucradas.

    Mantiene consistencia entre ``partidas``, ``historial_diario_global``,
    ``historial_diario_ciudad`` y ``noticia_pais``. Si falla cualquier paso,
    se hace rollback completo del día.
    """
    with transaction(conn) as tx_conn:
        partida_actualizada = actualizar_estado_diario_partida(
            id_partida=id_partida,
            dia_actual=dia,
            puntos=puntos_saldo,
            nivel_alerta=nivel_alerta,
            progreso_cura=progreso_cura,
            estado_partida=estado_partida,
            conn=tx_conn,
        )
        if partida_actualizada is None:
            raise ValueError(f"No existe la partida con id_partida={id_partida}.")

        historial_global = registrar_historial_global(
            id_partida=id_partida,
            dia=dia,
            progreso_cura=progreso_cura,
            nivel_alerta=nivel_alerta,
            conn=tx_conn,
        )
        historial_ciudades = registrar_historial_ciudades_lote(
            id_partida=id_partida,
            dia=dia,
            registros=registros_ciudades,
            conn=tx_conn,
        )
        noticias_creadas = (
            crear_noticias_lote(
                id_partida=id_partida,
                dia=dia,
                noticias=noticias,
                conn=tx_conn,
            )
            if noticias
            else []
        )
        return {
            "partida": partida_actualizada,
            "historial_global": historial_global,
            "historial_ciudades": historial_ciudades,
            "noticias": noticias_creadas,
        }


def eliminar_partida(
    id_partida: int,
    eliminar_dependencias: bool = False,
    conn: psycopg.Connection[Any] | None = None,
) -> bool:
    """Elimina una partida. Si ``eliminar_dependencias=True``, borra primero sus historiales y noticias."""
    with transaction(conn) as tx_conn:
        if eliminar_dependencias:
            eliminar_noticias_por_partida(id_partida, conn=tx_conn)
            eliminar_historial_global_por_partida(id_partida, conn=tx_conn)
            eliminar_historial_ciudades_por_partida(id_partida, conn=tx_conn)

        with tx_conn.cursor() as cur:
            cur.execute("DELETE FROM partidas WHERE id_partida = %s", (id_partida,))
            return cur.rowcount > 0
