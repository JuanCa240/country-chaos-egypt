// Restricciones de unicidad e indices para Country Chaos: Egypt (Neo4j)

CREATE CONSTRAINT ciudad_id_unique IF NOT EXISTS
FOR (c:Ciudad) REQUIRE c.id IS UNIQUE;

CREATE INDEX ciudad_nombre_index IF NOT EXISTS
FOR (c:Ciudad) ON (c.nombre);

CREATE CONSTRAINT agente_tipo_unique IF NOT EXISTS
FOR (a:Agente) REQUIRE a.tipo_agente IS UNIQUE;

CREATE CONSTRAINT mutacion_id_unique IF NOT EXISTS
FOR (m:Mutacion) REQUIRE m.id IS UNIQUE;

CREATE INDEX mutacion_categoria_index IF NOT EXISTS
FOR (m:Mutacion) ON (m.categoria);

CREATE CONSTRAINT enfermedad_partida_unique IF NOT EXISTS
FOR (e:Enfermedad) REQUIRE e.id_partida IS UNIQUE;

CREATE INDEX ruta_partida_lookup_index IF NOT EXISTS
FOR ()-[r:RUTA_PARTIDA]-() ON (r.id_partida, r.id_ruta);

CREATE INDEX contagio_partida_index IF NOT EXISTS
FOR ()-[c:CONTAGIO_A]-() ON (c.id_partida);
