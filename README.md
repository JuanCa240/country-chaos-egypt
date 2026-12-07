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
| Python | 3.14.9 |
| FastAPI | 0.115.12 |
| Uvicorn | 0.34.2 |
| Starlette | 0.46.2 |
| Neo4j | 2026.10.2 |
| PostgreSQL | 18.6 |
| Redis | 8.10.3 |
| Docker Compose | V2 |
| Frontend | HTML, CSS y JavaScript |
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
│       │   │   └── init.sql  # Pendiente de incorporación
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

- Python 3.14.x
- Git
- Docker Desktop
- Docker Compose V2
- PostgreSQL Server
- pgAdmin
- RedisInsight
- Visual Studio Code
- Postman o Bruno (opcional)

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

Se recomienda utilizar Python 3.14.x.

### 3. Crear el entorno virtual

```powershell
py -3.14 -m venv .venv
```

Si Python 3.14 es el intérprete predeterminado, también se puede utilizar:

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

Desde pgAdmin:

1. Conectarse al servidor local.
2. Crear una base de datos llamada `country_chaos` si aún no existe.
3. Verificar que el usuario y contraseña coincidan con `.env`.
4. Una vez incorporado el script `feature/persistence/postgres/scripts/init.sql`, abrirlo en Query Tool sobre `country_chaos` y ejecutarlo en una base inicial sin las tablas del proyecto.
5. Actualizar el listado de tablas y verificar las seis entidades y sus restricciones.

El script inicial contiene sentencias `CREATE TABLE`; no debe ejecutarse repetidamente sobre tablas existentes. Los cambios posteriores de estructura deben coordinarse con Tomás, sin eliminar datos por defecto.

#### Modelo relacional base

| Tabla | Responsabilidad |
|---|---|
| `jugadores` | Identificación y nombres únicos de jugadores. |
| `enfermedades` | Nombre, tipo de agente y ciudad inicial. |
| `partidas` | Estado actual, fechas, día, puntos, `nivel_alerta` y `progreso_cura` global. |
| `historial_diario_ciudad` | Estadísticas y puntos ganados por partida, día y ciudad. |
| `historial_diario_global` | Progreso de la cura y nivel de alerta por partida y día. |
| `noticia_pais` | Título y descripción de eventos por partida y día. |

El modelo contempla una enfermedad exclusiva por partida mediante una referencia obligatoria y única. Los historiales están vinculados a `partidas` mediante llaves foráneas.

- Historial por ciudad: `UNIQUE (dia, id_partida, ciudad_nombre)`.
- Historial global: `UNIQUE (id_partida, dia)`.
- Los totales nacionales se obtienen agregando los registros por ciudad del mismo día; no se duplican en el historial global.
- `partidas` conserva el estado actual y `historial_diario_global` conserva los valores históricos. Ambos deben mantenerse consistentes.
- Los identificadores de ciudades compartidos con Neo4j están pendientes de acuerdo; el borrador SQL actual utiliza nombres de ciudad.

El modelo está definido en el borrador del equipo; su ejecución, pruebas e incorporación al repositorio están pendientes de confirmación.

### 9. Verificar los servicios

| Servicio | Dirección |
|---|---|
| Neo4j Browser | http://localhost:7474 |
| Neo4j Bolt | bolt://localhost:7687 |
| Redis | localhost:6379 |
| PostgreSQL | localhost:5432 (o puerto configurado) |
| FastAPI | http://localhost:8000 |
| Swagger UI | http://localhost:8000/docs |

Comprobar Redis:

```powershell
docker compose exec redis redis-cli PING
```

Resultado esperado:

```text
PONG
```

### 10. Ejecutar el backend

Disponible cuando se implemente `main.py` con la instancia `app` de FastAPI. Desde la raíz del proyecto:

```powershell
python -m uvicorn feature.backend.main:app --reload
```

- Servidor: http://localhost:8000
- Documentación de la API: http://localhost:8000/docs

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
- [ ] Ejecución y pruebas del script SQL inicial.
- [ ] Incorporación del script a feature/persistence.
- [ ] Acuerdo de identificadores compartidos con Neo4j.
- [ ] Validación del entorno en todos los computadores.
- [ ] Desarrollo de los módulos.
- [ ] Integración de funcionalidades.
- [ ] Pruebas finales.
- [ ] Documentación y sustentación.
