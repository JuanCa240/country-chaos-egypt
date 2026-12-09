// Consultas Cypher de referencia sobre el catalogo compartido (mapa, agentes y arbol de mutaciones).

// [Q1] Listar todos los agentes ordenados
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
END;

// [Q2] Listar todas las ciudades de Egipto ordenadas por id estable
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
ORDER BY c.id;

// [Q3] Listar rutas base del mapa
MATCH (o:Ciudad)-[r:CONECTADA_CON]->(d:Ciudad)
RETURN r.id_ruta AS id_ruta,
       o.id AS origen,
       d.id AS destino,
       r.tipo AS tipo,
       r.flujo_base AS flujo,
       r.flujo_base AS flujo_base,
       r.estado_base AS estado
ORDER BY r.id_ruta;

// [Q4] Listar arbol de mutaciones de un agente con prerrequisitos y exclusiones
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
ORDER BY m.id;
