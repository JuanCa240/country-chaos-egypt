# Módulo Frontend (`frontend/`) — Country Chaos: Egypt

**Responsable:** Juancamilo (`feature/frontend`).

## 1. Objetivo del módulo

Desarrollar la interfaz gráfica de Country Chaos: Egypt, permitiendo al usuario interactuar con las diferentes pantallas del videojuego mediante una arquitectura web basada en HTML, CSS y JavaScript.

El frontend es responsable de la presentación visual, la navegación, la interacción con el usuario y el consumo de los servicios REST proporcionados por el backend.

## 2. Tecnologías utilizadas

- **HTML5:** estructura semántica de las interfaces.
- **CSS3:** diseño visual, distribución de componentes y estilos reutilizables.
- **JavaScript:** manipulación del DOM, eventos y comunicación asíncrona.
- **Fetch API:** consumo de endpoints REST.
- **SessionStorage:** almacenamiento temporal de información durante la navegación.
- **Cinzel Decorative:** fuente utilizada en los títulos principales.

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
│   ├── fonts.css
│   ├── variables.css
│   ├── global.css
│   ├── components.css
│   ├── menu.css
│   ├── historia.css
│   ├── ranking.css
│   ├── mapa-egipto.css
│   ├── paciente-cero.css
│   ├── juego.css
│   └── fin-partida.css
├── js/
│   ├── menu.js
│   ├── ranking.js
│   ├── paciente-cero.js
│   ├── juego.js
│   └── fin-partida.js
├── pages/
│   ├── historia.html
│   ├── ranking.html
│   ├── paciente-cero.html
│   ├── juego.html
│   └── fin-partida.html
├── index.html
└── README.md
```

### Responsabilidades

- `assets/`: recursos gráficos, iconos y fuentes locales.
- `components/`: componentes reutilizables de JavaScript.
- `css/`: estilos globales y específicos de cada interfaz.
- `js/`: comportamiento e interacción de las pantallas.
- `pages/`: interfaces secundarias del videojuego.
- `index.html`: punto de entrada y menú principal.

## 4. Interfaces desarrolladas

| Interfaz | Descripción | Estado |
|---|---|---|
| Menú principal | Navegación y formulario inicial. | Implementación visual |
| Historia | Contexto narrativo del videojuego. | Implementada |
| Historial y ranking | Consulta y visualización de partidas registradas. | Integrada con la API |
| Paciente cero | Interfaz de selección inicial. | Implementación visual |
| Juego en vivo | Tablero principal e indicadores. | Implementación visual |
| Menú de pausa | Ventana de pausa y navegación. | Interacción visual |
| Fin de partida | Presentación del resultado y resumen. | Implementación visual |

Las interfaces pendientes de integración utilizan información provisional para validar su presentación visual.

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

El frontend consume los servicios REST proporcionados por FastAPI.

```text
Frontend (HTML, CSS y JavaScript)
                |
           HTTP / JSON
                |
             FastAPI
                |
       Capa de servicios
                |
    PostgreSQL / Redis / Neo4j
```

El frontend no realiza conexiones directas a las bases de datos.

### Historial y ranking

Actualmente, la interfaz de historial y ranking consume el siguiente endpoint:

```http
GET /api/ranking
```

La consulta admite filtros por tipo de agente mediante parámetros de URL.

El archivo `js/ranking.js` se encarga de:

- Realizar solicitudes HTTP mediante `fetch()`.
- Procesar las respuestas JSON.
- Generar dinámicamente las filas de la tabla.
- Gestionar los filtros de búsqueda.
- Mostrar estados de carga, ausencia de registros y errores.
- Cancelar solicitudes anteriores mediante `AbortController`.
- Consultar las cabeceras de métricas del caché.

### Contrato JSON del ranking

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

El ejemplo representa datos ilustrativos del formato esperado.

### Integración con Redis

El ranking utiliza indirectamente el patrón Cache-Aside implementado en la capa de persistence.

Las siguientes cabeceras permiten consultar información sobre el caché desde las herramientas de desarrollo del navegador:

- `X-Cache-Hit`
- `X-Cache-Source`
- `X-Cache-Elapsed-Ms`

PostgreSQL permanece como fuente principal de información y Redis actúa como mecanismo de optimización de consultas.

## 7. Ejecución local

Ejecutar los comandos desde la raíz del repositorio.

### 7.1. Iniciar los servicios

Con Docker Desktop activo y PostgreSQL local disponible:

```powershell
docker compose up -d
```

### 7.2. Activar el entorno virtual

```powershell
.\.venv\Scripts\Activate.ps1
```

### 7.3. Iniciar el backend

```powershell
python -m uvicorn feature.backend.main:app --reload
```

- API: `http://127.0.0.1:8000`
- Swagger: `http://127.0.0.1:8000/docs`
- Estado de servicios: `http://127.0.0.1:8000/api/health`

