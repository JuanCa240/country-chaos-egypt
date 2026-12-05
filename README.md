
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
| feature/frontend/ | HTML, CSS y JavaScript |
| feature/neo4j/ | Python y Cypher |
| feature/persistence/ | Python, PostgreSQL, SQL y Redis |
| Raíz del proyecto | YAML, configuración y documentación |

## Arquitectura de carpetas

```text
country-chaos-egypt/
│
├── feature/
│   ├── __init__.py
│   │
│   ├── backend/
│   │   ├── config/
│   │   ├── models/
│   │   ├── routes/
│   │   ├── services/
│   │   ├── main.py
│   │   └── __init__.py
│   │
│   ├── frontend/
│   │   ├── assets/
│   │   │   ├── fonts/
│   │   │   ├── icons/
│   │   │   └── images/
│   │   ├── components/
│   │   ├── css/
│   │   ├── js/
│   │   ├── pages/
│   │   └── index.html
│   │
│   ├── neo4j/
│   │   ├── data/
│   │   ├── queries/
│   │   ├── repositories/
│   │   ├── connection.py
│   │   └── __init__.py
│   │
│   └── persistence/
│       ├── postgres/
│       │   ├── repositories/
│       │   ├── scripts/
│       │   ├── connection.py
│       │   └── __init__.py
│       │
│       ├── redis/
│       │   ├── services/
│       │   ├── connection.py
│       │   └── __init__.py
│       │
│       └── __init__.py
│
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

Antes de instalar el proyecto, disponer de:

- Python 3.14.x
- Git
- Docker Desktop
- Docker Compose V2
- PostgreSQL Server
- pgAdmin
- RedisInsight
- Visual Studio Code
- Postman o Bruno (opcional)

No es necesario instalar FastAPI ni los drivers de
las bases de datos manualmente.

## Instalación del proyecto

Los siguientes comandos están pensados para Windows
utilizando PowerShell.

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

Si Python 3.14 es el intérprete predeterminado,
también se puede utilizar:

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
```

Comprobar la instalación:

```powershell
python -m pip check
```

Resultado esperado:

```text
No broken requirements found.
```

### 6. Configurar las variables de entorno

```powershell
Copy-Item .env.example .env
```

Abrir el archivo .env y configurar los valores locales.

| Variable | Configuración |
|---|---|
| NEO4J_URI | bolt://localhost:7687 |
| NEO4J_USER | neo4j |
| NEO4J_PASSWORD | Contraseña propia |
| REDIS_HOST | localhost |
| REDIS_PORT | 6379 |
| POSTGRES_HOST | localhost |
| POSTGRES_PORT | 5432 o puerto local |
| POSTGRES_DB | country_chaos |
| POSTGRES_USER | Usuario local |
| POSTGRES_PASSWORD | Contraseña local |

IMPORTANTE: nunca subir el archivo .env a GitHub.

### 7. Iniciar Docker Compose

Abrir Docker Desktop antes de ejecutar los comandos.

```powershell
docker compose config --quiet
docker compose up -d
docker compose ps
```

Docker Compose administra los servicios de Neo4j
y Redis.

No modificar compose.yaml sin consultar al equipo.

### 8. Configurar PostgreSQL

PostgreSQL se ejecuta localmente, fuera de Docker.

Desde pgAdmin:

1. Conectarse al servidor local.
2. Crear una base de datos llamada country_chaos.
3. Verificar que el usuario y contraseña coincidan
   con los valores del archivo .env.

Los scripts de inicialización serán elaborados
por el responsable del módulo de persistencia.

### 9. Verificar los servicios

| Servicio | Dirección |
|---|---|
| Neo4j Browser | http://localhost:7474 |
| Neo4j Bolt | bolt://localhost:7687 |
| Redis | localhost:6379 |
| PostgreSQL | localhost:5432 |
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

Disponible cuando se implemente main.py con la
instancia app de FastAPI.

Desde la raíz del proyecto:

```powershell
python -m uvicorn feature.backend.main:app --reload
```

Servidor:

http://localhost:8000

Documentación de la API:

http://localhost:8000/docs

## Comandos de Docker Compose

| Comando | Descripción |
|---|---|
| docker compose up -d | Iniciar los servicios |
| docker compose ps | Consultar su estado |
| docker compose logs | Consultar registros |
| docker compose stop | Detener los servicios |
| docker compose start | Iniciar servicios detenidos |
| docker compose down | Eliminar contenedores y red |

Evitar docker compose down -v salvo que se desee
eliminar intencionalmente los volúmenes y sus datos.

## Ramas de trabajo

```text
main
feature/backend
feature/frontend
feature/neo4j
feature/persistence
```

Cada integrante debe trabajar principalmente
en su rama y carpeta correspondiente.

Ejemplo para el responsable del frontend:

```powershell
git switch feature/frontend
git fetch origin
git merge origin/main
```

Después de realizar modificaciones:

```powershell
git add feature/frontend/
git commit -m "feat(frontend): descripcion del cambio"
git push
```

Los cambios se integrarán a main mediante
Pull Requests.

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

- No realizar cambios directamente en main.
- Trabajar en la rama asignada.
- Revisar los Pull Requests antes de integrarlos.
- Sincronizar frecuentemente las ramas con main.
- Coordinar modificaciones en archivos compartidos.
- No subir contraseñas ni credenciales.
- No subir el entorno virtual .venv.
- No eliminar volúmenes sin verificar su contenido.
- Mantener comunicación constante entre los integrantes.

## Estado del proyecto

- [x] Entorno virtual configurado.
- [x] Dependencias de Python verificadas.
- [x] FastAPI y Uvicorn probados.
- [x] Docker Compose configurado.
- [x] Conexión Python con Neo4j verificada.
- [x] Conexión Python con Redis verificada.
- [x] Conexión Python con PostgreSQL verificada.
- [x] Estructura inicial de carpetas.
- [ ] Validación del entorno en todos los computadores.
- [ ] Desarrollo de los módulos.
- [ ] Integración de funcionalidades.
- [ ] Pruebas finales.
- [ ] Documentación y sustentación.
