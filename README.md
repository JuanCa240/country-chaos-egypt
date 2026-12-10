# Country Chaos: Egypt

Proyecto académico de Bases de Datos II.

## Integrantes y responsabilidades

| Integrante | Módulo | Rama |
|---|---|---|
| Johan | Backend | feature/backend |
| Juanca | Frontend | feature/frontend |
| Alejo | Neo4j | feature/neo4j |
| Tomás | Persistence | feature/persistence |

## Tecnologías

| Tecnología | Versión de referencia |
|---|---|
| Python | 3.12+ |
| FastAPI | 0.115+ |
| Uvicorn | 0.32+ |
| Pydantic | 2.9+ |
| Neo4j | 5.x (Docker) |
| PostgreSQL | 16+ (local) |
| Redis | 8.x (Docker) |
| Docker Compose | V2 |
| Frontend | HTML5, CSS3 y JavaScript modular |
| Control de versiones | Git y GitHub |

## Distribución tecnológica

| Carpeta | Tecnologías |
|---|---|
| feature/backend/ | Python y FastAPI |
| frontend/ | HTML, CSS y JavaScript |
| feature/neo4j/ | Python y Cypher |
| feature/persistence/ | Python, PostgreSQL, SQL y Redis |
| Raíz del proyecto | YAML, configuración y documentación |

## Arquitectura de carpetas

```text
country-chaos-egypt/
│
├── feature/
│   ├── __init__.py
│   ├── backend/
│   │   ├── config/
│   │   ├── engine/
│   │   ├── models/
│   │   ├── routes/
│   │   ├── services/
│   │   ├── main.py
│   │   └── __init__.py
│   ├── neo4j/
│   │   ├── data/
│   │   ├── queries/
│   │   ├── repositories/
│   │   ├── connection.py
│   │   └── __init__.py
│   └── persistence/
│       ├── postgres/
│       │   ├── repositories/
│       │   ├── scripts/
│       │   │   └── init.sql  
│       │   ├── connection.py
│       │   └── __init__.py
│       ├── redis/
│       │   ├── services/
│       │   ├── connection.py
│       │   └── __init__.py
│       └── __init__.py
├── frontend/
│   ├── assets/
│   │   ├── fonts/
│   │   ├── icons/
│   │   └── images/
│   ├── components/
│   ├── css/
│   ├── js/
│   ├── pages/
│   └── index.html
├── docs/
├── tests/
├── .venv/              # Local, no incluido en Git
├── .env                # Local, no incluido en Git
├── .env.example
├── .gitignore
├── compose.yaml
├── README.md
└── requirements.txt
```

## Requisitos previos

- Python 3.12 o superior
- Git
- Docker Desktop
- Docker Compose V2
- PostgreSQL Server (local)
- pgAdmin (opcional)
- RedisInsight (opcional)
- Visual Studio Code

No es necesario instalar FastAPI ni los drivers de las bases de datos manualmente.

## Instalación del proyecto

Los siguientes comandos están pensados para Windows utilizando PowerShell.

### 1. Clonar el repositorio

```powershell
git clone https://github.com/JuanCa240/country-chaos-egypt.git
cd country-chaos-egypt
```

### 2. Verificar Python

```powershell
python --version
py -0p
```

Se recomienda utilizar Python 3.12 o superior.

### 3. Crear el entorno virtual

```powershell
python -m venv .venv
```

### 4. Activar el entorno virtual

```powershell
.venv\Scripts\Activate.ps1
```

### 5. Instalar las dependencias

```powershell
python -m pip install -r requirements.txt
python -m pip check
```

Resultado esperado:

```text
No broken requirements found.
```

### 6. Configurar las variables de entorno

Solo si todavía no existe el archivo `.env`:

```powershell
Copy-Item .env.example .env
```

Abrir `.env` y configurar los valores locales.

| Variable | Configuración |
|---|---|
| NEO4J_URI | bolt://localhost:7687 |
| NEO4J_USER | neo4j |
| NEO4J_PASSWORD | Contraseña propia |
| REDIS_HOST | localhost |
| REDIS_PORT | 6379 |
| REDIS_DB | 0 |
| POSTGRES_HOST | localhost |
| POSTGRES_PORT | 5432 o puerto local |
| POSTGRES_DB | country_chaos |
| POSTGRES_USER | Usuario local |
| POSTGRES_PASSWORD | Contraseña local |

