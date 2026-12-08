"""Puerto abstracto de acceso al grafo y proveedor local por partida."""

from __future__ import annotations

from copy import deepcopy
from typing import Any, Protocol

from feature.backend.engine.catalog_data import (
    AGENTES_CATALOGO,
    CIUDADES_EGIPTO,
    MUTACIONES_POR_AGENTE,
    RUTAS_EGIPTO,
)


class GraphPort(Protocol):
    """Contrato de operaciones sobre el mapa, agentes, rutas y mutaciones."""

    def listar_agentes(self) -> list[dict[str, Any]]: ...

    def obtener_agente(self, tipo_agente: str) -> dict[str, Any] | None: ...

    def listar_ciudades(self) -> list[dict[str, Any]]: ...

    def obtener_ciudad(self, identificador: str) -> dict[str, Any] | None: ...

    def listar_rutas(self, id_partida: int | None = None) -> list[dict[str, Any]]: ...

    def listar_mutaciones(self, tipo_agente: str) -> list[dict[str, Any]]: ...

    def inicializar_estado_partida(self, id_partida: int, tipo_agente: str) -> None: ...

    def obtener_mutaciones_adquiridas(self, id_partida: int) -> list[dict[str, Any]]: ...

    def registrar_mutacion_adquirida(
        self,
        id_partida: int,
        id_mutacion: str,
        dia: int,
    ) -> dict[str, Any]: ...

    def actualizar_ruta_partida(
        self,
        id_partida: int,
        id_ruta: str,
        flujo: float,
        estado: str,
    ) -> dict[str, Any]: ...

    def registrar_contagio_ciudad(
        self,
        id_partida: int,
        origen: str,
        destino: str,
        dia: int,
    ) -> None: ...

    def obtener_cadena_contagio(self, id_partida: int) -> list[dict[str, Any]]: ...

    def limpiar_estado_partida(self, id_partida: int) -> None: ...