### 7.4. Iniciar el frontend

En una segunda terminal:

```powershell
python -m http.server 5500 --bind 127.0.0.1 --directory frontend
```

Ingresar desde el navegador a:

```text
http://127.0.0.1:5500
```

Es necesario mantener ambos servidores activos para utilizar las interfaces conectadas a la API.

## 8. Validaciones realizadas

- Navegación entre interfaces.
- Carga de recursos gráficos y fuentes locales.
- Comunicación HTTP entre frontend y FastAPI.
- Configuración de CORS.
- Recepción de respuestas JSON.
- Solicitudes del ranking mediante filtros.
- Lectura de cabeceras del caché Redis.
- Verificación de respuestas vacías del ranking.
- Ejecución exitosa de las cuatro pruebas automatizadas del repositorio de ranking.

## 9. Estado de integración

La integración del historial y ranking se encuentra incorporada en `main` mediante el Pull Request #6.

Queda pendiente verificar la presentación del ranking con registros reales y la invalidación del caché ante cambios en PostgreSQL.

Las demás interfaces se encuentran preparadas visualmente y pendientes de completar su integración con los servicios definitivos del backend.

## 10. Control de versiones

El desarrollo del módulo se realiza en la rama:

```text
feature/frontend
```

Los cambios se incorporan a `main` mediante Pull Requests, procurando mantener separadas las responsabilidades de frontend, backend, persistence y Neo4j.

## 11. Matriz de integración por interfaz

La siguiente matriz identifica las fuentes de información y las responsabilidades generales de integración de cada interfaz.

Las dependencias pendientes son propuestas de integración que deberán confirmarse con los servicios definitivos del backend.

| Interfaz | PostgreSQL | Neo4j | Redis |
|---|---|---|---|
| Menú principal | Información de jugadores y partidas | Catálogo | No requerido directamente |
| Historia | No requerido | No requerido | No requerido |
| Historial y ranking | `jugadores`, `enfermedades`, `partidas`, `historial_diario_ciudad` | No requerido | Caché del ranking |
| Selección inicial | Información de la partida | Catálogo | Por confirmar |
| Juego en vivo | Información persistente de la partida e indicadores | Información del grafo | Caché de consultas, según disponibilidad |
| Menú de pausa | Por confirmar | No requerido directamente | No requerido directamente |
| Fin de partida | Información histórica y resumen de resultados | Información histórica del grafo | Por confirmar |

### 11.1. Integración entre bases de datos

El backend es responsable de consultar las diferentes fuentes de información y construir las respuestas JSON necesarias para el frontend.

Se distinguen dos mecanismos:

- **JOIN relacional:** combinación de tablas dentro de PostgreSQL.
- **Composición de datos entre servicios:** combinación de resultados provenientes de PostgreSQL, Neo4j y, cuando corresponda, Redis, mediante la capa de servicios del backend.

El frontend no debe implementar consultas SQL o Cypher ni conectarse directamente a las bases de datos.

### 11.2. Historial y ranking

La integración relacional del ranking utiliza las siguientes tablas:

- `jugadores`
- `enfermedades`
- `partidas`
- `historial_diario_ciudad`

La consulta permite recuperar el nombre del jugador, el nombre registrado de la enfermedad, el tipo de agente, el resultado, los días y los puntos acumulados.

Esta consulta se encuentra implementada en el repositorio de ranking de persistence y es consumida por el backend mediante el patrón Cache-Aside.

**Estado:** integración HTTP verificada.

### 11.3. Responsabilidades de integración

| Responsable | Módulo | Responsabilidad |
|---|---|---|
| Juancamilo | Frontend | Consumo de respuestas JSON y presentación visual. |
| Johan | Backend | Coordinación de servicios, validación y contratos HTTP. |
| Alejo | Neo4j | Repositorios, catálogo y gestión del grafo. |
| Tomás | Persistence | Persistencia relacional, consultas SQL y caché Redis. |

## 12. Checklist de desarrollo e integración

### 12.1. Infraestructura y arquitectura

- [x] Definir la estructura de carpetas del frontend.
- [x] Implementar estilos globales y componentes reutilizables.
- [x] Incorporar recursos gráficos y fuentes locales.
- [x] Verificar disponibilidad de FastAPI.
- [x] Verificar conectividad con PostgreSQL.
- [x] Verificar conectividad con Redis.
- [x] Verificar conectividad con Neo4j.
- [x] Incorporar los cuatro módulos en `main`.
- [ ] Confirmar integración funcional entre Backend y Neo4j.
- [ ] Confirmar contratos JSON definitivos.

