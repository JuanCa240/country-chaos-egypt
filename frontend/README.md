# Módulo Frontend (`frontend/`) — Country Chaos: Egypt

**Responsable:** Juancamilo (`feature/frontend`).

**Integración con FastAPI:** Johan (`feature/backend`).

## 1. Objetivo del módulo

Desarrollar la interfaz gráfica de Country Chaos: Egypt mediante una arquitectura web basada en HTML, CSS y JavaScript.

El frontend es responsable de la presentación visual, la navegación, la interacción con el usuario y el consumo de los servicios REST proporcionados por el backend.

## 2. Tecnologías utilizadas

- **HTML5:** estructura semántica de las interfaces.
- **CSS3:** diseño visual y estilos reutilizables.
- **JavaScript:** manipulación del DOM, eventos y comunicación asíncrona.
- **Fetch API:** consumo de servicios REST.
- **SessionStorage:** almacenamiento temporal durante la navegación.
- **JavaScript ES Modules:** reutilización de funciones compartidas.
- **Cinzel Decorative:** fuente utilizada en los títulos principales.
- **FastAPI StaticFiles:** distribución de los archivos estáticos del frontend.

No se utilizan frameworks externos de frontend.

## 3. Estructura de carpetas

```text
frontend/
├── assets/
│   ├── fonts/
│   ├── icons/
│   │   ├── agents/
│   │   ├── mutations/
│   │   └── news/
│   └── images/
│       ├── backgrounds/
│       ├── branding/
│       ├── characters/
│       ├── decorations/
│       └── maps/
├── components/
│   └── mapa-egipto.js
├── css/
│   ├── components.css
│   ├── fin-partida.css
│   ├── fonts.css
│   ├── global.css
│   ├── historia.css
│   ├── juego.css
│   ├── mapa-egipto.css
│   ├── menu.css
│   ├── paciente-cero.css
│   ├── ranking.css
│   └── variables.css
├── js/
│   ├── api.js
│   ├── fin-partida.js
│   ├── juego.js
│   ├── menu.js
│   ├── paciente-cero.js
│   └── ranking.js
├── pages/
│   ├── fin-partida.html
│   ├── historia.html
│   ├── juego.html
│   ├── paciente-cero.html
│   └── ranking.html
├── index.html
└── README.md
```

### Responsabilidades

- `assets/`: recursos gráficos, iconos y fuentes locales.
- `components/`: componentes visuales reutilizables.
- `css/`: estilos globales y específicos de cada interfaz.
- `js/`: comportamiento e interacción de las pantallas.
- `js/api.js`: cliente HTTP compartido.
- `pages/`: interfaces secundarias del videojuego.
- `index.html`: punto de entrada y menú principal.

## 4. Interfaces desarrolladas

| Interfaz | Descripción | Estado |
|---|---|---|
| Menú principal | Navegación y formulario inicial. | Implementada |
| Historia | Contexto narrativo del videojuego. | Implementada |
| Historial y ranking | Consulta de partidas registradas. | Integrada con FastAPI |
| Paciente cero | Interfaz de selección inicial. | Integración incorporada en PR #7 |
| Juego en vivo | Tablero principal e indicadores. | Integración incorporada en PR #7 |
| Menú de pausa | Ventana de pausa y navegación. | Implementada |
| Fin de partida | Presentación del resultado y resumen. | Integración incorporada en PR #7 |

El diseño original del frontend fue desarrollado en `feature/frontend`. La integración general con los servicios del backend fue incorporada mediante `feature/backend`.

## 5. Diseño visual

El frontend utiliza una identidad gráfica inspirada en la temática egipcia del videojuego.

Los colores, tipografías, espaciados, bordes y sombras se centralizan en `css/variables.css`.

### Paleta principal

| Color | Código |
|---|---|
| Azul principal | `#3269B7` |
| Azul secundario | `#153568` |
| Dorado | `#FFCB3D` |
| Papiro | `#F7E7B8` |
| Contorno | `#202A30` |
| Blanco | `#FFFFFF` |
| Verde | `#70C970` |
| Rojo | `#F34D43` |

Los botones, paneles y estilos comunes se reutilizan mediante `css/components.css`.

## 6. Integración con el backend

### 6.1. Arquitectura general

El frontend consume los servicios REST proporcionados por FastAPI.

