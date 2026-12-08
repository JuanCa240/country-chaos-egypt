"""Servicios de caché de dominio e invalidación integrados con los repositorios de PostgreSQL.

Familias de claves (minúsculas separadas por ``:``):
- ``ranking:partidas:<agente>:<estado>`` (TTL por defecto: 60 s)
- ``partida:<id_partida>:estado`` (TTL por defecto: 30 s)
- ``partida:<id_partida>:resumen_dia:<dia>`` (TTL por defecto: 120 s)
- ``partida:<id_partida>:noticias:<dia_o_todas>`` (TTL por defecto: 60 s)
"""

from __future__ import annotations

from collections.abc import Sequence
from datetime import datetime
from typing import Any

from feature.persistence.postgres.repositories.historial_diario_ciudad_repository import (
    actualizar_historial_ciudad,
    obtener_totales_nacionales_por_dia,
)
from feature.persistence.postgres.repositories.noticia_pais_repository import (
    crear_noticia,
    listar_noticias_por_partida,
)
from feature.persistence.postgres.repositories.partidas_repository import (
    actualizar_estado_diario_partida,
    actualizar_puntos_partida,
    eliminar_partida,
    finalizar_partida,
    iniciar_nueva_partida,
    obtener_partida_detalle,
    registrar_avance_dia,
)
from feature.persistence.postgres.repositories.ranking_repository import (
    obtener_historial_ranking,
)
from feature.persistence.redis.services.cache_service import CacheService

TTL_RANKING_SECONDS = 60
TTL_PARTIDA_ESTADO_SECONDS = 30
TTL_RESUMEN_DIA_SECONDS = 120
TTL_NOTICIAS_SECONDS = 60

CACHE_FAMILIES: dict[str, dict[str, Any]] = {
    "ranking_partidas": {
        "patron_clave": "ranking:partidas:<agente>:<estado>[:limit:<n>:offset:<m>]",
        "fuente": "PostgreSQL (obtener_historial_ranking: JOIN partidas, jugadores, enfermedades, historial_diario_ciudad)",
        "parametros": ("tipo_agente", "estado_partida", "limit", "offset"),
        "formato": "JSON list[dict] con id_partida, nombre_jugador, nombre_enfermedad, tipo_agente, estado_partida, dia_actual, puntos_totales",
        "ttl_seconds": TTL_RANKING_SECONDS,
        "eventos_invalidacion": (
            "iniciar_nueva_partida",
            "registrar_avance_dia",
            "actualizar_estado_diario_partida",
            "actualizar_historial_ciudad",
            "finalizar_partida",
            "eliminar_partida",
        ),
    },
    "partida_estado": {
        "patron_clave": "partida:<id_partida>:estado",
        "fuente": "PostgreSQL (obtener_partida_detalle: JOIN partidas, jugadores, enfermedades)",
        "parametros": ("id_partida",),
        "formato": "JSON dict con estado actual de la partida, jugador y enfermedad",
        "ttl_seconds": TTL_PARTIDA_ESTADO_SECONDS,
        "eventos_invalidacion": (
            "registrar_avance_dia",
            "actualizar_estado_diario_partida",
            "actualizar_puntos_partida",
            "finalizar_partida",
            "eliminar_partida",
        ),
    },
    "partida_resumen_dia": {
        "patron_clave": "partida:<id_partida>:resumen_dia:<dia>",
        "fuente": "PostgreSQL (obtener_totales_nacionales_por_dia: agregación SUM/COUNT sobre historial_diario_ciudad)",
        "parametros": ("id_partida", "dia"),
        "formato": "JSON dict con ciudades_registradas, poblacion_total, sanos, infectados, muertos, puntos_ganados",
        "ttl_seconds": TTL_RESUMEN_DIA_SECONDS,
        "eventos_invalidacion": (
            "registrar_avance_dia",
            "actualizar_historial_ciudad",
            "eliminar_partida",
        ),
    },
    "partida_noticias": {
        "patron_clave": "partida:<id_partida>:noticias:<todas|dia_<n>>[:limit:<l>:offset:<o>]",
        "fuente": "PostgreSQL (listar_noticias_por_partida sobre noticia_pais)",
        "parametros": ("id_partida", "dia", "limit", "offset"),
        "formato": "JSON list[dict] con noticias del país ordenadas por día",
        "ttl_seconds": TTL_NOTICIAS_SECONDS,
        "eventos_invalidacion": (
            "crear_noticia",
            "registrar_avance_dia",
            "eliminar_partida",
        ),
    },
}