### 12.2. Menú principal

- [x] Implementar diseño visual.
- [x] Implementar botones de navegación.
- [x] Implementar formulario inicial.
- [x] Implementar almacenamiento temporal mediante SessionStorage.
- [ ] Incorporar el nombre del jugador al formulario.
- [ ] Confirmar contrato de comunicación con el backend.
- [ ] Gestionar estados de carga y errores.

### 12.3. Historia

- [x] Implementar interfaz narrativa.
- [x] Incorporar recursos gráficos.
- [x] Implementar navegación de regreso al menú principal.

### 12.4. Historial y ranking

- [x] Implementar diseño visual de la tabla.
- [x] Implementar filtros por agente.
- [x] Verificar JOIN relacional en PostgreSQL.
- [x] Verificar modelo JSON del backend.
- [x] Integrar endpoint `GET /api/ranking`.
- [x] Eliminar registros ficticios del frontend.
- [x] Implementar consultas mediante Fetch API.
- [x] Implementar estados de carga, ausencia de registros y error.
- [x] Verificar funcionamiento de Cache-Aside.
- [x] Verificar cabeceras HTTP del caché.
- [x] Ejecutar satisfactoriamente las cuatro pruebas del repositorio.
- [x] Incorporar la integración en `main` mediante PR #6.
- [ ] Validar visualización de registros reales.
- [ ] Validar actualización del ranking ante cambios en PostgreSQL.
- [ ] Verificar invalidación del caché.

### 12.5. Selección inicial

- [x] Implementar diseño visual.
- [x] Incorporar imagen base del mapa.
- [x] Crear componente reutilizable `mapa-egipto.js`.
- [x] Implementar interacción con marcadores de demostración.
- [x] Implementar panel lateral.
- [x] Implementar navegación entre interfaces.
- [ ] Confirmar formato definitivo de los datos visuales.
- [ ] Sustituir información provisional.
- [ ] Gestionar errores de comunicación.

### 12.6. Juego en vivo

- [x] Implementar diseño del tablero principal.
- [x] Implementar contenedores de indicadores.
- [x] Incorporar imagen del mapa.
- [x] Implementar paneles laterales.
- [x] Implementar botones de filtrado visual.
- [x] Implementar contenedor de noticias.
- [x] Implementar renderizado inicial con datos de demostración.
- [ ] Confirmar contrato JSON definitivo del tablero.
- [ ] Verificar consistencia de las respuestas del backend.
- [ ] Sustituir indicadores de demostración por información proporcionada por la API.
- [ ] Gestionar estados de carga, error y ausencia de información.
- [ ] Validar actualización visual de los componentes.
- [ ] Verificar consistencia de la información presentada.

### 12.7. Menú de pausa

- [x] Implementar ventana de pausa.
- [x] Implementar botón de continuar.
- [x] Implementar botón de regresar al menú principal.
- [x] Implementar confirmación de salida.
- [ ] Confirmar comportamiento definitivo de la pausa con el backend.

### 12.8. Fin de partida

- [x] Implementar diseño visual del resultado.
- [x] Implementar presentación de victoria y derrota.
- [x] Incorporar iconos y recursos decorativos.
- [x] Implementar contenedor del resumen final.
- [x] Implementar representación gráfica de demostración.
- [x] Implementar navegación al menú principal.
- [ ] Confirmar contrato JSON del resumen final.
- [ ] Sustituir información provisional.
- [ ] Validar consistencia entre el resumen y el historial registrado.

### 12.9. Validación final

- [ ] Verificar navegación completa entre interfaces.
- [ ] Comprobar respuestas HTTP.
- [ ] Verificar manejo de errores del backend.
- [ ] Comprobar estados sin información.
- [ ] Verificar consistencia de registros persistentes.
- [ ] Validar comportamiento del caché.
- [ ] Revisar errores en la consola del navegador.
- [ ] Validar ejecución en los equipos de los integrantes.
- [ ] Incorporar los cambios definitivos en `main`.
- [ ] Actualizar documentación final del proyecto.

## 13. Consideraciones de arquitectura

- Mantener el frontend desacoplado de las bases de datos.
- Evitar duplicar las consultas implementadas por persistence y Neo4j.
- Centralizar la coordinación de datos en FastAPI.
- Conservar los componentes visuales reutilizables.
- Evitar modificaciones innecesarias sobre funcionalidades previamente verificadas.
- Diferenciar los datos ficticios de demostración de la información persistente.
- Considerar los parámetros del videojuego como ficticios y no como datos epidemiológicos científicamente validados.
- Actualizar el checklist conforme avance la integración del equipo.