```text
                 Navegador
                     |
                  HTTP
                     |
              FastAPI :8000
              /           \
         /web/             /api/
           |                 |
    Archivos estáticos    Servicios REST
                             |
                     Capa de servicios
                             |
                  PostgreSQL / Redis / Neo4j
```

El frontend no establece conexiones directas con las bases de datos.

### 6.2. Cliente HTTP compartido

El archivo `js/api.js` centraliza la comunicación HTTP mediante las siguientes funciones:

| Función | Responsabilidad |
|---|---|
| `obtenerApiBase()` | Determinar la URL base de la API según el origen del frontend. |
| `apiRequest(ruta, opciones)` | Ejecutar solicitudes HTTP y procesar las respuestas. |

El cliente compartido permite:

- Determinar automáticamente la URL base.
- Reutilizar la lógica de comunicación HTTP.
- Procesar respuestas JSON y texto.
- Incorporar cabeceras HTTP.
- Gestionar respuestas HTTP no satisfactorias.
- Recuperar métricas del caché.

### 6.3. Modalidades de ejecución

| Modalidad | Dirección del frontend | Dirección de la API |
|---|---|---|
| Unificada | `http://127.0.0.1:8000/web/` | `http://127.0.0.1:8000` |
| Independiente | `http://127.0.0.1:5500` | `http://127.0.0.1:8000` |

Cuando la aplicación se encuentra bajo `/web/`, el cliente HTTP utiliza el mismo origen del navegador.

En la modalidad independiente utiliza la dirección local del backend.

### 6.4. Historial y ranking

La interfaz de historial y ranking consume el siguiente endpoint:

```http
GET /api/ranking
```

La consulta admite filtros por tipo de agente mediante parámetros de URL.

El módulo de ranking es responsable de presentar dinámicamente los registros, gestionar los filtros y comunicar los estados de carga, ausencia de información y error.

### 6.5. Contrato JSON del ranking

```json
[
    {
        "id_partida": 4,
        "nombre_jugador": "Jugador 4",
        "nombre_enfermedad": "DEMO",
        "tipo_agente": "VIRUS",
        "estado_partida": "VICTORIA",
        "dia_actual": 30,
        "puntos_totales": 500
    }
]
```

El ejemplo contiene valores ilustrativos.

### 6.6. Integración con Redis

El ranking utiliza indirectamente el patrón Cache-Aside implementado en la capa de persistence.

El cliente HTTP compartido recupera las siguientes cabeceras:

- `X-Cache-Hit`
- `X-Cache-Source`
- `X-Cache-Elapsed-Ms`

PostgreSQL permanece como fuente principal de los registros relacionales y Redis actúa como mecanismo de optimización de consultas.

## 7. Ejecución local

Ejecutar los comandos desde la raíz del repositorio.

### 7.1. Iniciar los servicios

Con Docker Desktop activo, las variables de entorno configuradas y PostgreSQL disponible:

```powershell
docker compose up -d
```

### 7.2. Activar el entorno virtual

```powershell
.\.venv\Scripts\Activate.ps1
```

### 7.3. Iniciar FastAPI

```powershell
python -m uvicorn feature.backend.main:app --reload
```

### 7.4. Acceder al videojuego

Abrir en el navegador:

```text
http://127.0.0.1:8000/web/
```

FastAPI distribuye los archivos estáticos del frontend mediante `StaticFiles`.

No es necesario iniciar un servidor HTTP adicional para esta modalidad.

### 7.5. Direcciones disponibles

| Servicio | URL |
|---|---|
| Videojuego | http://127.0.0.1:8000/web/ |
| API REST | http://127.0.0.1:8000/ |
| Swagger | http://127.0.0.1:8000/docs |
| Health Check | http://127.0.0.1:8000/api/health |

### 7.6. Modalidad alternativa de desarrollo

Opcionalmente, el frontend puede ejecutarse desde una segunda terminal:

```powershell
python -m http.server 5500 --bind 127.0.0.1 --directory frontend
```

En este caso, debe mantenerse FastAPI activo y acceder al frontend desde:

```text
http://127.0.0.1:5500
```

## 8. Validaciones realizadas

### 8.1. Validaciones del frontend

- Navegación entre interfaces.
- Carga de recursos gráficos y fuentes locales.
- Comunicación HTTP con FastAPI.
- Configuración de CORS en la modalidad independiente.
- Recepción de respuestas JSON.
- Solicitudes del ranking mediante filtros.
- Lectura de cabeceras del caché Redis.
- Verificación de respuestas vacías del ranking.
- Incorporación del campo del nombre del jugador.
- Verificación de almacenamiento temporal del formulario.
- Comprobación visual de la distribución de los campos.

