"""Repositorio para la tabla `historial_diario_global`."""

from __future__ import annotations

from typing import Any

import psycopg
from psycopg.rows import dict_row

from feature.persistence.postgres.connection import managed_connection

NIVELES_ALERTA_VALIDOS: tuple[str, ...] = ("NORMAL", "VIGILANCIA", "ALERTA", "EMERGENCIA")


def _validar_dia(dia: int) -> int:
    if not isinstance(dia, int) or isinstance(dia, bool) or dia < 0:
        raise ValueError(f"dia debe ser un entero >= 0, recibido: {dia!r}.")
    return dia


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


def registrar_historial_global(
    id_partida: int,
    dia: int,
    progreso_cura: int = 0,
    nivel_alerta: str = "NORMAL",
    conn: psycopg.Connection[Any] | None = None,
) -> dict[str, Any]:
    """Inserta un registro diario global de progreso de cura y nivel de alerta."""
    dia_valido = _validar_dia(dia)
    cura_valida = _validar_progreso_cura(progreso_cura)
    alerta_valida = _validar_nivel_alerta(nivel_alerta)

    query = """
        INSERT INTO historial_diario_global (id_partida, dia, progreso_cura, nivel_alerta)
        VALUES (%s, %s, %s, %s)
        RETURNING
            id_partida_diario_global,
            id_partida,
            dia,
            progreso_cura,
            nivel_alerta
    """
    with managed_connection(conn) as active_conn:
        with active_conn.cursor(row_factory=dict_row) as cur:
            cur.execute(query, (id_partida, dia_valido, cura_valida, alerta_valida))
            row = cur.fetchone()
            assert row is not None
            return dict(row)


def obtener_historial_global_por_id(
    id_partida_diario_global: int,
    conn: psycopg.Connection[Any] | None = None,
) -> dict[str, Any] | None:
    """Obtiene un registro de historial global por su ID serial."""
    query = """
        SELECT
            id_partida_diario_global,
            id_partida,
            dia,
            progreso_cura,
            nivel_alerta
        FROM historial_diario_global
        WHERE id_partida_diario_global = %s
    """
    with managed_connection(conn) as active_conn:
        with active_conn.cursor(row_factory=dict_row) as cur:
            cur.execute(query, (id_partida_diario_global,))
            row = cur.fetchone()
            return dict(row) if row is not None else None


def obtener_historial_global_por_dia(
    id_partida: int,
    dia: int,
    conn: psycopg.Connection[Any] | None = None,
) -> dict[str, Any] | None:
    """Obtiene el registro global de una partida para un día específico."""
    query = """
        SELECT
            id_partida_diario_global,
            id_partida,
            dia,
            progreso_cura,
            nivel_alerta
        FROM historial_diario_global
        WHERE id_partida = %s AND dia = %s
    """
    with managed_connection(conn) as active_conn:
        with active_conn.cursor(row_factory=dict_row) as cur:
            cur.execute(query, (id_partida, dia))
            row = cur.fetchone()
            return dict(row) if row is not None else None


def listar_historial_global_por_partida(
    id_partida: int,
    conn: psycopg.Connection[Any] | None = None,
) -> list[dict[str, Any]]:
    """Lista la evolución global día a día de una partida."""
    query = """
        SELECT
            id_partida_diario_global,
            id_partida,
            dia,
            progreso_cura,
            nivel_alerta
        FROM historial_diario_global
        WHERE id_partida = %s
        ORDER BY dia ASC
    """
    with managed_connection(conn) as active_conn:
        with active_conn.cursor(row_factory=dict_row) as cur:
            cur.execute(query, (id_partida,))
            return [dict(row) for row in cur.fetchall()]


def actualizar_historial_global(
    id_partida_diario_global: int,
    progreso_cura: int,
    nivel_alerta: str,
    conn: psycopg.Connection[Any] | None = None,
) -> dict[str, Any] | None:
    """Actualiza progreso_cura y nivel_alerta de un registro global existente."""
    cura_valida = _validar_progreso_cura(progreso_cura)
    alerta_valida = _validar_nivel_alerta(nivel_alerta)

    query = """
        UPDATE historial_diario_global
        SET progreso_cura = %s,
            nivel_alerta = %s
        WHERE id_partida_diario_global = %s
        RETURNING
            id_partida_diario_global,
            id_partida,
            dia,
            progreso_cura,
            nivel_alerta
    """
    with managed_connection(conn) as active_conn:
        with active_conn.cursor(row_factory=dict_row) as cur:
            cur.execute(query, (cura_valida, alerta_valida, id_partida_diario_global))
            row = cur.fetchone()
            return dict(row) if row is not None else None


def eliminar_historial_global(
    id_partida_diario_global: int,
    conn: psycopg.Connection[Any] | None = None,
) -> bool:
    """Elimina un registro de historial global por ID."""
    query = """
        DELETE FROM historial_diario_global
        WHERE id_partida_diario_global = %s
    """
    with managed_connection(conn) as active_conn:
        with active_conn.cursor() as cur:
            cur.execute(query, (id_partida_diario_global,))
            return cur.rowcount > 0


def eliminar_historial_global_por_partida(
    id_partida: int,
    conn: psycopg.Connection[Any] | None = None,
) -> int:
    """Elimina todos los registros de historial global asociados a una partida."""
    query = """
        DELETE FROM historial_diario_global
        WHERE id_partida = %s
    """
    with managed_connection(conn) as active_conn:
        with active_conn.cursor() as cur:
            cur.execute(query, (id_partida,))
            return cur.rowcount