def _segmento_agente(tipo_agente: str | None) -> str:
    if tipo_agente is None or not str(tipo_agente).strip():
        return "todos"
    normalizado = str(tipo_agente).strip().lower()
    return "todos" if normalizado == "todos" else normalizado


def _segmento_estado(estado_partida: str | Sequence[str] | None) -> str:
    if estado_partida is None:
        return "todos"
    if isinstance(estado_partida, str):
        normalizado = estado_partida.strip().lower()
        return "todos" if not normalizado or normalizado == "todos" else normalizado
    valores = sorted({str(e).strip().lower() for e in estado_partida if str(e).strip()})
    if not valores or "todos" in valores:
        return "todos"
    return "_".join(valores)


def build_ranking_key(
    tipo_agente: str | None = None,
    estado_partida: str | Sequence[str] | None = None,
    limit: int | None = None,
    offset: int = 0,
) -> str:
    """Construye la clave Redis para consultas de historial/ranking."""
    base = f"ranking:partidas:{_segmento_agente(tipo_agente)}:{_segmento_estado(estado_partida)}"
    if limit is None and offset == 0:
        return base
    limit_str = "all" if limit is None else str(limit)
    return f"{base}:limit:{limit_str}:offset:{offset}"


def build_partida_estado_key(id_partida: int) -> str:
    """Construye la clave Redis para el estado/detalle actual de una partida."""
    return f"partida:{id_partida}:estado"


def build_resumen_dia_key(id_partida: int, dia: int) -> str:
    """Construye la clave Redis para los totales nacionales de una partida en un día."""
    return f"partida:{id_partida}:resumen_dia:{dia}"


def build_noticias_key(
    id_partida: int,
    dia: int | None = None,
    limit: int = 100,
    offset: int = 0,
) -> str:
    """Construye la clave Redis para el listado de noticias de una partida."""
    alcance = "todas" if dia is None else f"dia_{dia}"
    base = f"partida:{id_partida}:noticias:{alcance}"
    if limit == 100 and offset == 0:
        return base
    return f"{base}:limit:{limit}:offset:{offset}"