### 8.2. Pruebas automatizadas

Se ejecutaron satisfactoriamente las cuatro pruebas automatizadas del repositorio de ranking durante la integración inicial.

### 8.3. Pruebas End-to-End (E2E)

El responsable del backend confirmó la finalización de las pruebas E2E correspondientes a la integración general.

La cantidad de casos, resultados detallados y cobertura deberán consultarse en los artefactos de pruebas correspondientes.

## 9. Estado de integración

La integración del historial y ranking se incorporó a `main` mediante el Pull Request #6.

Posteriormente, el Pull Request #7 incorporó:

- Integración general del frontend con FastAPI.
- Integración de los servicios de Neo4j y Redis.
- Cliente HTTP compartido.
- Distribución del frontend mediante `/web/`.
- Actualización de las interfaces del videojuego.

Los cambios de `main` se fusionaron con `feature/frontend` sin conflictos.

La finalización de las pruebas E2E fue confirmada por el responsable del backend.

## 10. Control de versiones

El desarrollo del módulo se realiza en la rama:

```text
feature/frontend
```

### Historial de integración

| Referencia | Descripción |
|---|---|
| PR #3 | Incorporación del prototipo visual del frontend. |
| PR #6 | Integración del historial y ranking. |
| `cd2e3c8` | Documentación inicial del frontend. |
| `25d0751` | Incorporación del nombre del jugador. |
| PR #7 | Integración general de frontend y backend. |
| `86f3b68` | Fusión de `main` hacia `feature/frontend` sin conflictos. |

Los cambios se incorporan a `main` mediante Pull Requests.

La reconciliación de ramas permitió conservar el historial de ambos desarrolladores y mantener el README sin sobrescribir el código integrado.

## 11. Matriz de integración por interfaz

La siguiente matriz resume las responsabilidades generales de las fuentes de información. Las dependencias particulares de cada servicio deben consultarse en la documentación del backend.

| Interfaz | PostgreSQL | Neo4j | Redis |
|---|---|---|---|
| Menú principal | Información general de registros | Según servicios del backend | Sin acceso directo |
| Historia | No requerido | No requerido | No requerido |
| Historial y ranking | Registros relacionales | No requerido | Caché del ranking |
| Selección inicial | Gestionado por backend | Catálogo | Gestionado por backend |
| Juego en vivo | Información persistente | Información del grafo | Caché gestionado por backend |
| Menú de pausa | Gestionado por backend cuando corresponda | Sin acceso directo | Sin acceso directo |
| Fin de partida | Información histórica y resultados | Según servicios del backend | Gestionado por backend |

### 11.1. Integración entre bases de datos

Se distinguen dos mecanismos de integración:

- **JOIN relacional:** combinación de tablas dentro de PostgreSQL.
- **Composición de datos entre servicios:** combinación de respuestas de diferentes fuentes mediante la capa de servicios de FastAPI.

El frontend consume las respuestas resultantes y no implementa consultas SQL o Cypher.

### 11.2. Historial y ranking

La consulta relacional del ranking utiliza las siguientes tablas:

- `jugadores`
- `enfermedades`
- `partidas`
- `historial_diario_ciudad`

Esta consulta permite recuperar el nombre del jugador, el nombre registrado de la enfermedad, el tipo de agente, el resultado, los días y los puntos acumulados.

La consulta se encuentra implementada en el repositorio de ranking de persistence y es consumida mediante el patrón Cache-Aside.

**Estado:** integración HTTP verificada.

### 11.3. Responsabilidades de integración

| Responsable | Módulo | Responsabilidad |
|---|---|---|
| Juancamilo | Frontend | Diseño, interacción y presentación visual. |
| Johan | Backend | Servicios REST, integración y pruebas E2E. |
| Alejo | Neo4j | Repositorios, catálogo y gestión del grafo. |
| Tomás | Persistence | Persistencia relacional, consultas SQL y caché Redis. |

## 12. Checklist de desarrollo e integración

### 12.1. Infraestructura y arquitectura

