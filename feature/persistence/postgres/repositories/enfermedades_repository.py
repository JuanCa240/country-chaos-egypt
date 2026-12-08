"""Repositorio para la tabla `enfermedades`."""

from __future__ import annotations

from typing import Any

import psycopg
from psycopg.rows import dict_row

from feature.persistence.postgres.connection import managed_connection

TIPOS_AGENTE_VALIDOS: tuple[str, ...] = ("VIRUS", "BACTERIA", "HONGO", "PARASITO")


def _validar_texto_no_vacio(valor: str, campo: str) -> str:
    if not isinstance(valor, str) or not valor.strip():
        raise ValueError(f"El campo '{campo}' debe ser un texto no vacío.")
    return valor.strip()


def _validar_tipo_agente(tipo_agente: str) -> str:
    normalizado = _validar_texto_no_vacio(tipo_agente, "tipo_agente").upper()
    if normalizado not in TIPOS_AGENTE_VALIDOS:
        raise ValueError(
            f"tipo_agente inválido: {tipo_agente!r}. "
            f"Valores permitidos: {', '.join(TIPOS_AGENTE_VALIDOS)}."
        )
    return normalizado


def crear_enfermedad(
    nombre: str,
    tipo_agente: str,
    ciudad_paciente_cero: str,
    conn: psycopg.Connection[Any] | None = None,
) -> dict[str, Any]:
    """Inserta una nueva enfermedad.

    ``ciudad_paciente_cero`` almacena texto (por ejemplo, código de ciudad ``EGY_001``).
    """
    nombre_limpio = _validar_texto_no_vacio(nombre, "nombre")
    agente_valido = _validar_tipo_agente(tipo_agente)
    ciudad_limpia = _validar_texto_no_vacio(ciudad_paciente_cero, "ciudad_paciente_cero")

    query = """
        INSERT INTO enfermedades (nombre, tipo_agente, ciudad_paciente_cero)
        VALUES (%s, %s, %s)
        RETURNING id_enfermedad, nombre, tipo_agente, ciudad_paciente_cero
    """
    with managed_connection(conn) as active_conn:
        with active_conn.cursor(row_factory=dict_row) as cur:
            cur.execute(query, (nombre_limpio, agente_valido, ciudad_limpia))
            row = cur.fetchone()
            assert row is not None
            return dict(row)


def obtener_enfermedad_por_id(
    id_enfermedad: int,
    conn: psycopg.Connection[Any] | None = None,
) -> dict[str, Any] | None:
    """Obtiene una enfermedad por su ID serial."""
    query = """
        SELECT id_enfermedad, nombre, tipo_agente, ciudad_paciente_cero
        FROM enfermedades
        WHERE id_enfermedad = %s
    """
    with managed_connection(conn) as active_conn:
        with active_conn.cursor(row_factory=dict_row) as cur:
            cur.execute(query, (id_enfermedad,))
            row = cur.fetchone()
            return dict(row) if row is not None else None


def listar_enfermedades(
    tipo_agente: str | None = None,
    limit: int = 100,
    offset: int = 0,
    conn: psycopg.Connection[Any] | None = None,
) -> list[dict[str, Any]]:
    """Lista enfermedades, con filtro opcional por tipo_agente."""
    params: list[Any] = []
    where_clause = ""
    if tipo_agente is not None:
        where_clause = "WHERE tipo_agente = %s"
        params.append(_validar_tipo_agente(tipo_agente))

    params.extend([limit, offset])
    query = f"""
        SELECT id_enfermedad, nombre, tipo_agente, ciudad_paciente_cero
        FROM enfermedades
        {where_clause}
        ORDER BY id_enfermedad ASC
        LIMIT %s OFFSET %s
    """
    with managed_connection(conn) as active_conn:
        with active_conn.cursor(row_factory=dict_row) as cur:
            cur.execute(query, tuple(params))
            return [dict(row) for row in cur.fetchall()]


def actualizar_enfermedad(
    id_enfermedad: int,
    nombre: str | None = None,
    tipo_agente: str | None = None,
    ciudad_paciente_cero: str | None = None,
    conn: psycopg.Connection[Any] | None = None,
) -> dict[str, Any] | None:
    """Actualiza uno o más atributos de una enfermedad existente."""
    set_clauses: list[str] = []
    params: list[Any] = []

    if nombre is not None:
        set_clauses.append("nombre = %s")
        params.append(_validar_texto_no_vacio(nombre, "nombre"))
    if tipo_agente is not None:
        set_clauses.append("tipo_agente = %s")
        params.append(_validar_tipo_agente(tipo_agente))
    if ciudad_paciente_cero is not None:
        set_clauses.append("ciudad_paciente_cero = %s")
        params.append(_validar_texto_no_vacio(ciudad_paciente_cero, "ciudad_paciente_cero"))

    if not set_clauses:
        return obtener_enfermedad_por_id(id_enfermedad, conn=conn)

    params.append(id_enfermedad)
    query = f"""
        UPDATE enfermedades
        SET {", ".join(set_clauses)}
        WHERE id_enfermedad = %s
        RETURNING id_enfermedad, nombre, tipo_agente, ciudad_paciente_cero
    """
    with managed_connection(conn) as active_conn:
        with active_conn.cursor(row_factory=dict_row) as cur:
            cur.execute(query, tuple(params))
            row = cur.fetchone()
            return dict(row) if row is not None else None


def eliminar_enfermedad(
    id_enfermedad: int,
    conn: psycopg.Connection[Any] | None = None,
) -> bool:
    """Elimina una enfermedad por ID. Retorna True si fue eliminada."""
    query = """
        DELETE FROM enfermedades
        WHERE id_enfermedad = %s
    """
    with managed_connection(conn) as active_conn:
        with active_conn.cursor() as cur:
            cur.execute(query, (id_enfermedad,))
            return cur.rowcount > 0