**IMPORTANTE:** nunca subir `.env` a GitHub ni sobrescribir las credenciales locales al sincronizar.

### 7. Iniciar Docker Compose

Abrir Docker Desktop antes de ejecutar los comandos.

```powershell
docker compose config --quiet
docker compose up -d
docker compose ps
```

Docker Compose administra Neo4j y Redis. No modificar `compose.yaml` sin consultar al equipo.

### 8. Configurar PostgreSQL

PostgreSQL se ejecuta localmente, fuera de Docker.

Desde pgAdmin o `psql`:

1. Conectarse al servidor local.
2. Crear una base de datos llamada `country_chaos` si aún no existe.
3. Verificar que el usuario y contraseña coincidan con `.env`.
4. Ejecutar el script `feature/persistence/postgres/scripts/init.sql` sobre `country_chaos`. El script utiliza `CREATE TABLE IF NOT EXISTS` y `CREATE INDEX IF NOT EXISTS`.
5. Verificar las seis tablas, sus restricciones y sus índices.

#### Modelo relacional base

| Tabla | Responsabilidad |
|---|---|
| `jugadores` | Identificación y nombres únicos de jugadores. |
| `enfermedades` | Nombre, tipo de agente y ciudad inicial (`EGY_001`..`EGY_015`). |
| `partidas` | Estado actual, fechas, día, saldo de puntos, `nivel_alerta` y `progreso_cura`. |
| `historial_diario_ciudad` | Estadísticas y puntos ganados por partida, día y ciudad. |
| `historial_diario_global` | Progreso de la cura y nivel de alerta por partida y día. |
| `noticia_pais` | Título y descripción de eventos por partida y día. |

El modelo contempla una enfermedad exclusiva por partida mediante una referencia obligatoria y única. Los historiales están vinculados a `partidas` mediante llaves foráneas.

- Historial por ciudad: `UNIQUE (id_partida, dia, ciudad_nombre)` usando identificadores compartidos con Neo4j (`EGY_001` a `EGY_015`).
- Historial global: `UNIQUE (id_partida, dia)`.
- Índices adicionales sobre `partidas(id_jugador)`, `partidas(estado_partida)` y `noticia_pais(id_partida, dia DESC)`.
- Los totales nacionales se obtienen agregando los registros por ciudad del mismo día; no se duplican en el historial global.
- `partidas` conserva el estado actual y `historial_diario_global` conserva los valores históricos.

### 9. Cargar el catálogo base en Neo4j (seed idempotente)

Con Docker Compose activo y el entorno virtual activado, cargar las 15 ciudades, 35 rutas, 4 agentes, 60 mutaciones, restricciones e índices de Neo4j:

```powershell
python -m feature.neo4j.seed
```

### 10. Verificar los servicios

| Servicio | Dirección |
|---|---|
| Juego web (Frontend servido por FastAPI) | http://127.0.0.1:8000/web/ |
| FastAPI | http://127.0.0.1:8000 |
| Swagger UI | http://127.0.0.1:8000/docs |
| Salud de las 3 bases de datos | http://127.0.0.1:8000/api/health |
| Neo4j Browser | http://localhost:7474 |
| Neo4j Bolt | bolt://localhost:7687 |
| Redis | localhost:6379 |
| PostgreSQL | localhost:5432 (o puerto configurado) |

Comprobar Redis:

```powershell
docker compose exec redis redis-cli PING
```

Resultado esperado:

```text
PONG
```

### 11. Ejecutar el juego (backend + frontend)

Desde la raíz del proyecto con el entorno virtual activado:

```powershell
python -m uvicorn feature.backend.main:app --reload
```

- Juego web: http://127.0.0.1:8000/web/
- API REST: http://127.0.0.1:8000
- Documentación de la API (Swagger): http://127.0.0.1:8000/docs

### 12. Ejecutar pruebas automatizadas

Con PostgreSQL, Neo4j y Redis activos, se pueden ejecutar las suites por módulo o todas juntas desde la raíz:

```powershell
python -m unittest feature.persistence.tests.test_postgres_repositories feature.persistence.tests.test_ranking_repository feature.neo4j.tests.test_neo4j_repositories feature.persistence.tests.test_redis_cache feature.backend.tests.test_backend_api -v
```

## Responsabilidades de almacenamiento

