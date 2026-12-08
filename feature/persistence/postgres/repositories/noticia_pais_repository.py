"""Repositorio para la tabla `noticia_pais`."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

import psycopg
from psycopg.rows import dict_row

from feature.persistence.postgres.connection import managed_connection, transaction


def _validar_dia(dia: int) -> int:
    if not isinstance(dia, int) or isinstance(dia, bool) or dia < 0:
        raise ValueError(f"dia debe ser un entero >= 0, recibido: {dia!r}.")
    return dia


def _validar_texto(valor: str, campo: str) -> str:
    if not isinstance(valor, str) or not valor.strip():
        raise ValueError(f"El campo '{campo}' debe ser un texto no vacío.")
    return valor.strip()


def crear_noticia(
    id_partida: int,
    dia: int,
    titulo: str,
    descripcion: str,
    conn: psycopg.Connection[Any] | None = None,
) -> dict[str, Any]:
    """Registra una noticia o evento del país para una partida y un día."""
    dia_valido = _validar_dia(dia)
    titulo_limpio = _validar_texto(titulo, "titulo")
    descripcion_limpia = _validar_texto(descripcion, "descripcion")

    query = """
        INSERT INTO noticia_pais (id_partida, dia, titulo, descripcion)
        VALUES (%s, %s, %s, %s)
        RETURNING id_noticia, id_partida, dia, titulo, descripcion
    """
    with managed_connection(conn) as active_conn:
        with active_conn.cursor(row_factory=dict_row) as cur:
            cur.execute(query, (id_partida, dia_valido, titulo_limpio, descripcion_limpia))
            row = cur.fetchone()
            assert row is not None
            return dict(row)


def crear_noticias_lote(
    id_partida: int,
    dia: int,
    noticias: Sequence[dict[str, str]],
    conn: psycopg.Connection[Any] | None = None,
) -> list[dict[str, Any]]:
    """Inserta múltiples noticias de un mismo día en una sola transacción."""
    _validar_dia(dia)
    resultados: list[dict[str, Any]] = []

    with transaction(conn) as tx_conn:
        for item in noticias:
            fila = crear_noticia(
                id_partida=id_partida,
                dia=dia,
                titulo=item["titulo"],
                descripcion=item["descripcion"],
                conn=tx_conn,
            )
            resultados.append(fila)

    return resultados


def obtener_noticia_por_id(
    id_noticia: int,
    conn: psycopg.Connection[Any] | None = None,
) -> dict[str, Any] | None:
    """Obtiene una noticia por su ID serial."""
    query = """
        SELECT id_noticia, id_partida, dia, titulo, descripcion
        FROM noticia_pais
        WHERE id_noticia = %s
    """
    with managed_connection(conn) as active_conn:
        with active_conn.cursor(row_factory=dict_row) as cur:
            cur.execute(query, (id_noticia,))
            row = cur.fetchone()
            return dict(row) if row is not None else None


def listar_noticias_por_partida(
    id_partida: int,
    dia: int | None = None,
    limit: int = 100,
    offset: int = 0,
    conn: psycopg.Connection[Any] | None = None,
) -> list[dict[str, Any]]:
    """Lista las noticias de una partida, opcionalmente filtradas por día."""
    params: list[Any] = [id_partida]
    filtro_dia = ""
    if dia is not None:
        filtro_dia = "AND dia = %s"
        params.append(_validar_dia(dia))

    params.extend([limit, offset])
    query = f"""
        SELECT id_noticia, id_partida, dia, titulo, descripcion
        FROM noticia_pais
        WHERE id_partida = %s
        {filtro_dia}
        ORDER BY dia DESC, id_noticia DESC
        LIMIT %s OFFSET %s
    """
    with managed_connection(conn) as active_conn:
        with active_conn.cursor(row_factory=dict_row) as cur:
            cur.execute(query, tuple(params))
            return [dict(row) for row in cur.fetchall()]


def actualizar_noticia(
    id_noticia: int,
    titulo: str | None = None,
    descripcion: str | None = None,
    conn: psycopg.Connection[Any] | None = None,
) -> dict[str, Any] | None:
    """Actualiza el título y/o descripción de una noticia existente."""
    set_clauses: list[str] = []
    params: list[Any] = []

    if titulo is not None:
        set_clauses.append("titulo = %s")
        params.append(_validar_texto(titulo, "titulo"))
    if descripcion is not None:
        set_clauses.append("descripcion = %s")
        params.append(_validar_texto(descripcion, "descripcion"))

    if not set_clauses:
        return obtener_noticia_por_id(id_noticia, conn=conn)

    params.append(id_noticia)
    query = f"""
        UPDATE noticia_pais
        SET {", ".join(set_clauses)}
        WHERE id_noticia = %s
        RETURNING id_noticia, id_partida, dia, titulo, descripcion
    """
    with managed_connection(conn) as active_conn:
        with active_conn.cursor(row_factory=dict_row) as cur:
            cur.execute(query, tuple(params))
            row = cur.fetchone()
            return dict(row) if row is not None else None


def eliminar_noticia(
    id_noticia: int,
    conn: psycopg.Connection[Any] | None = None,
) -> bool:
    """Elimina una noticia por su ID serial."""
    query = """
        DELETE FROM noticia_pais
        WHERE id_noticia = %s
    """
    with managed_connection(conn) as active_conn:
        with active_conn.cursor() as cur:
            cur.execute(query, (id_noticia,))
            return cur.rowcount > 0


def eliminar_noticias_por_partida(
    id_partida: int,
    conn: psycopg.Connection[Any] | None = None,
) -> int:
    """Elimina todas las noticias asociadas a una partida."""
    query = """
        DELETE FROM noticia_pais
        WHERE id_partida = %s
    """
    with managed_connection(conn) as active_conn:
        with active_conn.cursor() as cur:
            cur.execute(query, (id_partida,))
            return cur.rowcount
