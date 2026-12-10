"""Repositorio de estado dinamico por partida en Neo4j con aislamiento total entre partidas."""

from __future__ import annotations

from typing import Any

from neo4j import Session

from feature.neo4j.connection import managed_session
from feature.neo4j.repositories.catalog_repository import _serialize_mutacion, _serialize_ruta


def _validar_id_partida(id_partida: int) -> int:
    """Valida que id_partida sea un entero positivo."""
    if not isinstance(id_partida, int) or isinstance(id_partida, bool) or id_partida <= 0:
        raise ValueError(f"id_partida debe ser un entero positivo, recibido: {id_partida!r}")
    return id_partida


def _clonar_rutas_para_partida(id_partida: int, session: Session) -> None:
    """Crea las relaciones RUTA_PARTIDA independientes copiando las rutas base CONECTADA_CON."""
    query = """
    MATCH (o:Ciudad)-[base:CONECTADA_CON]->(d:Ciudad)
    MERGE (o)-[r:RUTA_PARTIDA {id_partida: $id_partida, id_ruta: base.id_ruta}]->(d)
    SET r.tipo = base.tipo,
        r.flujo = base.flujo_base,
        r.flujo_base = base.flujo_base,
        r.estado = 'ABIERTA'
    """
    session.run(query, {"id_partida": id_partida}).consume()


def inicializar_estado_partida(
    id_partida: int,
    tipo_agente: str,
    session: Session | None = None,
) -> None:
    """Crea el nodo :Enfermedad vinculado a su :Agente y clona las rutas base para la partida."""
    pid = _validar_id_partida(id_partida)
    codigo = tipo_agente.strip().upper()
    if not codigo:
        raise ValueError("tipo_agente no puede estar vacio.")

    with managed_session(session) as active_session:
        # Limpia cualquier estado previo de esta partida si se reinicializa.
        limpiar_estado_partida(pid, session=active_session)

        query_enfermedad = """
        MATCH (a:Agente {tipo_agente: $tipo_agente})
        CREATE (e:Enfermedad {id_partida: $id_partida, tipo_agente: a.tipo_agente})
        CREATE (e)-[:ES_TIPO]->(a)
        RETURN e.id_partida AS id_partida
        """
        record = active_session.run(
            query_enfermedad,
            {"id_partida": pid, "tipo_agente": codigo},
        ).single()
        if record is None:
            raise ValueError(f"Tipo de agente desconocido en Neo4j: {tipo_agente!r}")

        _clonar_rutas_para_partida(pid, active_session)


def listar_rutas_partida(
    id_partida: int,
    session: Session | None = None,
) -> list[dict[str, Any]]:
    """Lista las rutas dinamicas de una partida; si no existen aun, las inicializa desde el mapa base."""
    pid = _validar_id_partida(id_partida)
    query = """
    MATCH (o:Ciudad)-[r:RUTA_PARTIDA {id_partida: $id_partida}]->(d:Ciudad)
    RETURN r.id_ruta AS id_ruta,
           o.id AS origen,
           d.id AS destino,
           r.tipo AS tipo,
           r.flujo AS flujo,
           r.flujo_base AS flujo_base,
           r.estado AS estado
    ORDER BY r.id_ruta ASC
    """
    with managed_session(session) as active_session:
        records = list(active_session.run(query, {"id_partida": pid}))
        if not records:
            _clonar_rutas_para_partida(pid, active_session)
            records = list(active_session.run(query, {"id_partida": pid}))
        return [_serialize_ruta(record.data()) for record in records]


def actualizar_ruta_partida(
    id_partida: int,
    id_ruta: str,
    flujo: float,
    estado: str,
    session: Session | None = None,
) -> dict[str, Any]:
    """Actualiza el flujo (0.0..1.0) y estado operativo de una ruta solo para la partida dada."""
    pid = _validar_id_partida(id_partida)
    ruta_id = id_ruta.strip()
    flujo_normalizado = round(max(0.0, min(1.0, float(flujo))), 3)
    estado_normalizado = estado.strip().upper()

    query_update = """
    MATCH (o:Ciudad)-[r:RUTA_PARTIDA {id_partida: $id_partida, id_ruta: $id_ruta}]->(d:Ciudad)
    SET r.flujo = $flujo,
        r.estado = $estado
    RETURN r.id_ruta AS id_ruta,
           o.id AS origen,
           d.id AS destino,
           r.tipo AS tipo,
           r.flujo AS flujo,
           r.flujo_base AS flujo_base,
           r.estado AS estado
    """
    with managed_session(session) as active_session:
        record = active_session.run(
            query_update,
            {
                "id_partida": pid,
                "id_ruta": ruta_id,
                "flujo": flujo_normalizado,
                "estado": estado_normalizado,
            },
        ).single()

        if record is None:
            # Verifica si la partida aun no habia clonado sus rutas base.
            count_rec = active_session.run(
                "MATCH ()-[r:RUTA_PARTIDA {id_partida: $id_partida}]->() RETURN count(r) AS total",
                {"id_partida": pid},
            ).single()
            if count_rec is not None and int(count_rec["total"]) == 0:
                _clonar_rutas_para_partida(pid, active_session)
                record = active_session.run(
                    query_update,
                    {
                        "id_partida": pid,
                        "id_ruta": ruta_id,
                        "flujo": flujo_normalizado,
                        "estado": estado_normalizado,
                    },
                ).single()

        if record is None:
            raise ValueError(f"Ruta desconocida: {id_ruta}")
        return _serialize_ruta(record.data())