class GameCacheService:
    """Coordina lecturas cacheadas e invalidación explícita sobre PostgreSQL y Redis."""

    def __init__(self, cache: CacheService | None = None) -> None:
        self.cache = cache if cache is not None else CacheService()

    # ------------------------------------------------------------------
    # Lecturas con patrón Cache-Aside (con y sin metadata)
    # ------------------------------------------------------------------

    def obtener_historial_ranking_con_meta(
        self,
        tipo_agente: str | None = None,
        estado_partida: str | Sequence[str] | None = None,
        limit: int | None = None,
        offset: int = 0,
        ttl_seconds: int = TTL_RANKING_SECONDS,
    ) -> tuple[list[dict[str, Any]], dict[str, Any]]:
        key = build_ranking_key(
            tipo_agente=tipo_agente,
            estado_partida=estado_partida,
            limit=limit,
            offset=offset,
        )
        return self.cache.get_or_load(
            key=key,
            loader=lambda: obtener_historial_ranking(
                tipo_agente=tipo_agente,
                estado_partida=estado_partida,
                limit=limit,
                offset=offset,
            ),
            ttl_seconds=ttl_seconds,
        )

    def obtener_historial_ranking(
        self,
        tipo_agente: str | None = None,
        estado_partida: str | Sequence[str] | None = None,
        limit: int | None = None,
        offset: int = 0,
        ttl_seconds: int = TTL_RANKING_SECONDS,
    ) -> list[dict[str, Any]]:
        datos, _ = self.obtener_historial_ranking_con_meta(
            tipo_agente=tipo_agente,
            estado_partida=estado_partida,
            limit=limit,
            offset=offset,
            ttl_seconds=ttl_seconds,
        )
        return datos

    def obtener_detalle_partida_con_meta(
        self,
        id_partida: int,
        ttl_seconds: int = TTL_PARTIDA_ESTADO_SECONDS,
    ) -> tuple[dict[str, Any] | None, dict[str, Any]]:
        key = build_partida_estado_key(id_partida)
        return self.cache.get_or_load(
            key=key,
            loader=lambda: obtener_partida_detalle(id_partida),
            ttl_seconds=ttl_seconds,
            cache_none=False,
        )

    def obtener_detalle_partida(
        self,
        id_partida: int,
        ttl_seconds: int = TTL_PARTIDA_ESTADO_SECONDS,
    ) -> dict[str, Any] | None:
        datos, _ = self.obtener_detalle_partida_con_meta(
            id_partida=id_partida,
            ttl_seconds=ttl_seconds,
        )
        return datos

    def obtener_totales_nacionales_dia_con_meta(
        self,
        id_partida: int,
        dia: int,
        ttl_seconds: int = TTL_RESUMEN_DIA_SECONDS,
    ) -> tuple[dict[str, Any], dict[str, Any]]:
        key = build_resumen_dia_key(id_partida, dia)
        return self.cache.get_or_load(
            key=key,
            loader=lambda: obtener_totales_nacionales_por_dia(id_partida=id_partida, dia=dia),
            ttl_seconds=ttl_seconds,
        )

    def obtener_totales_nacionales_dia(
        self,
        id_partida: int,
        dia: int,
        ttl_seconds: int = TTL_RESUMEN_DIA_SECONDS,
    ) -> dict[str, Any]:
        datos, _ = self.obtener_totales_nacionales_dia_con_meta(
            id_partida=id_partida,
            dia=dia,
            ttl_seconds=ttl_seconds,
        )
        return datos

    def listar_noticias_partida_con_meta(
        self,
        id_partida: int,
        dia: int | None = None,
        limit: int = 100,
        offset: int = 0,
        ttl_seconds: int = TTL_NOTICIAS_SECONDS,
    ) -> tuple[list[dict[str, Any]], dict[str, Any]]:
        key = build_noticias_key(id_partida=id_partida, dia=dia, limit=limit, offset=offset)
        return self.cache.get_or_load(
            key=key,
            loader=lambda: listar_noticias_por_partida(
                id_partida=id_partida,
                dia=dia,
                limit=limit,
                offset=offset,
            ),
            ttl_seconds=ttl_seconds,
        )

    def listar_noticias_partida(
        self,
        id_partida: int,
        dia: int | None = None,
        limit: int = 100,
        offset: int = 0,
        ttl_seconds: int = TTL_NOTICIAS_SECONDS,
    ) -> list[dict[str, Any]]:
        datos, _ = self.listar_noticias_partida_con_meta(
            id_partida=id_partida,
            dia=dia,
            limit=limit,
            offset=offset,
            ttl_seconds=ttl_seconds,
        )
        return datos

    # ------------------------------------------------------------------
    # Invalidación explícita de claves afectadas
    # ------------------------------------------------------------------

    def invalidar_ranking(self) -> int:
        """Elimina todas las variantes cacheadas del ranking/historial."""
        return self.cache.delete_by_pattern("ranking:partidas:*")

    def invalidar_partida_estado(self, id_partida: int) -> int:
        """Elimina el caché del estado/detalle de una partida."""
        return self.cache.delete(build_partida_estado_key(id_partida))

    def invalidar_resumen_dia(self, id_partida: int, dia: int | None = None) -> int:
        """Elimina el caché de totales nacionales de un día o de todos los días de la partida."""
        if dia is not None:
            return self.cache.delete(build_resumen_dia_key(id_partida, dia))
        return self.cache.delete_by_pattern(f"partida:{id_partida}:resumen_dia:*")

    def invalidar_noticias_partida(self, id_partida: int) -> int:
        """Elimina las claves cacheadas de noticias de una partida."""
        return self.cache.delete_by_pattern(f"partida:{id_partida}:noticias:*")

    def invalidar_cache_partida_completa(self, id_partida: int) -> int:
        """Elimina todas las claves cacheadas de una partida y del ranking global."""
        eliminadas_partida = self.cache.delete_by_pattern(f"partida:{id_partida}:*")
        eliminadas_ranking = self.invalidar_ranking()
        return eliminadas_partida + eliminadas_ranking

    # ------------------------------------------------------------------
    # Escrituras en PostgreSQL con invalidación automática en Redis
    # ------------------------------------------------------------------

    def iniciar_nueva_partida_con_invalidacion(
        self,
        nombre_jugador: str,
        nombre_enfermedad: str,
        tipo_agente: str,
        ciudad_paciente_cero: str,
        estado_inicial: str = "EN_CURSO",
        puntos_iniciales: int = 0,
    ) -> dict[str, Any]:
        resultado = iniciar_nueva_partida(
            nombre_jugador=nombre_jugador,
            nombre_enfermedad=nombre_enfermedad,
            tipo_agente=tipo_agente,
            ciudad_paciente_cero=ciudad_paciente_cero,
            estado_inicial=estado_inicial,
            puntos_iniciales=puntos_iniciales,
        )
        self.invalidar_ranking()
        return resultado

    def registrar_avance_dia_con_invalidacion(
        self,
        id_partida: int,
        dia: int,
        puntos_saldo: int,
        nivel_alerta: str,
        progreso_cura: int,
        registros_ciudades: Sequence[dict[str, Any]],
        noticias: Sequence[dict[str, str]] | None = None,
        estado_partida: str | None = None,
    ) -> dict[str, Any]:
        resultado = registrar_avance_dia(
            id_partida=id_partida,
            dia=dia,
            puntos_saldo=puntos_saldo,
            nivel_alerta=nivel_alerta,
            progreso_cura=progreso_cura,
            registros_ciudades=registros_ciudades,
            noticias=noticias,
            estado_partida=estado_partida,
        )
        self.invalidar_partida_estado(id_partida)
        self.invalidar_resumen_dia(id_partida, dia)
        self.invalidar_noticias_partida(id_partida)
        self.invalidar_ranking()
        return resultado

    def actualizar_puntos_partida_con_invalidacion(
        self,
        id_partida: int,
        puntos: int,
    ) -> dict[str, Any] | None:
        resultado = actualizar_puntos_partida(id_partida=id_partida, puntos=puntos)
        if resultado is not None:
            self.invalidar_partida_estado(id_partida)
        return resultado

    def actualizar_estado_diario_partida_con_invalidacion(
        self,
        id_partida: int,
        dia_actual: int,
        puntos: int,
        nivel_alerta: str,
        progreso_cura: int,
        estado_partida: str | None = None,
    ) -> dict[str, Any] | None:
        resultado = actualizar_estado_diario_partida(
            id_partida=id_partida,
            dia_actual=dia_actual,
            puntos=puntos,
            nivel_alerta=nivel_alerta,
            progreso_cura=progreso_cura,
            estado_partida=estado_partida,
        )
        if resultado is not None:
            self.invalidar_partida_estado(id_partida)
            self.invalidar_ranking()
        return resultado

    def actualizar_historial_ciudad_con_invalidacion(
        self,
        id_historial_diario_ciudad: int,
        sanos: int,
        infectados: int,
        muertos: int,
        puntos_ganados: int,
    ) -> dict[str, Any] | None:
        resultado = actualizar_historial_ciudad(
            id_historial_diario_ciudad=id_historial_diario_ciudad,
            sanos=sanos,
            infectados=infectados,
            muertos=muertos,
            puntos_ganados=puntos_ganados,
        )
        if resultado is not None:
            self.invalidar_resumen_dia(int(resultado["id_partida"]), int(resultado["dia"]))
            self.invalidar_ranking()
        return resultado

    def finalizar_partida_con_invalidacion(
        self,
        id_partida: int,
        estado_final: str,
        fecha_fin: datetime | None = None,
    ) -> dict[str, Any] | None:
        resultado = finalizar_partida(
            id_partida=id_partida,
            estado_final=estado_final,
            fecha_fin=fecha_fin,
        )
        if resultado is not None:
            self.invalidar_partida_estado(id_partida)
            self.invalidar_ranking()
        return resultado

    def crear_noticia_con_invalidacion(
        self,
        id_partida: int,
        dia: int,
        titulo: str,
        descripcion: str,
    ) -> dict[str, Any]:
        resultado = crear_noticia(
            id_partida=id_partida,
            dia=dia,
            titulo=titulo,
            descripcion=descripcion,
        )
        self.invalidar_noticias_partida(id_partida)
        return resultado

    def eliminar_partida_con_invalidacion(
        self,
        id_partida: int,
        eliminar_dependencias: bool = False,
    ) -> bool:
        eliminada = eliminar_partida(
            id_partida=id_partida,
            eliminar_dependencias=eliminar_dependencias,
        )
        if eliminada:
            self.invalidar_cache_partida_completa(id_partida)
        return eliminada