| Tecnología | Responsabilidad |
|---|---|
| PostgreSQL | Jugadores, partidas, enfermedades e información histórica persistente. |
| Neo4j | Mapa, conexiones, catálogo de agentes y grafos de evolución del juego. |
| Redis | Caché de consultas frecuentes o costosas de PostgreSQL o Neo4j. |
| FastAPI | Comunicación y coordinación de los módulos. |

PostgreSQL y Neo4j son fuentes complementarias de información. Redis no sustituye su almacenamiento persistente. El caché debe contemplar lectura, expiración e invalidación; un ranking es opcional.

## Comandos de Docker Compose

| Comando | Descripción |
|---|---|
| `docker compose up -d` | Iniciar los servicios |
| `docker compose ps` | Consultar su estado |
| `docker compose logs` | Consultar registros |
| `docker compose stop` | Detener los servicios |
| `docker compose start` | Iniciar servicios detenidos |
| `docker compose down` | Eliminar contenedores y red |

Evitar `docker compose down -v` salvo que se desee eliminar intencionalmente los volúmenes y sus datos.

## Ramas de trabajo

```text
main
feature/backend
feature/frontend
feature/neo4j
feature/persistence
```

Cada integrante debe trabajar en su rama y carpeta correspondiente. Los cambios se integrarán a `main` mediante Pull Requests revisados.

### Orden de integración acordado

| Etapa | Responsable | Entrega |
|---|---|---|
| 1 | Tomás | PostgreSQL: revisión e incorporación del script, conexión y repositorios. |
| 2 | Alejo | Neo4j: módulo de grafos y repositorios. |
| 3 | Tomás | Redis: servicios de caché. |
| 4 | Johan | Backend e integración de los servicios. |
| 5 | Juanca | Frontend e integración con la API. |

Las etapas 2 y 3 pueden intercambiarse según el avance. El desarrollo puede realizarse en paralelo; los merges se coordinan según las dependencias. Se permiten PR adicionales de corrección.

### Sincronización después de cada merge

Guardar o confirmar primero los cambios locales. Ejemplo para frontend:

```powershell
git switch feature/frontend
git fetch origin
git merge origin/main
```

Cada integrante sustituye la rama del ejemplo por la suya. Revisar los conflictos, las instrucciones del PR y las posibles actualizaciones de dependencias o bases de datos antes de continuar.

### Subir cambios

Ejemplo para frontend:

```powershell
git add frontend/
git commit -m "feat(frontend): descripcion del cambio"
git push
```

Abrir un Pull Request hacia `main`. No eliminar las ramas de trabajo después de cada integración parcial.

## Convenciones de commits

| Prefijo | Uso |
|---|---|
| feat | Nueva funcionalidad |
| fix | Corrección de errores |
| docs | Documentación |
| refactor | Reorganización de código |
| chore | Configuración y mantenimiento |
| test | Pruebas |

## Reglas de colaboración

- No realizar cambios directamente en `main`.
- Trabajar en la rama asignada.
- Revisar los Pull Requests antes de integrarlos.
- Sincronizar las ramas después de las integraciones relevantes.
- Coordinar modificaciones en archivos compartidos.
- Acordar los identificadores y contratos de comunicación antes de modificarlos.
- Informar las acciones necesarias después de cada merge, incluidos cambios de esquema o configuración.
- No subir contraseñas, credenciales ni `.env`.
- No subir el entorno virtual `.venv`.
- No eliminar volúmenes sin verificar su contenido.
- Mantener comunicación constante entre los integrantes.
- Respetar las restricciones de autoría y uso de IA establecidas por el profesor.

## Estado del proyecto

- [x] Entorno virtual configurado.
- [x] Dependencias de Python verificadas.
- [x] FastAPI y Uvicorn probados.
- [x] Docker Compose configurado.
- [x] Conexión Python con Neo4j verificada.
- [x] Conexión Python con Redis verificada.
- [x] Conexión Python con PostgreSQL verificada.
- [x] Estructura inicial de carpetas.
- [x] Modelo relacional base de seis tablas definido.
- [x] Ejecución y pruebas del script SQL inicial.
- [x] Incorporación del script a `feature/persistence`.
- [x] Acuerdo de identificadores compartidos con Neo4j (`EGY_001`..`EGY_015`).
- [x] Desarrollo de los módulos (`backend`, `frontend`, `neo4j`, `persistence`).
- [x] Integración completa de las tres bases de datos y la interfaz web.
- [x] Pruebas automatizadas y end-to-end por módulo.
- [x] Documento de diseño y diagramas en `docs/`.
