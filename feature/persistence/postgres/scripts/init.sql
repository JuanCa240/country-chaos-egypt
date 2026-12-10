-- 1. Tabla de Jugadores
CREATE TABLE IF NOT EXISTS jugadores (
	id_jugador SERIAL PRIMARY KEY,
	nombre TEXT NOT NULL UNIQUE 
);

-- 2. Tabla de Enfermedades
CREATE TABLE IF NOT EXISTS enfermedades (
    id_enfermedad SERIAL PRIMARY KEY,
    nombre TEXT NOT NULL,
    tipo_agente TEXT NOT NULL 
    CHECK (tipo_agente IN ('VIRUS', 'BACTERIA', 'HONGO', 'PARASITO')),
    ciudad_paciente_cero TEXT NOT NULL
);

-- 3. Tabla de Partidas
CREATE TABLE IF NOT EXISTS partidas(
	id_partida SERIAL PRIMARY KEY, 
	id_jugador INT NOT NULL, 
	id_enfermedad INT NOT NULL UNIQUE,
	
	
	fecha_inicio TIMESTAMP NOT NULL DEFAULT now(),
	fecha_fin TIMESTAMP NULL,

	estado_partida TEXT NOT NULL DEFAULT 'ESPERANDO' 
		CHECK(estado_partida IN ('ESPERANDO', 'EN_CURSO', 'VICTORIA', 'DERROTA')),

	dia_actual INT NOT NULL DEFAULT 0 CHECK(dia_actual >= 0),
	puntos INT NOT NULL DEFAULT 0 CHECK(puntos >= 0),

	nivel_alerta TEXT NOT NULL DEFAULT 'NORMAL'
		CHECK(nivel_alerta IN ('NORMAL' , 'VIGILANCIA', 'ALERTA', 'EMERGENCIA')),

	progreso_cura INT NOT NULL DEFAULT 0 CHECK(progreso_cura BETWEEN 0 AND 100),

	-- Regla de negocio definitiva para fechas y estado
    	CONSTRAINT chk_estado_fecha_fin CHECK (
        	(estado_partida IN ('ESPERANDO', 'EN_CURSO') AND fecha_fin IS NULL)
        	OR
        	(estado_partida IN ('VICTORIA', 'DERROTA') AND fecha_fin IS NOT NULL AND fecha_fin >= fecha_inicio)
    	),

	CONSTRAINT fk_partida_jugador FOREIGN KEY (id_jugador) REFERENCES jugadores(id_jugador),
        CONSTRAINT fk_partida_enfermedad FOREIGN KEY (id_enfermedad) REFERENCES enfermedades(id_enfermedad)
);

-- 4. Tabla de Historial diario por Ciudad (con evolución diaria)
CREATE TABLE IF NOT EXISTS historial_diario_ciudad (
    id_historial_diario_ciudad SERIAL PRIMARY KEY,
    id_partida INT NOT NULL REFERENCES partidas(id_partida),
    ciudad_nombre TEXT NOT NULL,
    dia INT NOT NULL CHECK (dia >= 0),
    sanos BIGINT NOT NULL CHECK (sanos >= 0),
    infectados BIGINT NOT NULL CHECK (infectados >= 0),
    muertos BIGINT NOT NULL CHECK (muertos >= 0),
    puntos_ganados INT NOT NULL DEFAULT 0 CHECK (puntos_ganados >= 0), 
    UNIQUE (id_partida, dia, ciudad_nombre)
);

-- 5. Tabla de Historial diario global
CREATE TABLE IF NOT EXISTS historial_diario_global(
	id_partida_diario_global SERIAL PRIMARY KEY,
	id_partida INT NOT NULL REFERENCES partidas(id_partida),	
	dia INT NOT NULL CHECK (dia >= 0),
	progreso_cura INT NOT NULL DEFAULT 0 CHECK(progreso_cura BETWEEN 0 AND 100),
	nivel_alerta TEXT NOT NULL DEFAULT 'NORMAL'
		CHECK(nivel_alerta IN ('NORMAL' , 'VIGILANCIA', 'ALERTA', 'EMERGENCIA')),
	
	UNIQUE(id_partida, dia)
);

-- 6. Tabla de noticias del pais Egipto
CREATE TABLE IF NOT EXISTS noticia_pais(
	id_noticia SERIAL PRIMARY KEY,
	id_partida INT NOT NULL REFERENCES partidas(id_partida),
	dia INT NOT NULL CHECK(dia >= 0),
	titulo TEXT NOT NULL,
	descripcion TEXT NOT NULL
);

-- 7. Indices para consultas frecuentes y llaves foraneas
CREATE INDEX IF NOT EXISTS idx_partidas_jugador ON partidas (id_jugador);
CREATE INDEX IF NOT EXISTS idx_partidas_estado ON partidas (estado_partida);
CREATE INDEX IF NOT EXISTS idx_noticia_pais_partida_dia ON noticia_pais (id_partida, dia DESC);
