// Consultas Cypher de referencia para operaciones dinamicas aisladas por partida.

// [G1] Inicializar nodo Enfermedad de una partida y vincularlo a su Agente
MATCH (a:Agente {tipo_agente: $tipo_agente})
MERGE (e:Enfermedad {id_partida: $id_partida})
SET e.tipo_agente = a.tipo_agente
MERGE (e)-[:ES_TIPO]->(a);

// [G2] Clonar rutas base como relaciones RUTA_PARTIDA independientes para la partida
MATCH (o:Ciudad)-[base:CONECTADA_CON]->(d:Ciudad)
MERGE (o)-[r:RUTA_PARTIDA {id_partida: $id_partida, id_ruta: base.id_ruta}]->(d)
SET r.tipo = base.tipo,
    r.flujo = base.flujo_base,
    r.flujo_base = base.flujo_base,
    r.estado = 'ABIERTA';

// [G3] Consultar mutaciones disponibles directamente en el grafo para una partida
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
RETURN m.id AS id,
       m.nombre AS nombre,
       m.categoria AS categoria,
       m.costo AS costo
ORDER BY m.id;

// [G4] Registrar mutacion adquirida por la enfermedad en un dia dado
MATCH (e:Enfermedad {id_partida: $id_partida})
MATCH (m:Mutacion {id: $id_mutacion})
OPTIONAL MATCH (e)-[prev:ADQUIRIO]->(:Mutacion)
WITH e, m, coalesce(max(prev.orden), 0) + 1 AS siguiente_orden
MERGE (e)-[r:ADQUIRIO]->(m)
ON CREATE SET r.dia = $dia, r.orden = siguiente_orden
RETURN m.id AS id_mutacion, r.dia AS dia, r.orden AS orden;

// [G5] Consultar evolucion completa de la enfermedad en una partida
MATCH (e:Enfermedad {id_partida: $id_partida})-[r:ADQUIRIO]->(m:Mutacion)
RETURN m.id AS id_mutacion,
       m.nombre AS nombre,
       m.categoria AS categoria,
       r.dia AS dia,
       r.orden AS orden
ORDER BY r.orden ASC, r.dia ASC, m.id ASC;

// [G6] Actualizar estado y flujo de una ruta especifica de la partida
MATCH (o:Ciudad)-[r:RUTA_PARTIDA {id_partida: $id_partida, id_ruta: $id_ruta}]->(d:Ciudad)
SET r.flujo = $flujo,
    r.estado = $estado
RETURN r.id_ruta AS id_ruta,
       o.id AS origen,
       d.id AS destino,
       r.tipo AS tipo,
       r.flujo AS flujo,
       r.flujo_base AS flujo_base,
       r.estado AS estado;

// [G7] Registrar primer salto de contagio entre ciudades en una partida
MATCH (o:Ciudad {id: $origen})
MATCH (d:Ciudad {id: $destino})
OPTIONAL MATCH (:Ciudad)-[existing:CONTAGIO_A {id_partida: $id_partida}]->(d)
WITH o, d, count(existing) AS ya_contagiada
WHERE ya_contagiada = 0
OPTIONAL MATCH (:Ciudad)-[prev:CONTAGIO_A {id_partida: $id_partida}]->(:Ciudad)
WITH o, d, coalesce(max(prev.orden), 0) + 1 AS siguiente_orden
CREATE (o)-[c:CONTAGIO_A {id_partida: $id_partida, dia: $dia, orden: siguiente_orden}]->(d)
RETURN o.id AS origen, d.id AS destino, c.dia AS dia;

// [G8] Limpiar completamente todo el estado dinamico de una partida
OPTIONAL MATCH (:Ciudad)-[r:RUTA_PARTIDA {id_partida: $id_partida}]->(:Ciudad)
DELETE r;
OPTIONAL MATCH (:Ciudad)-[c:CONTAGIO_A {id_partida: $id_partida}]->(:Ciudad)
DELETE c;
OPTIONAL MATCH (e:Enfermedad {id_partida: $id_partida})
DETACH DELETE e;