_default_game_cache = GameCacheService()


def obtener_historial_ranking_cacheado(
    tipo_agente: str | None = None,
    estado_partida: str | Sequence[str] | None = None,
    limit: int | None = None,
    offset: int = 0,
    ttl_seconds: int = TTL_RANKING_SECONDS,
) -> list[dict[str, Any]]:
    return _default_game_cache.obtener_historial_ranking(
        tipo_agente=tipo_agente,
        estado_partida=estado_partida,
        limit=limit,
        offset=offset,
        ttl_seconds=ttl_seconds,
    )


def obtener_detalle_partida_cacheado(
    id_partida: int,
    ttl_seconds: int = TTL_PARTIDA_ESTADO_SECONDS,
) -> dict[str, Any] | None:
    return _default_game_cache.obtener_detalle_partida(
        id_partida=id_partida,
        ttl_seconds=ttl_seconds,
    )


def obtener_totales_nacionales_dia_cacheado(
    id_partida: int,
    dia: int,
    ttl_seconds: int = TTL_RESUMEN_DIA_SECONDS,
) -> dict[str, Any]:
    return _default_game_cache.obtener_totales_nacionales_dia(
        id_partida=id_partida,
        dia=dia,
        ttl_seconds=ttl_seconds,
    )


def listar_noticias_partida_cacheado(
    id_partida: int,
    dia: int | None = None,
    limit: int = 100,
    offset: int = 0,
    ttl_seconds: int = TTL_NOTICIAS_SECONDS,
) -> list[dict[str, Any]]:
    return _default_game_cache.listar_noticias_partida(
        id_partida=id_partida,
        dia=dia,
        limit=limit,
        offset=offset,
        ttl_seconds=ttl_seconds,
    )