- [x] Definir la estructura de carpetas.
- [x] Implementar estilos globales.
- [x] Incorporar recursos gráficos y fuentes.
- [x] Verificar disponibilidad de FastAPI.
- [x] Verificar conectividad con PostgreSQL.
- [x] Verificar conectividad con Redis.
- [x] Verificar conectividad con Neo4j.
- [x] Incorporar los cuatro módulos en `main`.
- [x] Incorporar integración general del backend.
- [x] Incorporar cliente HTTP compartido.
- [x] Configurar distribución de archivos estáticos.

### 12.2. Menú principal

- [x] Implementar diseño visual.
- [x] Implementar navegación.
- [x] Implementar formulario inicial.
- [x] Incorporar nombre del jugador.
- [x] Incorporar nombre personalizado.
- [x] Implementar validaciones de campos.
- [x] Implementar almacenamiento temporal.
- [x] Verificar distribución visual.
- [x] Verificar contenido de SessionStorage.

### 12.3. Historia

- [x] Implementar interfaz narrativa.
- [x] Incorporar recursos gráficos.
- [x] Implementar navegación al menú principal.

### 12.4. Historial y ranking

- [x] Implementar diseño visual de la tabla.
- [x] Implementar filtros.
- [x] Verificar JOIN relacional.
- [x] Verificar modelo JSON.
- [x] Integrar endpoint `GET /api/ranking`.
- [x] Eliminar registros ficticios del frontend.
- [x] Implementar estados de carga y error.
- [x] Verificar funcionamiento de Cache-Aside.
- [x] Verificar cabeceras HTTP del caché.
- [x] Ejecutar las cuatro pruebas del repositorio.
- [x] Incorporar integración mediante PR #6.
- [x] Revisar evidencia de presentación con registros persistentes.
- [x] Revisar evidencia de invalidación del caché.

### 12.5. Selección inicial

- [x] Implementar diseño visual.
- [x] Incorporar recursos gráficos.
- [x] Crear componente visual reutilizable.
- [x] Implementar panel lateral.
- [x] Implementar navegación.
- [x] Incorporar integración general mediante PR #7.

### 12.6. Juego en vivo

- [x] Implementar diseño del tablero.
- [x] Implementar contenedores de indicadores.
- [x] Incorporar recursos del mapa.
- [x] Implementar paneles laterales.
- [x] Implementar controles visuales.
- [x] Implementar contenedor de noticias.
- [x] Incorporar integración general mediante PR #7.

### 12.7. Menú de pausa

- [x] Implementar ventana de pausa.
- [x] Implementar botón de continuar.
- [x] Implementar navegación al menú principal.
- [x] Implementar confirmación de salida.

### 12.8. Fin de partida

- [x] Implementar diseño visual.
- [x] Implementar presentación del resultado.
- [x] Incorporar recursos decorativos.
- [x] Implementar contenedor de resumen.
- [x] Implementar representación gráfica.
- [x] Implementar navegación al menú principal.
- [x] Incorporar integración general mediante PR #7.

### 12.9. Control de versiones

- [x] Respaldar los commits del frontend.
- [x] Descargar los cambios de integración.
- [x] Comparar archivos modificados por ambos desarrolladores.
- [x] Actualizar `main` local.
- [x] Fusionar `main` hacia `feature/frontend`.
- [x] Verificar ausencia de conflictos.
- [x] Conservar documentación.
- [x] Publicar la rama reconciliada.

### 12.10. Validación y entrega final

- [x] Completar integración general del código.
- [x] Confirmar finalización de pruebas E2E según el responsable.
- [x] Revisar evidencias detalladas de las pruebas E2E.
- [x] Comprobar ejecución local mediante `/web/`.
- [x] Revisar presentación visual definitiva.
- [x] Revisar ejecución en los equipos de los integrantes.
- [x] Publicar actualización final del README.
- [x] Incorporar documentación definitiva en `main`.

## 13. Consideraciones de arquitectura

- Mantener el frontend desacoplado de las bases de datos.
- Centralizar la comunicación HTTP en el cliente compartido cuando corresponda.
- Evitar duplicar consultas implementadas por otros módulos.
- Centralizar la coordinación de servicios en FastAPI.
- Conservar los componentes visuales reutilizables.
- Evitar modificaciones innecesarias sobre funcionalidades previamente verificadas.
- Diferenciar implementación, validación y cobertura de pruebas.
- Considerar los parámetros del videojuego como ficticios y no como datos epidemiológicos científicamente validados.
- Mantener actualizada la documentación conforme avance el proyecto.