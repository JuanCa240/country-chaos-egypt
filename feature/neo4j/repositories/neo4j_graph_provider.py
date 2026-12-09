"""Implementacion real en Neo4j del puerto GraphPort consumido por el backend."""

from __future__ import annotations

from typing import Any

from feature.neo4j.repositories import catalog_repository, game_graph_repository


class Neo4jGraphProvider:
    """Proveedor de grafo respaldado por Neo4j compatible 100% con feature.backend.engine.graph_port.GraphPort."""

    def listar_agentes(self) -> list[dict[str, Any]]:
        """Retorna el catalogo completo de agentes disponibles."""
        return catalog_repository.listar_agentes()

    def obtener_agente(self, tipo_agente: str) -> dict[str, Any] | None:
        """Busca un agente por su codigo oficial."""
        return catalog_repository.obtener_agente(tipo_agente)

    def listar_ciudades(self) -> list[dict[str, Any]]:
        """Retorna las ciudades configuradas del mapa de Egipto."""
        return catalog_repository.listar_ciudades()

    def obtener_ciudad(self, identificador: str) -> dict[str, Any] | None:
        """Busca una ciudad por su id estable (ej. EGY_001) o por nombre."""
        return catalog_repository.obtener_ciudad(identificador)

    def listar_rutas(self, id_partida: int | None = None) -> list[dict[str, Any]]:
        """Lista las rutas base o el estado dinamico de rutas de una partida."""
        if id_partida is None:
            return catalog_repository.listar_rutas_base()
        return game_graph_repository.listar_rutas_partida(id_partida)

    def listar_mutaciones(self, tipo_agente: str) -> list[dict[str, Any]]:
        """Retorna el arbol de mutaciones definido para un tipo de agente."""
        return catalog_repository.listar_mutaciones(tipo_agente)

    def inicializar_estado_partida(self, id_partida: int, tipo_agente: str) -> None:
        """Crea el estado independiente de rutas, enfermedad y mutaciones de una partida."""
        game_graph_repository.inicializar_estado_partida(id_partida, tipo_agente)

    def obtener_mutaciones_adquiridas(self, id_partida: int) -> list[dict[str, Any]]:
        """Retorna el historial ordenado de mutaciones compradas en una partida."""
        return game_graph_repository.obtener_mutaciones_adquiridas(id_partida)

    def obtener_mutaciones_disponibles(self, id_partida: int) -> list[dict[str, Any]]:
        """Retorna las mutaciones actualmente disponibles calculadas directamente en Neo4j."""
        return game_graph_repository.obtener_mutaciones_disponibles(id_partida)

    def registrar_mutacion_adquirida(
        self,
        id_partida: int,
        id_mutacion: str,
        dia: int,
    ) -> dict[str, Any]:
        """Registra la adquisicion de una mutacion en el dia indicado."""
        return game_graph_repository.registrar_mutacion_adquirida(
            id_partida=id_partida,
            id_mutacion=id_mutacion,
            dia=dia,
        )

    def actualizar_ruta_partida(
        self,
        id_partida: int,
        id_ruta: str,
        flujo: float,
        estado: str,
    ) -> dict[str, Any]:
        """Actualiza el flujo y el estado operativo de una ruta en una partida."""
        return game_graph_repository.actualizar_ruta_partida(
            id_partida=id_partida,
            id_ruta=id_ruta,
            flujo=flujo,
            estado=estado,
        )

    def registrar_contagio_ciudad(
        self,
        id_partida: int,
        origen: str,
        destino: str,
        dia: int,
    ) -> None:
        """Guarda el primer salto de contagio hacia una ciudad destino."""
        game_graph_repository.registrar_contagio_ciudad(
            id_partida=id_partida,
            origen=origen,
            destino=destino,
            dia=dia,
        )

    def obtener_cadena_contagio(self, id_partida: int) -> list[dict[str, Any]]:
        """Retorna los saltos de propagacion registrados entre ciudades."""
        return game_graph_repository.obtener_cadena_contagio(id_partida)

    def obtener_evolucion_enfermedad(self, id_partida: int) -> dict[str, Any] | None:
        """Retorna la evolucion completa (agente, mutaciones y contagios) de una partida."""
        return game_graph_repository.obtener_evolucion_enfermedad(id_partida)

    def limpiar_estado_partida(self, id_partida: int) -> None:
        """Elimina el estado dinamico asociado a una partida borrada."""
        game_graph_repository.limpiar_estado_partida(id_partida)
