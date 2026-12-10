
/* CONFIGURACIÓN DE LA API */

const API_BASE =
    window.location.protocol.startsWith("http") && window.location.pathname.startsWith("/web")
        ? window.location.origin
        : "http://127.0.0.1:8000";

const API_URL = `${API_BASE}/api/ranking`;

/* INFORMACIÓN VISUAL DE LOS AGENTES */

const agentes = {
    VIRUS: {
        nombre: "Virus",
        imagen: "virus.png"
    },

    BACTERIA: {
        nombre: "Bacteria",
        imagen: "bacteria.png"
    },

    HONGO: {
        nombre: "Hongo",
        imagen: "hongo.png"
    },

    PARASITO: {
        nombre: "Parásito",
        imagen: "parasito.png"
    }
};

/* ELEMENTOS DEL HTML */

const tabla = document.getElementById("ranking-registros");
const mensajeVacio = document.getElementById("ranking-vacio");
const mensajeCarga = document.getElementById("ranking-cargando");
const mensajeError = document.getElementById("ranking-error");
const total = document.getElementById("ranking-total");

const filtros = document.querySelectorAll(".filtro-btn");

/* CONTROL DE SOLICITUDES */

let controladorSolicitud = null;


/* FUNCIÓN PARA CREAR UNA CELDA */

function crearCelda(valor) {

    const celda = document.createElement("td");
    celda.textContent = valor;

    return celda;
}


/* FUNCIÓN PARA MOSTRAR LOS REGISTROS */

function mostrarPartidas(registros) {

    // Limpiar los registros anteriores.
    tabla.replaceChildren();

    // Mostrar mensaje si no existen registros.
    mensajeVacio.hidden = registros.length !== 0;

    // Actualizar contador de resultados.
    total.textContent = `${registros.length} partidas registradas`;

    // Recorrer los registros recibidos.
    registros.forEach(function (partida, indice) {

        const fila = document.createElement("tr");

        // Información general.
        fila.appendChild(crearCelda(indice + 1));
        fila.appendChild(crearCelda(partida.nombre_jugador));
        fila.appendChild(crearCelda(partida.nombre_enfermedad));


        /* CELDA DEL AGENTE */

        const celdaAgente = document.createElement("td");
        const agente = agentes[partida.tipo_agente];
        const contenedorAgente = document.createElement("div");

        contenedorAgente.classList.add("ranking-agente");

        if (agente) {

            const imagen = document.createElement("img");
            imagen.src = `../assets/icons/agents/${agente.imagen}`;
            imagen.alt = "";

            const nombre = document.createElement("span");
            nombre.textContent = agente.nombre;

            contenedorAgente.append(imagen, nombre);

        } else {

            contenedorAgente.textContent = "Desconocido";

        }

        celdaAgente.appendChild(contenedorAgente);
        fila.appendChild(celdaAgente);


        /* CELDA DEL RESULTADO */

        const celdaResultado = document.createElement("td");
        const resultado = document.createElement("span");

        resultado.classList.add("resultado");

        if (partida.estado_partida === "VICTORIA") {

            resultado.classList.add("resultado-victoria");
            resultado.textContent = "Victoria";

        } else if (partida.estado_partida === "DERROTA") {

            resultado.classList.add("resultado-derrota");
            resultado.textContent = "Derrota";

        } else if (partida.estado_partida === "EN_CURSO") {

            resultado.textContent = "En curso";

        } else if (partida.estado_partida === "ESPERANDO") {

            resultado.textContent = "Esperando";

        } else {

            resultado.textContent = partida.estado_partida;

        }

        celdaResultado.appendChild(resultado);
        fila.appendChild(celdaResultado);


        /* DÍAS Y PUNTOS */

        fila.appendChild(crearCelda(partida.dia_actual));
        fila.appendChild(crearCelda(partida.puntos_totales));

        // Agregar fila a la tabla.
        tabla.appendChild(fila);

    });

}


/* CONSULTAR EL RANKING DESDE FASTAPI */

async function cargarPartidas(tipoAgente = "TODOS") {

    // Cancelar una solicitud anterior si sigue pendiente.
    if (controladorSolicitud) {
        controladorSolicitud.abort();
    }

    const controlador = new AbortController();

    controladorSolicitud = controlador;

    // Preparar la interfaz.
    tabla.replaceChildren();

    mensajeCarga.hidden = false;
    mensajeVacio.hidden = true;
    mensajeError.hidden = true;

    total.textContent = "Consultando partidas...";

    try {

        // Construir la URL del endpoint.
        const url = new URL(API_URL);

        // Agregar el filtro cuando sea necesario.
        if (tipoAgente !== "TODOS") {

            url.searchParams.set("tipo_agente", tipoAgente);

        }

        // Realizar la petición HTTP.
        const respuesta = await fetch(url, {
            method: "GET",
            signal: controlador.signal
        });

        // Comprobar el estado HTTP.
        if (!respuesta.ok) {

            throw new Error(`Error HTTP: ${respuesta.status}`);

        }

        // Convertir la respuesta a JSON.
        const registros = await respuesta.json();

        // Comprobar que la respuesta sea un arreglo.
        if (!Array.isArray(registros)) {

            throw new Error("Formato de respuesta incorrecto.");

        }

        // Mostrar los registros.
        mostrarPartidas(registros);

        // Información del caché para desarrollo.
        console.log("Ranking consultado correctamente");
        console.log("Cache HIT:", respuesta.headers.get("X-Cache-Hit"));
        console.log("Origen:", respuesta.headers.get("X-Cache-Source"));
        console.log("Tiempo:", respuesta.headers.get("X-Cache-Elapsed-Ms"), "ms");

    } catch (error) {

        // Una solicitud cancelada no representa un error de conexión.
        if (error.name === "AbortError") {

            return;

        }

        console.error("Error al consultar el ranking:", error);

        mensajeError.hidden = false;
        mensajeVacio.hidden = true;

        total.textContent = "Información no disponible";

    } finally {

        // Evitar que una solicitud anterior altere el estado actual.
        if (controladorSolicitud === controlador) {

            mensajeCarga.hidden = true;
            controladorSolicitud = null;

        }
    }
}


/* EVENTOS DE LOS FILTROS */

filtros.forEach(function (boton) {

    boton.addEventListener("click", function () {

        // Recuperar el agente seleccionado.
        const agenteSeleccionado = boton.dataset.agente;

        // Actualizar el estilo de los botones.
        filtros.forEach(function (filtro) {

            filtro.classList.remove("activo");
            filtro.setAttribute("aria-pressed", "false");

        });

        boton.classList.add("activo");
        boton.setAttribute("aria-pressed", "true");

        // Consultar nuevamente el backend.
        cargarPartidas(agenteSeleccionado);

    });

});


/* CARGA INICIAL DEL RANKING */

filtros.forEach(function (filtro) {

    filtro.setAttribute(
        "aria-pressed",
        String(filtro.classList.contains("activo"))
    );

});

cargarPartidas();