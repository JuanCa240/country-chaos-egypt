"""Repositorio para la tabla `historial_diario_ciudad`."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

import psycopg
from psycopg.rows import dict_row

from feature.persistence.postgres.connection import managed_connection, transaction


def _validar_ciudad(ciudad_nombre: str) -> str:
    if not isinstance(ciudad_nombre, str) or not ciudad_nombre.strip():
        raise ValueError("ciudad_nombre debe ser un texto no vacío (ej. 'EGY_001').")
    return ciudad_nombre.strip()


def _validar_entero_no_negativo(valor: int, campo: str) -> int:
    if not isinstance(valor, int) or isinstance(valor, bool) or valor < 0:
        raise ValueError(f"El campo '{campo}' debe ser un entero >= 0, recibido: {valor!r}.")
    return valor


def registrar_historial_ciudad(
    id_partida: int,
    ciudad_nombre: str,
    dia: int,
    sanos: int,
    infectados: int,
    muertos: int,
    puntos_ganados: int = 0,
    conn: psycopg.Connection[Any] | None = None,
) -> dict[str, Any]:
    """Inserta el snapshot diario de una ciudad (identificada por texto, ej. ``EGY_001``)."""
    ciudad_limpia = _validar_ciudad(ciudad_nombre)
    dia_valido = _validar_entero_no_negativo(dia, "dia")
    sanos_valido = _validar_entero_no_negativo(sanos, "sanos")
    infectados_valido = _validar_entero_no_negativo(infectados, "infectados")
    muertos_valido = _validar_entero_no_negativo(muertos, "muertos")
    puntos_valido = _validar_entero_no_negativo(puntos_ganados, "puntos_ganados")

    query = """
        INSERT INTO historial_diario_ciudad (
            id_partida, ciudad_nombre, dia, sanos, infectados, muertos, puntos_ganados
        )
        VALUES (%s, %s, %s, %s, %s, %s, %s)
        RETURNING
            id_historial_diario_ciudad,
            id_partida,
            ciudad_nombre,
            dia,
            sanos,
            infectados,
            muertos,
            puntos_ganados
    """
    with managed_connection(conn) as active_conn:
        with active_conn.cursor(row_factory=dict_row) as cur:
            cur.execute(
                query,
                (
                    id_partida,
                    ciudad_limpia,
                    dia_valido,
                    sanos_valido,
                    infectados_valido,
                    muertos_valido,
                    puntos_valido,
                ),
            )
            row = cur.fetchone()
            assert row is not None
            return dict(row)


def registrar_historial_ciudades_lote(
    id_partida: int,
    dia: int,
    registros: Sequence[dict[str, Any]],
    conn: psycopg.Connection[Any] | None = None,
) -> list[dict[str, Any]]:
    """Inserta en una sola sentencia SQL el historial diario de multiples ciudades."""
    dia_valido = _validar_entero_no_negativo(dia, "dia")
    if not registros:
        return []

    filas_params: list[Any] = []
    placeholders: list[str] = []
    for item in registros:
        ciudad = item.get("ciudad_nombre") or item.get("id_ciudad")
        if ciudad is None:
            raise ValueError("Cada registro debe incluir 'ciudad_nombre' (o 'id_ciudad').")
        filas_params.extend(
            (
                id_partida,
                _validar_ciudad(ciudad),
                dia_valido,
                _validar_entero_no_negativo(item["sanos"], "sanos"),
                _validar_entero_no_negativo(item["infectados"], "infectados"),
                _validar_entero_no_negativo(item["muertos"], "muertos"),
                _validar_entero_no_negativo(item.get("puntos_ganados", 0), "puntos_ganados"),
            )
        )
        placeholders.append("(%s, %s, %s, %s, %s, %s, %s)")

    query = f"""
        INSERT INTO historial_diario_ciudad (
            id_partida, ciudad_nombre, dia, sanos, infectados, muertos, puntos_ganados
        )
        VALUES {", ".join(placeholders)}
        RETURNING
            id_historial_diario_ciudad,
            id_partida,
            ciudad_nombre,
            dia,
            sanos,
            infectados,
            muertos,
            puntos_ganados
    """
    with managed_connection(conn) as active_conn:
        with active_conn.cursor(row_factory=dict_row) as cur:
            cur.execute(query, tuple(filas_params))
            return [dict(row) for row in cur.fetchall()]


def obtener_historial_ciudad_por_id(
    id_historial_diario_ciudad: int,
    conn: psycopg.Connection[Any] | None = None,
) -> dict[str, Any] | None:
    """Obtiene un registro de historial por ciudad por su ID serial."""
    query = """
        SELECT
            id_historial_diario_ciudad,
            id_partida,
            ciudad_nombre,
            dia,
            sanos,
            infectados,
            muertos,
            puntos_ganados
        FROM historial_diario_ciudad
        WHERE id_historial_diario_ciudad = %s
    """
    with managed_connection(conn) as active_conn:
        with active_conn.cursor(row_factory=dict_row) as cur:
            cur.execute(query, (id_historial_diario_ciudad,))
            row = cur.fetchone()
            return dict(row) if row is not None else None


def obtener_historial_ciudad_en_dia(
    id_partida: int,
    dia: int,
    ciudad_nombre: str,
    conn: psycopg.Connection[Any] | None = None,
) -> dict[str, Any] | None:
    """Obtiene el registro único de una ciudad en un día específico de una partida."""
    ciudad_limpia = _validar_ciudad(ciudad_nombre)
    query = """
        SELECT
            id_historial_diario_ciudad,
            id_partida,
            ciudad_nombre,
            dia,
            sanos,
            infectados,
            muertos,
            puntos_ganados
        FROM historial_diario_ciudad
        WHERE id_partida = %s AND dia = %s AND ciudad_nombre = %s
    """
    with managed_connection(conn) as active_conn:
        with active_conn.cursor(row_factory=dict_row) as cur:
            cur.execute(query, (id_partida, dia, ciudad_limpia))
            row = cur.fetchone()
            return dict(row) if row is not None else None


def listar_historial_ciudades_por_dia(
    id_partida: int,
    dia: int,
    conn: psycopg.Connection[Any] | None = None,
) -> list[dict[str, Any]]:
    """Lista los registros de todas las ciudades de una partida en un día dado."""
    query = """
        SELECT
            id_historial_diario_ciudad,
            id_partida,
            ciudad_nombre,
            dia,
            sanos,
            infectados,
            muertos,
            puntos_ganados
        FROM historial_diario_ciudad
        WHERE id_partida = %s AND dia = %s
        ORDER BY ciudad_nombre ASC
    """
    with managed_connection(conn) as active_conn:
        with active_conn.cursor(row_factory=dict_row) as cur:
            cur.execute(query, (id_partida, dia))
            return [dict(row) for row in cur.fetchall()]


def listar_historial_por_ciudad(
    id_partida: int,
    ciudad_nombre: str,
    conn: psycopg.Connection[Any] | None = None,
) -> list[dict[str, Any]]:
    """Lista la evolución día a día de una ciudad específica dentro de una partida."""
    ciudad_limpia = _validar_ciudad(ciudad_nombre)
    query = """
        SELECT
            id_historial_diario_ciudad,
            id_partida,
            ciudad_nombre,
            dia,
            sanos,
            infectados,
            muertos,
            puntos_ganados
        FROM historial_diario_ciudad
        WHERE id_partida = %s AND ciudad_nombre = %s
        ORDER BY dia ASC
    """
    with managed_connection(conn) as active_conn:
        with active_conn.cursor(row_factory=dict_row) as cur:
            cur.execute(query, (id_partida, ciudad_limpia))
            return [dict(row) for row in cur.fetchall()]


def obtener_totales_nacionales_por_dia(
    id_partida: int,
    dia: int,
    conn: psycopg.Connection[Any] | None = None,
) -> dict[str, Any]:
    """Agrega los totales nacionales de sanos, infectados, muertos y puntos en un día."""
    query = """
        SELECT
            COUNT(*)::INT AS ciudades_registradas,
            COALESCE(SUM(sanos), 0)::BIGINT AS sanos,
            COALESCE(SUM(infectados), 0)::BIGINT AS infectados,
            COALESCE(SUM(muertos), 0)::BIGINT AS muertos,
            COALESCE(SUM(sanos + infectados + muertos), 0)::BIGINT AS poblacion_total,
            COALESCE(SUM(puntos_ganados), 0)::BIGINT AS puntos_ganados
        FROM historial_diario_ciudad
        WHERE id_partida = %s AND dia = %s
    """
    with managed_connection(conn) as active_conn:
        with active_conn.cursor(row_factory=dict_row) as cur:
            cur.execute(query, (id_partida, dia))
            row = cur.fetchone()
            assert row is not None
            return {
                "id_partida": id_partida,
                "dia": dia,
                "ciudades_registradas": int(row["ciudades_registradas"]),
                "poblacion_total": int(row["poblacion_total"]),
                "sanos": int(row["sanos"]),
                "infectados": int(row["infectados"]),
                "muertos": int(row["muertos"]),
                "puntos_ganados": int(row["puntos_ganados"]),
            }


def actualizar_historial_ciudad(
    id_historial_diario_ciudad: int,
    sanos: int,
    infectados: int,
    muertos: int,
    puntos_ganados: int,
    conn: psycopg.Connection[Any] | None = None,
) -> dict[str, Any] | None:
    """Actualiza las métricas de un registro de historial diario por ciudad."""
    sanos_valido = _validar_entero_no_negativo(sanos, "sanos")
    infectados_valido = _validar_entero_no_negativo(infectados, "infectados")
    muertos_valido = _validar_entero_no_negativo(muertos, "muertos")
    puntos_valido = _validar_entero_no_negativo(puntos_ganados, "puntos_ganados")

    query = """
        UPDATE historial_diario_ciudad
        SET sanos = %s,
            infectados = %s,
            muertos = %s,
            puntos_ganados = %s
        WHERE id_historial_diario_ciudad = %s
        RETURNING
            id_historial_diario_ciudad,
            id_partida,
            ciudad_nombre,
            dia,
            sanos,
            infectados,
            muertos,
            puntos_ganados
    """
    with managed_connection(conn) as active_conn:
        with active_conn.cursor(row_factory=dict_row) as cur:
            cur.execute(
                query,
                (
                    sanos_valido,
                    infectados_valido,
                    muertos_valido,
                    puntos_valido,
                    id_historial_diario_ciudad,
                ),
            )
            row = cur.fetchone()
            return dict(row) if row is not None else None


def eliminar_historial_ciudad(
    id_historial_diario_ciudad: int,
    conn: psycopg.Connection[Any] | None = None,
) -> bool:
    """Elimina un registro individual de historial diario por ciudad."""
    query = """
        DELETE FROM historial_diario_ciudad
        WHERE id_historial_diario_ciudad = %s
    """
    with managed_connection(conn) as active_conn:
        with active_conn.cursor() as cur:
            cur.execute(query, (id_historial_diario_ciudad,))
            return cur.rowcount > 0


def eliminar_historial_ciudades_por_partida(
    id_partida: int,
    conn: psycopg.Connection[Any] | None = None,
) -> int:
    """Elimina todos los registros de historial diario por ciudad de una partida."""
    query = """
        DELETE FROM historial_diario_ciudad
        WHERE id_partida = %s
    """
    with managed_connection(conn) as active_conn:
        with active_conn.cursor() as cur:
            cur.execute(query, (id_partida,))
            return cur.rowcount