class LocalGraphProvider:
    """Implementacion local en memoria del puerto de grafo con estado aislado por partida."""

    def __init__(self) -> None:
        self._rutas_por_partida: dict[int, dict[str, dict[str, Any]]] = {}
        self._mutaciones_por_partida: dict[int, list[dict[str, Any]]] = {}
        self._contagios_por_partida: dict[int, list[dict[str, Any]]] = {}

    def listar_agentes(self) -> list[dict[str, Any]]:
        """Retorna el catalogo completo de agentes disponibles."""
        return [deepcopy(agente) for agente in AGENTES_CATALOGO]

    def obtener_agente(self, tipo_agente: str) -> dict[str, Any] | None:
        """Busca un agente por su codigo oficial."""
        codigo = tipo_agente.strip().upper()
        for agente in AGENTES_CATALOGO:
            if agente["tipo_agente"] == codigo:
                return deepcopy(agente)
        return None

    def listar_ciudades(self) -> list[dict[str, Any]]:
        """Retorna las ciudades configuradas del mapa de Egipto."""
        return [deepcopy(ciudad) for ciudad in CIUDADES_EGIPTO]

    def obtener_ciudad(self, identificador: str) -> dict[str, Any] | None:
        """Busca una ciudad por su id estable (ej. EGY_001) o por nombre."""
        objetivo = identificador.strip().lower()
        for ciudad in CIUDADES_EGIPTO:
            if ciudad["id"].lower() == objetivo or ciudad["nombre"].lower() == objetivo:
                return deepcopy(ciudad)
        return None

    def _crear_rutas_base(self) -> dict[str, dict[str, Any]]:
        """Genera una copia limpia de las rutas en estado abierto."""
        rutas: dict[str, dict[str, Any]] = {}
        for ruta in RUTAS_EGIPTO:
            rutas[ruta["id_ruta"]] = {
                "id_ruta": ruta["id_ruta"],
                "origen": ruta["origen"],
                "destino": ruta["destino"],
                "tipo": ruta["tipo"],
                "flujo": float(ruta["flujo_base"]),
                "flujo_base": float(ruta["flujo_base"]),
                "estado": "ABIERTA",
            }
        return rutas

    def inicializar_estado_partida(self, id_partida: int, tipo_agente: str) -> None:
        """Crea el estado independiente de rutas, mutaciones y contagios de una partida."""
        _ = tipo_agente
        self._rutas_por_partida[id_partida] = self._crear_rutas_base()
        self._mutaciones_por_partida[id_partida] = []
        self._contagios_por_partida[id_partida] = []

    def listar_rutas(self, id_partida: int | None = None) -> list[dict[str, Any]]:
        """Lista las rutas base o el estado dinamico de rutas de una partida."""
        if id_partida is None:
            return list(self._crear_rutas_base().values())
        if id_partida not in self._rutas_por_partida:
            self._rutas_por_partida[id_partida] = self._crear_rutas_base()
        return [deepcopy(ruta) for ruta in self._rutas_por_partida[id_partida].values()]

    def listar_mutaciones(self, tipo_agente: str) -> list[dict[str, Any]]:
        """Retorna el arbol de mutaciones definido para un tipo de agente."""
        codigo = tipo_agente.strip().upper()
        mutaciones = MUTACIONES_POR_AGENTE.get(codigo, ())
        return [deepcopy(mut) for mut in mutaciones]

    def obtener_mutaciones_adquiridas(self, id_partida: int) -> list[dict[str, Any]]:
        """Retorna el historial ordenado de mutaciones compradas en una partida."""
        return deepcopy(self._mutaciones_por_partida.get(id_partida, []))

    def registrar_mutacion_adquirida(
        self,
        id_partida: int,
        id_mutacion: str,
        dia: int,
    ) -> dict[str, Any]:
        """Registra la adquisicion de una mutacion en el dia indicado."""
        lista = self._mutaciones_por_partida.setdefault(id_partida, [])
        registro = {"id_mutacion": id_mutacion, "dia": int(dia)}
        lista.append(registro)
        return deepcopy(registro)

    def actualizar_ruta_partida(
        self,
        id_partida: int,
        id_ruta: str,
        flujo: float,
        estado: str,
    ) -> dict[str, Any]:
        """Actualiza el flujo y el estado operativo de una ruta en una partida."""
        rutas = self._rutas_por_partida.setdefault(id_partida, self._crear_rutas_base())
        if id_ruta not in rutas:
            raise ValueError(f"Ruta desconocida: {id_ruta}")
        rutas[id_ruta]["flujo"] = round(max(0.0, min(1.0, float(flujo))), 3)
        rutas[id_ruta]["estado"] = estado
        return deepcopy(rutas[id_ruta])

    def registrar_contagio_ciudad(
        self,
        id_partida: int,
        origen: str,
        destino: str,
        dia: int,
    ) -> None:
        """Guarda el primer salto de contagio hacia una ciudad destino."""
        cadena = self._contagios_por_partida.setdefault(id_partida, [])
        if any(item["destino"] == destino for item in cadena):
            return
        cadena.append({"origen": origen, "destino": destino, "dia": int(dia)})

    def obtener_cadena_contagio(self, id_partida: int) -> list[dict[str, Any]]:
        """Retorna los saltos de propagacion registrados entre ciudades."""
        return deepcopy(self._contagios_por_partida.get(id_partida, []))

    def limpiar_estado_partida(self, id_partida: int) -> None:
        """Elimina el estado dinamico asociado a una partida borrada."""
        self._rutas_por_partida.pop(id_partida, None)
        self._mutaciones_por_partida.pop(id_partida, None)
        self._contagios_por_partida.pop(id_partida, None)


# Instancia activa del puerto de grafo usada por los servicios del backend.
_active_graph_port: GraphPort = LocalGraphProvider()


def get_graph_port() -> GraphPort:
    """Devuelve el proveedor de grafo actualmente registrado."""
    return _active_graph_port


def set_graph_port(provider: GraphPort) -> None:
    """Reemplaza el proveedor de grafo activo por otra implementacion compatible."""
    global _active_graph_port
    _active_graph_port = provider
