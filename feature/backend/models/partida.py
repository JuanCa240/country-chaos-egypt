"""Modelos Pydantic para creacion, estado, turnos e historial de partidas."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field, field_validator

from feature.backend.models.catalogo import MutacionItemResponse, RutaResponse
from feature.backend.models.common import (
    EstadoFinalPartida,
    EstadoPartida,
    NivelAlerta,
    TipoAgente,
)


class CrearPartidaRequest(BaseModel):
    """Datos de entrada para iniciar una nueva partida."""

    nombre_jugador: str = Field(default="Jugador", min_length=1, max_length=60)
    nombre_enfermedad: str = Field(min_length=1, max_length=50)
    tipo_agente: TipoAgente
    ciudad_paciente_cero: str = Field(min_length=1, max_length=60)

    @field_validator("nombre_jugador", "nombre_enfermedad", "ciudad_paciente_cero")
    @classmethod
    def validar_texto_no_vacio(cls, valor: str) -> str:
        """Elimina espacios sobrantes y rechaza cadenas vacias."""
        limpio = valor.strip()
        if not limpio:
            raise ValueError("El campo no puede estar vacio.")
        return limpio


class AvanzarDiaRequest(BaseModel):
    """Parametros de entrada para avanzar uno o varios dias de simulacion."""

    dias: int = Field(default=1, ge=1, le=30)


class ComprarMutacionRequest(BaseModel):
    """Parametros de entrada para adquirir una mutacion en una partida."""

    id_mutacion: str = Field(min_length=1, max_length=60)

    @field_validator("id_mutacion")
    @classmethod
    def limpiar_id_mutacion(cls, valor: str) -> str:
        """Normaliza el identificador de la mutacion."""
        limpio = valor.strip().upper()
        if not limpio:
            raise ValueError("id_mutacion no puede estar vacio.")
        return limpio


class FinalizarPartidaRequest(BaseModel):
    """Parametros de entrada para cerrar manualmente una partida."""

    estado_final: EstadoFinalPartida


class PartidaResumenResponse(BaseModel):
    """Datos principales de una partida registrada."""

    id_partida: int = Field(ge=1)
    id_jugador: int = Field(ge=1)
    nombre_jugador: str | None = None
    id_enfermedad: int = Field(ge=1)
    nombre_enfermedad: str | None = None
    tipo_agente: TipoAgente | None = None
    ciudad_paciente_cero: str | None = None
    fecha_inicio: datetime
    fecha_fin: datetime | None = None
    estado_partida: EstadoPartida
    dia_actual: int = Field(ge=0)
    puntos: int = Field(ge=0)
    nivel_alerta: NivelAlerta
    progreso_cura: int = Field(ge=0, le=100)


class IndicadoresGlobalesResponse(BaseModel):
    """Totales nacionales acumulados en el dia consultado."""

    dia_actual: int = Field(ge=0)
    poblacion: int = Field(ge=0)
    sanos: int = Field(ge=0)
    infectados: int = Field(ge=0)
    muertos: int = Field(ge=0)
    progreso_cura: int = Field(ge=0, le=100)
    puntos: int = Field(ge=0)
    puntos_ganados_dia: int = Field(ge=0)
    nivel_alerta: NivelAlerta


class EstadoCiudadResponse(BaseModel):
    """Estado epidemiologico y atributos de una ciudad en la partida."""

    id: str
    nombre: str
    x: float
    y: float
    poblacion: int = Field(ge=0)
    sanos: int = Field(ge=0)
    infectados: int = Field(ge=0)
    muertos: int = Field(ge=0)
    puntos_ganados: int = Field(ge=0)
    clima: str
    altitud: str
    higiene: int = Field(ge=0, le=100)
    agua: int = Field(ge=0, le=100)
    hospitales: int = Field(ge=0, le=100)
    densidad: int = Field(ge=0, le=100)


class NoticiaResponse(BaseModel):
    """Noticia o evento generado durante una partida."""

    id_noticia: int = Field(ge=1)
    id_partida: int = Field(ge=1)
    dia: int = Field(ge=0)
    titulo: str
    descripcion: str


class ContagioCiudadResponse(BaseModel):
    """Registro de propagacion desde una ciudad origen hacia una ciudad destino."""

    origen: str
    destino: str
    dia: int = Field(ge=0)


class EvolucionMutacionItemResponse(BaseModel):
    """Registro cronologico de una mutacion adquirida en el grafo."""

    id_mutacion: str
    nombre: str
    categoria: str
    dia: int = Field(ge=0)
    orden: int = Field(ge=1)
    prerrequisitos: list[str] = Field(default_factory=list)


class EvolucionEnfermedadResponse(BaseModel):
    """Evolucion completa de la enfermedad y cadena de contagio desde Neo4j."""

    id_partida: int = Field(ge=1)
    tipo_agente: TipoAgente
    nombre_agente: str
    mutaciones: list[EvolucionMutacionItemResponse] = Field(default_factory=list)
    cadena_contagio: list[ContagioCiudadResponse] = Field(default_factory=list)


class EstadoJuegoResponse(BaseModel):
    """Fotografia completa de una partida para renderizar la pantalla en vivo."""

    partida: PartidaResumenResponse
    indicadores: IndicadoresGlobalesResponse
    ciudades: list[EstadoCiudadResponse]
    rutas: list[RutaResponse]
    mutaciones: list[MutacionItemResponse]
    noticias: list[NoticiaResponse]
    cadena_contagio: list[ContagioCiudadResponse] = Field(default_factory=list)


class MutacionAdquiridaResponse(BaseModel):
    """Respuesta tras comprar una mutacion en una partida."""

    id_partida: int = Field(ge=1)
    mutacion: MutacionItemResponse
    puntos_restantes: int = Field(ge=0)
    mutaciones: list[MutacionItemResponse]


class HistorialGlobalItemResponse(BaseModel):
    """Registro historico global de un dia de la partida."""

    id_partida_diario_global: int = Field(ge=1)
    id_partida: int = Field(ge=1)
    dia: int = Field(ge=0)
    progreso_cura: int = Field(ge=0, le=100)
    nivel_alerta: NivelAlerta


class HistorialCiudadItemResponse(BaseModel):
    """Registro historico de una ciudad en un dia especifico."""

    id_historial_diario_ciudad: int = Field(ge=1)
    id_partida: int = Field(ge=1)
    ciudad_nombre: str
    dia: int = Field(ge=0)
    sanos: int = Field(ge=0)
    infectados: int = Field(ge=0)
    muertos: int = Field(ge=0)
    puntos_ganados: int = Field(ge=0)


class HistorialPartidaResponse(BaseModel):
    """Evolucion historica global y por ciudad de una partida."""

    id_partida: int = Field(ge=1)
    dia_consultado: int = Field(ge=0)
    historial_global: list[HistorialGlobalItemResponse]
    ciudades_dia: list[HistorialCiudadItemResponse]


class ResumenFinalPartidaResponse(BaseModel):
    """Resumen consolidado para la pantalla de fin de partida."""

    id_partida: int = Field(ge=1)
    nombre_jugador: str
    nombre_enfermedad: str
    tipo_agente: TipoAgente
    estado_partida: EstadoPartida
    dia_actual: int = Field(ge=0)
    poblacion_total: int = Field(ge=0)
    sanos: int = Field(ge=0)
    infectados: int = Field(ge=0)
    muertos: int = Field(ge=0)
    progreso_cura: int = Field(ge=0, le=100)
    puntos_restantes: int = Field(ge=0)
    puntos_totales: int = Field(ge=0)
    mutaciones_adquiridas: int = Field(ge=0)
    evolucion_mutaciones: list[dict[str, object]] = Field(default_factory=list)
    cadena_contagio: list[ContagioCiudadResponse] = Field(default_factory=list)
    historial_global: list[HistorialGlobalItemResponse] = Field(default_factory=list)
