"""Modelos Pydantic para catalogos de agentes, ciudades, rutas y mutaciones."""

from __future__ import annotations

from pydantic import BaseModel, Field

from feature.backend.models.common import (
    CategoriaMutacion,
    EstadoMutacion,
    EstadoRuta,
    TipoAgente,
    TipoRuta,
)


class AgenteCatalogoResponse(BaseModel):
    """Describe las caracteristicas base de un tipo de agente."""

    tipo_agente: TipoAgente
    nombre: str
    descripcion: str
    icono: str
    infectividad_base: float = Field(ge=0.0)
    resistencia_base: float = Field(ge=0.0)
    letalidad_base: float = Field(ge=0.0)
    sigilo_base: float = Field(ge=0.0, le=1.0)
    velocidad_cura_factor: float = Field(gt=0.0)


class CiudadCatalogoResponse(BaseModel):
    """Describe una ciudad del mapa con sus atributos geograficos y sanitarios."""

    id: str
    nombre: str
    x: float
    y: float
    poblacion_total: int = Field(ge=1)
    poblacion: str
    clima: str
    altitud: str
    altitud_m: int
    humedad: int = Field(ge=0, le=100)
    higiene: int = Field(ge=0, le=100)
    agua: int = Field(ge=0, le=100)
    hospitales: int = Field(ge=0, le=100)
    densidad: int = Field(ge=0, le=100)


class RutaResponse(BaseModel):
    """Representa una conexion de transporte entre dos ciudades."""

    id_ruta: str
    origen: str
    destino: str
    tipo: TipoRuta
    flujo: float = Field(ge=0.0, le=1.0)
    flujo_base: float = Field(ge=0.0, le=1.0)
    estado: EstadoRuta


class MutacionItemResponse(BaseModel):
    """Describe una mutacion dentro del arbol evolutivo de un agente."""

    id: str
    nombre: str
    categoria: CategoriaMutacion
    descripcion: str
    icono: str
    costo: int = Field(ge=0)
    estado: EstadoMutacion
    prerrequisitos: list[str] = Field(default_factory=list)
    excluye: list[str] = Field(default_factory=list)
    bono_infeccion: float = 0.0
    bono_resistencia: float = 0.0
    bono_letalidad: float = 0.0
    bono_sigilo: float = 0.0
    freno_cura: float = 0.0