def invalidar_ranking() -> int:
    return _default_game_cache.invalidar_ranking()


def invalidar_partida_estado(id_partida: int) -> int:
    return _default_game_cache.invalidar_partida_estado(id_partida)


def invalidar_resumen_dia(id_partida: int, dia: int | None = None) -> int:
    return _default_game_cache.invalidar_resumen_dia(id_partida, dia)


def invalidar_noticias_partida(id_partida: int) -> int:
    return _default_game_cache.invalidar_noticias_partida(id_partida)


def invalidar_cache_partida_completa(id_partida: int) -> int:
    return _default_game_cache.invalidar_cache_partida_completa(id_partida)


def iniciar_nueva_partida_con_invalidacion(
    nombre_jugador: str,
    nombre_enfermedad: str,
    tipo_agente: str,
    ciudad_paciente_cero: str,
    estado_inicial: str = "EN_CURSO",
    puntos_iniciales: int = 0,
) -> dict[str, Any]:
    return _default_game_cache.iniciar_nueva_partida_con_invalidacion(
        nombre_jugador=nombre_jugador,
        nombre_enfermedad=nombre_enfermedad,
        tipo_agente=tipo_agente,
        ciudad_paciente_cero=ciudad_paciente_cero,
        estado_inicial=estado_inicial,
        puntos_iniciales=puntos_iniciales,
    )