def obtener_mutaciones_adquiridas(
    id_partida: int,
    session: Session | None = None,
) -> list[dict[str, Any]]:
    """Retorna el historial ordenado de mutaciones compradas en una partida."""
    pid = _validar_id_partida(id_partida)
    query = """
    MATCH (e:Enfermedad {id_partida: $id_partida})-[r:ADQUIRIO]->(m:Mutacion)
    RETURN m.id AS id_mutacion, r.dia AS dia
    ORDER BY r.orden ASC, r.dia ASC, m.id ASC
    """
    with managed_session(session) as active_session:
        result = active_session.run(query, {"id_partida": pid})
        return [
            {"id_mutacion": str(record["id_mutacion"]), "dia": int(record["dia"])}
            for record in result
        ]


def registrar_mutacion_adquirida(
    id_partida: int,
    id_mutacion: str,
    dia: int,
    session: Session | None = None,
) -> dict[str, Any]:
    """Crea la relacion (:Enfermedad)-[:ADQUIRIO {dia, orden}]->(:Mutacion) en Neo4j."""
    pid = _validar_id_partida(id_partida)
    mut_id = id_mutacion.strip().upper()
    dia_int = int(dia)
    if dia_int < 0:
        raise ValueError(f"dia debe ser >= 0, recibido: {dia!r}")

    query = """
    MATCH (e:Enfermedad {id_partida: $id_partida})-[:ES_TIPO]->(a:Agente)-[:TIENE_MUTACION]->(m:Mutacion {id: $id_mutacion})
    WHERE NOT (e)-[:ADQUIRIO]->(m)
      AND NOT EXISTS {
          MATCH (m)-[:REQUIERE]->(req:Mutacion)
          WHERE NOT (e)-[:ADQUIRIO]->(req)
      }
      AND NOT EXISTS {
          MATCH (e)-[:ADQUIRIO]->(adq:Mutacion)
          WHERE (m)-[:EXCLUYE]->(adq) OR (adq)-[:EXCLUYE]->(m)
      }
    OPTIONAL MATCH (e)-[prev:ADQUIRIO]->(:Mutacion)
    WITH e, m, coalesce(max(prev.orden), 0) + 1 AS siguiente_orden
    CREATE (e)-[r:ADQUIRIO {dia: $dia, orden: siguiente_orden}]->(m)
    RETURN m.id AS id_mutacion, r.dia AS dia
    """
    with managed_session(session) as active_session:
        record = active_session.run(
            query,
            {"id_partida": pid, "id_mutacion": mut_id, "dia": dia_int},
        ).single()
        if record is None:
            raise ValueError(
                f"No se pudo registrar la mutacion {id_mutacion!r} para la partida {pid}. "
                "Verifica que la partida y la mutacion existan en Neo4j."
            )
        return {
            "id_mutacion": str(record["id_mutacion"]),
            "dia": int(record["dia"]),
        }


def obtener_mutaciones_disponibles(
    id_partida: int,
    session: Session | None = None,
) -> list[dict[str, Any]]:
    """Consulta directamente en el grafo que mutaciones puede adquirir la enfermedad en este momento."""
    pid = _validar_id_partida(id_partida)
    query = """
    MATCH (e:Enfermedad {id_partida: $id_partida})-[:ES_TIPO]->(a:Agente)-[:TIENE_MUTACION]->(m:Mutacion)
    WHERE NOT (e)-[:ADQUIRIO]->(m)
      AND NOT EXISTS {
          MATCH (m)-[:REQUIERE]->(req:Mutacion)
          WHERE NOT (e)-[:ADQUIRIO]->(req)
      }
      AND NOT EXISTS {
          MATCH (e)-[:ADQUIRIO]->(adq:Mutacion)
          WHERE (m)-[:EXCLUYE]->(adq) OR (adq)-[:EXCLUYE]->(m)
      }
    OPTIONAL MATCH (m)-[:REQUIERE]->(req_all:Mutacion)
    OPTIONAL MATCH (m)-[:EXCLUYE]->(exc_all:Mutacion)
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
           collect(DISTINCT req_all.id) AS prerrequisitos,
           collect(DISTINCT exc_all.id) AS excluye
    ORDER BY CASE m.categoria
        WHEN 'INFECCION' THEN 1
        WHEN 'RESISTENCIA' THEN 2
        WHEN 'LETALIDAD' THEN 3
        ELSE 4
    END, m.id ASC
    """
    with managed_session(session) as active_session:
        result = active_session.run(query, {"id_partida": pid})
        return [_serialize_mutacion(record.data()) for record in result]


