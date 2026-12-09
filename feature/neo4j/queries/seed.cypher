// Consultas Cypher de carga inicial (seed) idempotente con MERGE.
// Cada sentencia esta separada por ';' para ejecucion ordenada desde feature/neo4j/seed.py.

// 1. Cargar catalogo de agentes biologicos
UNWIND $agentes AS a
MERGE (ag:Agente {tipo_agente: a.tipo_agente})
SET ag.nombre = a.nombre,
    ag.descripcion = a.descripcion,
    ag.icono = a.icono,
    ag.infectividad_base = toFloat(a.infectividad_base),
    ag.resistencia_base = toFloat(a.resistencia_base),
    ag.letalidad_base = toFloat(a.letalidad_base),
    ag.sigilo_base = toFloat(a.sigilo_base),
    ag.velocidad_cura_factor = toFloat(a.velocidad_cura_factor),
    ag.afinidad_carretera = toFloat(a.afinidad_rutas.CARRETERA),
    ag.afinidad_fluvial = toFloat(a.afinidad_rutas.FLUVIAL),
    ag.afinidad_aereo = toFloat(a.afinidad_rutas.AEREO),
    ag.afinidad_maritimo = toFloat(a.afinidad_rutas.MARITIMO);

// 2. Cargar ciudades de Egipto (EGY_001 .. EGY_015)
UNWIND $ciudades AS c
MERGE (ci:Ciudad {id: c.id})
SET ci.nombre = c.nombre,
    ci.x = toInteger(c.x),
    ci.y = toInteger(c.y),
    ci.poblacion_total = toInteger(c.poblacion_total),
    ci.poblacion = c.poblacion,
    ci.clima = c.clima,
    ci.altitud = c.altitud,
    ci.altitud_m = toInteger(c.altitud_m),
    ci.humedad = toInteger(c.humedad),
    ci.higiene = toInteger(c.higiene),
    ci.agua = toInteger(c.agua),
    ci.hospitales = toInteger(c.hospitales),
    ci.densidad = toInteger(c.densidad);

// 3. Cargar rutas base del mapa (CARRETERA, FLUVIAL, AEREO, MARITIMO)
UNWIND $rutas AS r
MATCH (origen:Ciudad {id: r.origen})
MATCH (destino:Ciudad {id: r.destino})
MERGE (origen)-[rel:CONECTADA_CON {id_ruta: r.id_ruta}]->(destino)
SET rel.tipo = r.tipo,
    rel.flujo_base = toFloat(r.flujo_base),
    rel.estado_base = 'ABIERTA';

// 4. Cargar nodos de mutaciones y enlazarlos con su agente
UNWIND $mutaciones AS m
MATCH (ag:Agente {tipo_agente: m.tipo_agente})
MERGE (mu:Mutacion {id: m.id})
SET mu.nombre = m.nombre,
    mu.categoria = m.categoria,
    mu.descripcion = m.descripcion,
    mu.icono = m.icono,
    mu.costo = toInteger(m.costo),
    mu.bono_infeccion = toFloat(m.bono_infeccion),
    mu.bono_resistencia = toFloat(m.bono_resistencia),
    mu.bono_letalidad = toFloat(m.bono_letalidad),
    mu.bono_sigilo = toFloat(m.bono_sigilo),
    mu.freno_cura = toFloat(m.freno_cura),
    mu.tipo_agente = m.tipo_agente
MERGE (ag)-[:TIENE_MUTACION]->(mu);

// 5. Enlazar prerrequisitos del arbol evolutivo (:Mutacion)-[:REQUIERE]->(:Mutacion)
UNWIND $mutaciones AS m
UNWIND m.prerrequisitos AS req_id
MATCH (mu:Mutacion {id: m.id})
MATCH (req:Mutacion {id: req_id})
MERGE (mu)-[:REQUIERE]->(req);

// 6. Enlazar exclusiones mutuas (:Mutacion)-[:EXCLUYE]->(:Mutacion)
UNWIND $mutaciones AS m
UNWIND m.excluye AS exc_id
MATCH (mu:Mutacion {id: m.id})
MATCH (exc:Mutacion {id: exc_id})
MERGE (mu)-[:EXCLUYE]->(exc);
