"""Repositorio de lectura del catalogo compartido en Neo4j (agentes, ciudades, rutas y mutaciones)."""

from __future__ import annotations

from typing import Any

from neo4j import Session

from feature.neo4j.connection import managed_session


def _serialize_agente(record: dict[str, Any]) -> dict[str, Any]:
    """Convierte un registro Cypher de :Agente al formato esperado por el backend."""
    return {
        "tipo_agente": str(record["tipo_agente"]),
        "nombre": str(record["nombre"]),
        "descripcion": str(record["descripcion"]),
        "icono": str(record["icono"]),
        "infectividad_base": float(record["infectividad_base"]),
        "resistencia_base": float(record["resistencia_base"]),
        "letalidad_base": float(record["letalidad_base"]),
        "sigilo_base": float(record["sigilo_base"]),
        "velocidad_cura_factor": float(record["velocidad_cura_factor"]),
        "afinidad_rutas": {
            "AEREO": float(record["afinidad_aereo"]),
            "CARRETERA": float(record["afinidad_carretera"]),
            "FLUVIAL": float(record["afinidad_fluvial"]),
            "MARITIMO": float(record["afinidad_maritimo"]),
        },
    }


def _serialize_ciudad(record: dict[str, Any]) -> dict[str, Any]:
    """Convierte un registro Cypher de :Ciudad a tipos Python serializables."""
    return {
        "id": str(record["id"]),
        "nombre": str(record["nombre"]),
        "x": int(record["x"]),
        "y": int(record["y"]),
        "poblacion_total": int(record["poblacion_total"]),
        "poblacion": str(record["poblacion"]),
        "clima": str(record["clima"]),
        "altitud": str(record["altitud"]),
        "altitud_m": int(record["altitud_m"]),
        "humedad": int(record["humedad"]),
        "higiene": int(record["higiene"]),
        "agua": int(record["agua"]),
        "hospitales": int(record["hospitales"]),
        "densidad": int(record["densidad"]),
    }


def _serialize_ruta(record: dict[str, Any]) -> dict[str, Any]:
    """Convierte un registro Cypher de ruta base o dinamica al contrato de GraphPort."""
    return {
        "id_ruta": str(record["id_ruta"]),
        "origen": str(record["origen"]),
        "destino": str(record["destino"]),
        "tipo": str(record["tipo"]),
        "flujo": float(record["flujo"]),
        "flujo_base": float(record["flujo_base"]),
        "estado": str(record["estado"]),
    }


def _serialize_mutacion(record: dict[str, Any]) -> dict[str, Any]:
    """Convierte un registro Cypher de :Mutacion con sus relaciones REQUIERE y EXCLUYE."""
    prerrequisitos = sorted(str(item) for item in (record.get("prerrequisitos") or []) if item)
    excluye = sorted(str(item) for item in (record.get("excluye") or []) if item)
    return {
        "id": str(record["id"]),
        "nombre": str(record["nombre"]),
        "categoria": str(record["categoria"]),
        "descripcion": str(record["descripcion"]),
        "icono": str(record["icono"]),
        "costo": int(record["costo"]),
        "prerrequisitos": prerrequisitos,
        "excluye": excluye,
        "bono_infeccion": float(record["bono_infeccion"]),
        "bono_resistencia": float(record["bono_resistencia"]),
        "bono_letalidad": float(record["bono_letalidad"]),
        "bono_sigilo": float(record["bono_sigilo"]),
        "freno_cura": float(record["freno_cura"]),
    }


def listar_agentes(session: Session | None = None) -> list[dict[str, Any]]:
    """Retorna el catalogo completo de los 4 agentes biologicos desde Neo4j."""
    query = """
    MATCH (a:Agente)
    RETURN a.tipo_agente AS tipo_agente,
           a.nombre AS nombre,
           a.descripcion AS descripcion,
           a.icono AS icono,
           a.infectividad_base AS infectividad_base,
           a.resistencia_base AS resistencia_base,
           a.letalidad_base AS letalidad_base,
           a.sigilo_base AS sigilo_base,
           a.velocidad_cura_factor AS velocidad_cura_factor,
           a.afinidad_carretera AS afinidad_carretera,
           a.afinidad_fluvial AS afinidad_fluvial,
           a.afinidad_aereo AS afinidad_aereo,
           a.afinidad_maritimo AS afinidad_maritimo
    ORDER BY CASE a.tipo_agente
        WHEN 'VIRUS' THEN 1
        WHEN 'BACTERIA' THEN 2
        WHEN 'HONGO' THEN 3
        WHEN 'PARASITO' THEN 4
        ELSE 5
    END
    """
    with managed_session(session) as active_session:
        result = active_session.run(query)
        return [_serialize_agente(record.data()) for record in result]