def registrar_contagio_ciudad(
    id_partida: int,
    origen: str,
    destino: str,
    dia: int,
    session: Session | None = None,
) -> None:
    """Registra el primer salto de contagio hacia una ciudad destino en una partida."""
    pid = _validar_id_partida(id_partida)
    origen_id = origen.strip().upper()
    destino_id = destino.strip().upper()
    dia_int = int(dia)

    query = """
    MATCH (o:Ciudad {id: $origen})
    MATCH (d:Ciudad {id: $destino})
    OPTIONAL MATCH (:Ciudad)-[existing:CONTAGIO_A {id_partida: $id_partida}]->(d)
    WITH o, d, count(existing) AS ya_contagiada
    WHERE ya_contagiada = 0
    OPTIONAL MATCH (:Ciudad)-[prev:CONTAGIO_A {id_partida: $id_partida}]->(:Ciudad)
    WITH o, d, coalesce(max(prev.orden), 0) + 1 AS siguiente_orden
    CREATE (o)-[:CONTAGIO_A {id_partida: $id_partida, dia: $dia, orden: siguiente_orden}]->(d)
    """
    with managed_session(session) as active_session:
        active_session.run(
            query,
            {
                "id_partida": pid,
                "origen": origen_id,
                "destino": destino_id,
                "dia": dia_int,
            },
        ).consume()


def obtener_cadena_contagio(
    id_partida: int,
    session: Session | None = None,
) -> list[dict[str, Any]]:
    """Retorna los saltos de propagacion registrados entre ciudades en orden cronologico."""
    pid = _validar_id_partida(id_partida)
    query = """
    MATCH (o:Ciudad)-[c:CONTAGIO_A {id_partida: $id_partida}]->(d:Ciudad)
    RETURN o.id AS origen, d.id AS destino, c.dia AS dia
    ORDER BY c.orden ASC, c.dia ASC, d.id ASC
    """
    with managed_session(session) as active_session:
        result = active_session.run(query, {"id_partida": pid})
        return [
            {
                "origen": str(record["origen"]),
                "destino": str(record["destino"]),
                "dia": int(record["dia"]),
            }
            for record in result
        ]


def obtener_evolucion_enfermedad(
    id_partida: int,
    session: Session | None = None,
) -> dict[str, Any] | None:
    """Retorna la evolucion completa de la enfermedad de una partida desde el grafo."""
    pid = _validar_id_partida(id_partida)
    query_header = """
    MATCH (e:Enfermedad {id_partida: $id_partida})-[:ES_TIPO]->(a:Agente)
    RETURN e.id_partida AS id_partida, a.tipo_agente AS tipo_agente, a.nombre AS nombre_agente
    """
    query_mutaciones = """
    MATCH (e:Enfermedad {id_partida: $id_partida})-[r:ADQUIRIO]->(m:Mutacion)
    OPTIONAL MATCH (m)-[:REQUIERE]->(req:Mutacion)
    RETURN m.id AS id_mutacion,
           m.nombre AS nombre,
           m.categoria AS categoria,
           r.dia AS dia,
           r.orden AS orden,
           collect(DISTINCT req.id) AS prerrequisitos
    ORDER BY r.orden ASC, r.dia ASC, m.id ASC
    """
    with managed_session(session) as active_session:
        header = active_session.run(query_header, {"id_partida": pid}).single()
        if header is None:
            return None

        muts = [
            {
                "id_mutacion": str(row["id_mutacion"]),
                "nombre": str(row["nombre"]),
                "categoria": str(row["categoria"]),
                "dia": int(row["dia"]),
                "orden": int(row["orden"]),
                "prerrequisitos": sorted(str(p) for p in (row["prerrequisitos"] or []) if p),
            }
            for row in active_session.run(query_mutaciones, {"id_partida": pid})
        ]
        contagios = obtener_cadena_contagio(pid, session=active_session)
        return {
            "id_partida": int(header["id_partida"]),
            "tipo_agente": str(header["tipo_agente"]),
            "nombre_agente": str(header["nombre_agente"]),
            "mutaciones": muts,
            "cadena_contagio": contagios,
        }


def limpiar_estado_partida(
    id_partida: int,
    session: Session | None = None,
) -> None:
    """Elimina completamente el nodo :Enfermedad y las relaciones dinamicas de una partida."""
    pid = _validar_id_partida(id_partida)
    with managed_session(session) as active_session:
        active_session.run(
            "MATCH ()-[r:RUTA_PARTIDA {id_partida: $id_partida}]->() DELETE r",
            {"id_partida": pid},
        ).consume()
        active_session.run(
            "MATCH ()-[c:CONTAGIO_A {id_partida: $id_partida}]->() DELETE c",
            {"id_partida": pid},
        ).consume()
        active_session.run(
            "MATCH (e:Enfermedad {id_partida: $id_partida}) DETACH DELETE e",
            {"id_partida": pid},
        ).consume()
