# Módulo Neo4j (`feature/neo4j`) — Country Chaos: Egypt

Responsable: **Alejo** (`feature/neo4j`).

## 1. Modelo de Grafo

### Catálogo compartido (estático)
- `(:Ciudad)` — 15 ciudades de Egipto con identificador estable `id` (`EGY_001` .. `EGY_015`), población, coordenadas (`x`, `y`) y atributos epidemiológicos (`clima`, `altitud_m`, `humedad`, `higiene`, `agua`, `hospitales`, `densidad`).
- `(:Ciudad)-[:CONECTADA_CON {id_ruta, tipo, flujo_base, estado_base}]->(:Ciudad)` — 35 rutas de 4 tipos (`CARRETERA`, `FLUVIAL`, `AEREO`, `MARITIMO`).
- `(:Agente)` — 4 tipos (`VIRUS`, `BACTERIA`, `HONGO`, `PARASITO`) con atributos base y afinidad por tipo de ruta.
- `(:Mutacion)` — 60 mutaciones (15 por agente: 5 `INFECCION`, 5 `RESISTENCIA`, 5 `LETALIDAD`).
- `(:Agente)-[:TIENE_MUTACION]->(:Mutacion)` — pertenencia de cada mutación a su agente.
- `(:Mutacion)-[:REQUIERE]->(:Mutacion)` — prerrequisitos del árbol evolutivo.
- `(:Mutacion)-[:EXCLUYE]->(:Mutacion)` — mutaciones incompatibles entre sí.

### Estado dinámico por partida (aislado por `id_partida`)
- `(:Enfermedad {id_partida, tipo_agente})-[:ES_TIPO]->(:Agente)`
- `(:Enfermedad)-[:ADQUIRIO {dia, orden}]->(:Mutacion)` — evolución cronológica de la enfermedad.
- `(:Ciudad)-[:RUTA_PARTIDA {id_partida, id_ruta, tipo, flujo, flujo_base, estado}]->(:Ciudad)` — estado operativo (`ABIERTA`, `RESTRINGIDA`, `CASI_CERRADA`) y flujo de personas por partida.
- `(:Ciudad)-[:CONTAGIO_A {id_partida, dia, orden}]->(:Ciudad)` — cadena de contagio entre ciudades.

## 2. Cómo reproducir la carga inicial (seed)

Con Docker Desktop activo y `.env` configurado:

```powershell
docker compose up -d
.\.venv\Scripts\python.exe -m feature.neo4j.seed
```

El script aplica restricciones (`queries/constraints.cypher`) y carga `data/egypt_catalog.json` usando `MERGE` (100% idempotente).

## 3. Integración con Backend (Johan) y Caché (Tomás)

### Contrato para Johan (`GraphPort`)
La clase `Neo4jGraphProvider` (`feature.neo4j.repositories.Neo4jGraphProvider`) implementa todos los métodos de `feature.backend.engine.graph_port.GraphPort`, más dos consultas extra directamente sobre el grafo:
- `obtener_mutaciones_disponibles(id_partida: int) -> list[dict]`
- `obtener_evolucion_enfermedad(id_partida: int) -> dict | None`

Para activar Neo4j en el backend:
```python
from feature.backend.engine.graph_port import set_graph_port
from feature.neo4j.repositories import Neo4jGraphProvider

set_graph_port(Neo4jGraphProvider())
```

### Identificadores compartidos y avisos de caché para Tomás
- **Ciudades:** `EGY_001` .. `EGY_015` (coincide con `ciudad_paciente_cero` y `ciudad_nombre` en PostgreSQL).
- **Agentes:** `VIRUS`, `BACTERIA`, `HONGO`, `PARASITO`.
- **Rutas:** `RUT_CAR_01`..`RUT_CAR_18`, `RUT_FLU_01`..`RUT_FLU_05`, `RUT_AER_01`..`RUT_AER_06`, `RUT_MAR_01`..`RUT_MAR_06`.
- **Operaciones que modifican estado y requieren invalidación de caché de partida:** `registrar_mutacion_adquirida`, `actualizar_ruta_partida`, `registrar_contagio_ciudad`, `limpiar_estado_partida`.

## 4. Ejecutar pruebas

```powershell
.\.venv\Scripts\python.exe -m unittest feature.neo4j.tests.test_neo4j_repositories -v
```