def obtener_agente(tipo_agente: str, session: Session | None = None) -> dict[str, Any] | None:
    """Busca un agente por su codigo oficial (VIRUS, BACTERIA, HONGO, PARASITO)."""
    codigo = tipo_agente.strip().upper()
    if not codigo:
        return None

    query = """
    MATCH (a:Agente {tipo_agente: $tipo_agente})
    RETURN a.tipo_agente AS tipo_agente,
           a.nombre AS nombre,
           a.descripcion AS descripcion,
           a.icono AS icono,
           a.infectividad_base AS infectividad_base,
           a.resistencia_base AS resistencia_base,
           a.letalidad_base AS letalidad_base,
           a.sigilo_base AS sigilo_base,
           a.velocidad_cura_factor AS velocidad_cura_factor,
           a.afinidad_carretera AS afinidad_carretera,
           a.afinidad_fluvial AS afinidad_fluvial,
           a.afinidad_aereo AS afinidad_aereo,
           a.afinidad_maritimo AS afinidad_maritimo
    """
    with managed_session(session) as active_session:
        record = active_session.run(query, {"tipo_agente": codigo}).single()
        return _serialize_agente(record.data()) if record is not None else None


def listar_ciudades(session: Session | None = None) -> list[dict[str, Any]]:
    """Retorna todas las ciudades de Egipto ordenadas por identificador estable (EGY_001..)."""
    query = """
    MATCH (c:Ciudad)
    RETURN c.id AS id,
           c.nombre AS nombre,
           c.x AS x,
           c.y AS y,
           c.poblacion_total AS poblacion_total,
           c.poblacion AS poblacion,
           c.clima AS clima,
           c.altitud AS altitud,
           c.altitud_m AS altitud_m,
           c.humedad AS humedad,
           c.higiene AS higiene,
           c.agua AS agua,
           c.hospitales AS hospitales,
           c.densidad AS densidad
    ORDER BY c.id ASC
    """
    with managed_session(session) as active_session:
        result = active_session.run(query)
        return [_serialize_ciudad(record.data()) for record in result]


def obtener_ciudad(identificador: str, session: Session | None = None) -> dict[str, Any] | None:
    """Busca una ciudad por su id estable (ej. EGY_001) o por nombre (case-insensitive)."""
    objetivo = identificador.strip().lower()
    if not objetivo:
        return None

    query = """
    MATCH (c:Ciudad)
    WHERE toLower(c.id) = $objetivo OR toLower(c.nombre) = $objetivo
    RETURN c.id AS id,
           c.nombre AS nombre,
           c.x AS x,
           c.y AS y,
           c.poblacion_total AS poblacion_total,
           c.poblacion AS poblacion,
           c.clima AS clima,
           c.altitud AS altitud,
           c.altitud_m AS altitud_m,
           c.humedad AS humedad,
           c.higiene AS higiene,
           c.agua AS agua,
           c.hospitales AS hospitales,
           c.densidad AS densidad
    LIMIT 1
    """
    with managed_session(session) as active_session:
        record = active_session.run(query, {"objetivo": objetivo}).single()
        return _serialize_ciudad(record.data()) if record is not None else None


def listar_rutas_base(session: Session | None = None) -> list[dict[str, Any]]:
    """Retorna las rutas base del mapa en estado ABIERTA."""
    query = """
    MATCH (o:Ciudad)-[r:CONECTADA_CON]->(d:Ciudad)
    RETURN r.id_ruta AS id_ruta,
           o.id AS origen,
           d.id AS destino,
           r.tipo AS tipo,
           r.flujo_base AS flujo,
           r.flujo_base AS flujo_base,
           coalesce(r.estado_base, 'ABIERTA') AS estado
    ORDER BY r.id_ruta ASC
    """
    with managed_session(session) as active_session:
        result = active_session.run(query)
        return [_serialize_ruta(record.data()) for record in result]


def listar_mutaciones(tipo_agente: str, session: Session | None = None) -> list[dict[str, Any]]:
    """Retorna el arbol de mutaciones de un agente con sus prerrequisitos y exclusiones."""
    codigo = tipo_agente.strip().upper()
    if not codigo:
        return []

    query = """
    MATCH (a:Agente {tipo_agente: $tipo_agente})-[:TIENE_MUTACION]->(m:Mutacion)
    OPTIONAL MATCH (m)-[:REQUIERE]->(req:Mutacion)
    OPTIONAL MATCH (m)-[:EXCLUYE]->(exc:Mutacion)
    RETURN m.id AS id,
           m.nombre AS nombre,
           m.categoria AS categoria,
           m.descripcion AS descripcion,
           m.icono AS icono,
           m.costo AS costo,
           m.bono_infeccion AS bono_infeccion,
           m.bono_resistencia AS bono_resistencia,
           m.bono_letalidad AS bono_letalidad,
           m.bono_sigilo AS bono_sigilo,
           m.freno_cura AS freno_cura,
           collect(DISTINCT req.id) AS prerrequisitos,
           collect(DISTINCT exc.id) AS excluye
    ORDER BY CASE m.categoria
        WHEN 'INFECCION' THEN 1
        WHEN 'RESISTENCIA' THEN 2
        WHEN 'LETALIDAD' THEN 3
        ELSE 4
    END, m.id ASC
    """
    with managed_session(session) as active_session:
        result = active_session.run(query, {"tipo_agente": codigo})
        return [_serialize_mutacion(record.data()) for record in result]