def registrar_avance_dia_con_invalidacion(
    id_partida: int,
    dia: int,
    puntos_saldo: int,
    nivel_alerta: str,
    progreso_cura: int,
    registros_ciudades: Sequence[dict[str, Any]],
    noticias: Sequence[dict[str, str]] | None = None,
    estado_partida: str | None = None,
) -> dict[str, Any]:
    return _default_game_cache.registrar_avance_dia_con_invalidacion(
        id_partida=id_partida,
        dia=dia,
        puntos_saldo=puntos_saldo,
        nivel_alerta=nivel_alerta,
        progreso_cura=progreso_cura,
        registros_ciudades=registros_ciudades,
        noticias=noticias,
        estado_partida=estado_partida,
    )


def actualizar_puntos_partida_con_invalidacion(
    id_partida: int,
    puntos: int,
) -> dict[str, Any] | None:
    return _default_game_cache.actualizar_puntos_partida_con_invalidacion(
        id_partida=id_partida,
        puntos=puntos,
    )


def actualizar_estado_diario_partida_con_invalidacion(
    id_partida: int,
    dia_actual: int,
    puntos: int,
    nivel_alerta: str,
    progreso_cura: int,
    estado_partida: str | None = None,
) -> dict[str, Any] | None:
    return _default_game_cache.actualizar_estado_diario_partida_con_invalidacion(
        id_partida=id_partida,
        dia_actual=dia_actual,
        puntos=puntos,
        nivel_alerta=nivel_alerta,
        progreso_cura=progreso_cura,
        estado_partida=estado_partida,
    )


def actualizar_historial_ciudad_con_invalidacion(
    id_historial_diario_ciudad: int,
    sanos: int,
    infectados: int,
    muertos: int,
    puntos_ganados: int,
) -> dict[str, Any] | None:
    return _default_game_cache.actualizar_historial_ciudad_con_invalidacion(
        id_historial_diario_ciudad=id_historial_diario_ciudad,
        sanos=sanos,
        infectados=infectados,
        muertos=muertos,
        puntos_ganados=puntos_ganados,
    )


def finalizar_partida_con_invalidacion(
    id_partida: int,
    estado_final: str,
    fecha_fin: datetime | None = None,
) -> dict[str, Any] | None:
    return _default_game_cache.finalizar_partida_con_invalidacion(
        id_partida=id_partida,
        estado_final=estado_final,
        fecha_fin=fecha_fin,
    )


def crear_noticia_con_invalidacion(
    id_partida: int,
    dia: int,
    titulo: str,
    descripcion: str,
) -> dict[str, Any]:
    return _default_game_cache.crear_noticia_con_invalidacion(
        id_partida=id_partida,
        dia=dia,
        titulo=titulo,
        descripcion=descripcion,
    )


def eliminar_partida_con_invalidacion(
    id_partida: int,
    eliminar_dependencias: bool = False,
) -> bool:
    return _default_game_cache.eliminar_partida_con_invalidacion(
        id_partida=id_partida,
        eliminar_dependencias=eliminar_dependencias,
    )
