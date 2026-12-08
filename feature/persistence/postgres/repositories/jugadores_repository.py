"""Repositorio para la tabla `jugadores`."""

from __future__ import annotations

from typing import Any

import psycopg
from psycopg.rows import dict_row

from feature.persistence.postgres.connection import managed_connection


def _validar_nombre(nombre: str) -> str:
    if not isinstance(nombre, str) or not nombre.strip():
        raise ValueError("El nombre del jugador debe ser un texto no vacío.")
    return nombre.strip()


def crear_jugador(
    nombre: str,
    conn: psycopg.Connection[Any] | None = None,
) -> dict[str, Any]:
    """Inserta un nuevo jugador y retorna el registro creado."""
    nombre_limpio = _validar_nombre(nombre)
    query = """
        INSERT INTO jugadores (nombre)
        VALUES (%s)
        RETURNING id_jugador, nombre
    """
    with managed_connection(conn) as active_conn:
        with active_conn.cursor(row_factory=dict_row) as cur:
            cur.execute(query, (nombre_limpio,))
            row = cur.fetchone()
            assert row is not None
            return dict(row)


def obtener_o_crear_jugador(
    nombre: str,
    conn: psycopg.Connection[Any] | None = None,
) -> dict[str, Any]:
    """Obtiene un jugador existente por nombre único o lo crea si no existe."""
    nombre_limpio = _validar_nombre(nombre)
    select_query = """
        SELECT id_jugador, nombre
        FROM jugadores
        WHERE nombre = %s
    """
    insert_query = """
        INSERT INTO jugadores (nombre)
        VALUES (%s)
        ON CONFLICT (nombre) DO NOTHING
        RETURNING id_jugador, nombre
    """
    with managed_connection(conn) as active_conn:
        with active_conn.cursor(row_factory=dict_row) as cur:
            cur.execute(select_query, (nombre_limpio,))
            existente = cur.fetchone()
            if existente is not None:
                return dict(existente)

            cur.execute(insert_query, (nombre_limpio,))
            creado = cur.fetchone()
            if creado is not None:
                return dict(creado)

            cur.execute(select_query, (nombre_limpio,))
            row = cur.fetchone()
            assert row is not None
            return dict(row)


def obtener_jugador_por_id(
    id_jugador: int,
    conn: psycopg.Connection[Any] | None = None,
) -> dict[str, Any] | None:
    """Obtiene un jugador por su ID serial."""
    query = """
        SELECT id_jugador, nombre
        FROM jugadores
        WHERE id_jugador = %s
    """
    with managed_connection(conn) as active_conn:
        with active_conn.cursor(row_factory=dict_row) as cur:
            cur.execute(query, (id_jugador,))
            row = cur.fetchone()
            return dict(row) if row is not None else None


def obtener_jugador_por_nombre(
    nombre: str,
    conn: psycopg.Connection[Any] | None = None,
) -> dict[str, Any] | None:
    """Obtiene un jugador por su nombre único."""
    nombre_limpio = _validar_nombre(nombre)
    query = """
        SELECT id_jugador, nombre
        FROM jugadores
        WHERE nombre = %s
    """
    with managed_connection(conn) as active_conn:
        with active_conn.cursor(row_factory=dict_row) as cur:
            cur.execute(query, (nombre_limpio,))
            row = cur.fetchone()
            return dict(row) if row is not None else None


def listar_jugadores(
    limit: int = 100,
    offset: int = 0,
    conn: psycopg.Connection[Any] | None = None,
) -> list[dict[str, Any]]:
    """Lista los jugadores registrados ordenados por ID."""
    query = """
        SELECT id_jugador, nombre
        FROM jugadores
        ORDER BY id_jugador ASC
        LIMIT %s OFFSET %s
    """
    with managed_connection(conn) as active_conn:
        with active_conn.cursor(row_factory=dict_row) as cur:
            cur.execute(query, (limit, offset))
            return [dict(row) for row in cur.fetchall()]


def actualizar_jugador(
    id_jugador: int,
    nombre: str,
    conn: psycopg.Connection[Any] | None = None,
) -> dict[str, Any] | None:
    """Actualiza el nombre de un jugador existente."""
    nombre_limpio = _validar_nombre(nombre)
    query = """
        UPDATE jugadores
        SET nombre = %s
        WHERE id_jugador = %s
        RETURNING id_jugador, nombre
    """
    with managed_connection(conn) as active_conn:
        with active_conn.cursor(row_factory=dict_row) as cur:
            cur.execute(query, (nombre_limpio, id_jugador))
            row = cur.fetchone()
            return dict(row) if row is not None else None


def eliminar_jugador(
    id_jugador: int,
    conn: psycopg.Connection[Any] | None = None,
) -> bool:
    """Elimina un jugador por ID. Retorna True si fue eliminado."""
    query = """
        DELETE FROM jugadores
        WHERE id_jugador = %s
    """
    with managed_connection(conn) as active_conn:
        with active_conn.cursor() as cur:
            cur.execute(query, (id_jugador,))
            return cur.rowcount > 0
