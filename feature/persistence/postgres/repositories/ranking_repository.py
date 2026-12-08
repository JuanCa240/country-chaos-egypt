"""Repositorio de historial y ranking de partidas en PostgreSQL.

Consulta relacional parametrizada que une ``partidas``, ``jugadores`` y
``enfermedades`` mediante ``INNER JOIN`` e incorpora ``historial_diario_ciudad``
mediante ``LEFT JOIN`` para acumular ``puntos_ganados`` sin excluir partidas
que aún no tienen registros históricos.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

import psycopg
from psycopg.rows import dict_row

from feature.persistence.postgres.connection import managed_connection
from feature.persistence.postgres.repositories.enfermedades_repository import TIPOS_AGENTE_VALIDOS
from feature.persistence.postgres.repositories.partidas_repository import ESTADOS_PARTIDA_VALIDOS


def _normalizar_filtro_agente(tipo_agente: str | None) -> str | None:
    if tipo_agente is None:
        return None
    if not isinstance(tipo_agente, str) or not tipo_agente.strip():
        raise ValueError("tipo_agente debe ser un texto no vacío o None.")
    normalizado = tipo_agente.strip().upper()
    if normalizado == "TODOS":
        return None
    if normalizado not in TIPOS_AGENTE_VALIDOS:
        raise ValueError(
            f"tipo_agente inválido: {tipo_agente!r}. "
            f"Valores permitidos: TODOS, {', '.join(TIPOS_AGENTE_VALIDOS)}."
        )
    return normalizado


def _normalizar_filtro_estado(
    estado_partida: str | Sequence[str] | None,
) -> list[str] | None:
    if estado_partida is None:
        return None

    if isinstance(estado_partida, str):
        if not estado_partida.strip():
            raise ValueError("estado_partida debe ser un texto no vacío o None.")
        normalizado = estado_partida.strip().upper()
        if normalizado == "TODOS":
            return None
        if normalizado not in ESTADOS_PARTIDA_VALIDOS:
            raise ValueError(
                f"estado_partida inválido: {estado_partida!r}. "
                f"Valores permitidos: TODOS, {', '.join(ESTADOS_PARTIDA_VALIDOS)}."
            )
        return [normalizado]

    estados_validados: list[str] = []
    for estado in estado_partida:
        if not isinstance(estado, str) or not estado.strip():
            raise ValueError("Cada estado en estado_partida debe ser un texto no vacío.")
        normalizado = estado.strip().upper()
        if normalizado == "TODOS":
            return None
        if normalizado not in ESTADOS_PARTIDA_VALIDOS:
            raise ValueError(
                f"estado_partida inválido: {estado!r}. "
                f"Valores permitidos: TODOS, {', '.join(ESTADOS_PARTIDA_VALIDOS)}."
            )
        if normalizado not in estados_validados:
            estados_validados.append(normalizado)

    return estados_validados or None


def _formatear_fila_ranking(row: dict[str, Any]) -> dict[str, Any]:
    """Garantiza el contrato JSON exacto esperado por el backend y frontend."""
    return {
        "id_partida": int(row["id_partida"]),
        "nombre_jugador": str(row["nombre_jugador"]),
        "nombre_enfermedad": str(row["nombre_enfermedad"]),
        "tipo_agente": str(row["tipo_agente"]),
        "estado_partida": str(row["estado_partida"]),
        "dia_actual": int(row["dia_actual"]),
        "puntos_totales": int(row["puntos_totales"]),
    }


def obtener_historial_ranking(
    tipo_agente: str | None = None,
    estado_partida: str | Sequence[str] | None = None,
    limit: int | None = None,
    offset: int = 0,
    conn: psycopg.Connection[Any] | None = None,
) -> list[dict[str, Any]]:
    """Obtiene una fila por partida con el acumulado histórico de ``puntos_ganados``.

    Args:
        tipo_agente: Filtro opcional (``None``, ``"TODOS"``, ``"VIRUS"``,
            ``"BACTERIA"``, ``"HONGO"`` o ``"PARASITO"``).
        estado_partida: Filtro opcional por uno o varios estados válidos
            (``"ESPERANDO"``, ``"EN_CURSO"``, ``"VICTORIA"``, ``"DERROTA"`` o ``"TODOS"``).
        limit: Límite opcional de filas retornadas.
        offset: Desplazamiento para paginación (entero >= 0).
        conn: Conexión externa opcional para participar en una transacción.

    Returns:
        Lista de diccionarios con las llaves exactas:
        ``id_partida``, ``nombre_jugador``, ``nombre_enfermedad``, ``tipo_agente``,
        ``estado_partida``, ``dia_actual`` y ``puntos_totales``.
    """
    if not isinstance(offset, int) or isinstance(offset, bool) or offset < 0:
        raise ValueError(f"offset debe ser un entero >= 0, recibido: {offset!r}.")
    if limit is not None and (not isinstance(limit, int) or isinstance(limit, bool) or limit < 0):
        raise ValueError(f"limit debe ser un entero >= 0 o None, recibido: {limit!r}.")

    agente_filtrado = _normalizar_filtro_agente(tipo_agente)
    estados_filtrados = _normalizar_filtro_estado(estado_partida)

    filtros: list[str] = []
    params: list[Any] = []

    if agente_filtrado is not None:
        filtros.append("e.tipo_agente = %s")
        params.append(agente_filtrado)

    if estados_filtrados is not None:
        if len(estados_filtrados) == 1:
            filtros.append("p.estado_partida = %s")
            params.append(estados_filtrados[0])
        else:
            filtros.append("p.estado_partida = ANY(%s)")
            params.append(estados_filtrados)

    where_clause = f"WHERE {' AND '.join(filtros)}" if filtros else ""

    paginacion_clauses: list[str] = []
    if limit is not None:
        paginacion_clauses.append("LIMIT %s")
        params.append(limit)
    if offset > 0:
        paginacion_clauses.append("OFFSET %s")
        params.append(offset)
    paginacion_sql = " ".join(paginacion_clauses)

    query = f"""
        SELECT
            p.id_partida,
            j.nombre AS nombre_jugador,
            e.nombre AS nombre_enfermedad,
            e.tipo_agente,
            p.estado_partida,
            p.dia_actual,
            COALESCE(SUM(hdc.puntos_ganados), 0)::BIGINT AS puntos_totales
        FROM partidas p
        INNER JOIN jugadores j
            ON j.id_jugador = p.id_jugador
        INNER JOIN enfermedades e
            ON e.id_enfermedad = p.id_enfermedad
        LEFT JOIN historial_diario_ciudad hdc
            ON hdc.id_partida = p.id_partida
        {where_clause}
        GROUP BY
            p.id_partida,
            j.nombre,
            e.nombre,
            e.tipo_agente,
            p.estado_partida,
            p.dia_actual
        ORDER BY
            puntos_totales DESC,
            CASE p.estado_partida
                WHEN 'VICTORIA' THEN 0
                WHEN 'EN_CURSO' THEN 1
                WHEN 'ESPERANDO' THEN 2
                ELSE 3
            END ASC,
            p.dia_actual ASC,
            p.id_partida ASC
        {paginacion_sql}
    """

    with managed_connection(conn) as active_conn:
        with active_conn.cursor(row_factory=dict_row) as cur:
            cur.execute(query, tuple(params))
            return [_formatear_fila_ranking(dict(row)) for row in cur.fetchall()]


def obtener_ranking_partida_por_id(
    id_partida: int,
    conn: psycopg.Connection[Any] | None = None,
) -> dict[str, Any] | None:
    """Obtiene el resumen de historial y ranking de una sola partida por su ID."""
    query = """
        SELECT
            p.id_partida,
            j.nombre AS nombre_jugador,
            e.nombre AS nombre_enfermedad,
            e.tipo_agente,
            p.estado_partida,
            p.dia_actual,
            COALESCE(SUM(hdc.puntos_ganados), 0)::BIGINT AS puntos_totales
        FROM partidas p
        INNER JOIN jugadores j
            ON j.id_jugador = p.id_jugador
        INNER JOIN enfermedades e
            ON e.id_enfermedad = p.id_enfermedad
        LEFT JOIN historial_diario_ciudad hdc
            ON hdc.id_partida = p.id_partida
        WHERE p.id_partida = %s
        GROUP BY
            p.id_partida,
            j.nombre,
            e.nombre,
            e.tipo_agente,
            p.estado_partida,
            p.dia_actual
    """
    with managed_connection(conn) as active_conn:
        with active_conn.cursor(row_factory=dict_row) as cur:
            cur.execute(query, (id_partida,))
            row = cur.fetchone()
            return _formatear_fila_ranking(dict(row)) if row is not None else None
