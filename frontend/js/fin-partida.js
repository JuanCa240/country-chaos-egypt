/* Logica de la pantalla de fin de partida conectada a FastAPI y Neo4j. */

import { apiRequest } from "./api.js";

const SVG_NS = "http://www.w3.org/2000/svg";

/* Referencias del DOM. */
const encabezado = document.getElementById("resultado-encabezado");
const titulo = document.getElementById("resultado-titulo");
const descripcion = document.getElementById("resultado-descripcion");
const iconoAgente = document.getElementById("resultado-agente");
const totalMuertos = document.getElementById("resultado-muertos");
const totalMutaciones = document.getElementById("resultado-mutaciones");
const grafoSvg = document.getElementById("grafo-evolucion");
const avisoEvolucion = document.getElementById("evolucion-aviso");
const botonJugarNuevo = document.getElementById("btn-jugar-nuevo");
const botonMenuPrincipal = document.getElementById("btn-menu-principal");

/* Iconos de los cuatro tipos de agentes. */
const agentes = {
    VIRUS: "virus.png",
    BACTERIA: "bacteria.png",
    HONGO: "hongo.png",
    PARASITO: "parasito.png",
};

/* Colores de nodo segun categoria de mutacion. */
const coloresCategoria = {
    INFECCION: "#F2B705",
    RESISTENCIA: "#4EA8DE",
    LETALIDAD: "#D94F4F",
};

/* Formatea numeros enteros con separador de miles. */
function formatearNumero(numero) {
    if (numero === null || numero === undefined) {
        return "---";
    }
    return new Intl.NumberFormat("es-CO").format(numero);
}

/* Obtiene el id_partida desde la URL o sessionStorage. */
function resolverIdPartida() {
    const params = new URLSearchParams(window.location.search);
    const idUrl = Number(params.get("id"));
    if (Number.isInteger(idUrl) && idUrl > 0) {
        return idUrl;
    }

    const ultima = Number(sessionStorage.getItem("ultimaPartidaFinalizada"));
    if (Number.isInteger(ultima) && ultima > 0) {
        return ultima;
    }

    const partidaGuardada = JSON.parse(sessionStorage.getItem("partidaActual") || "null");
    if (partidaGuardada && Number(partidaGuardada.id_partida) > 0) {
        return Number(partidaGuardada.id_partida);
    }
    return null;
}

/* Recorta etiquetas largas para ajustarlas dentro de los nodos SVG. */
function acortarTexto(texto, maximo = 16) {
    if (!texto) {
        return "";
    }
    return texto.length > maximo ? `${texto.slice(0, maximo - 1)}…` : texto;
}

/* Dibuja el grafo real de evolucion de la enfermedad recibido desde Neo4j. */
function renderizarGrafoEvolucion(datos) {
    if (!grafoSvg) {
        return;
    }
    grafoSvg.replaceChildren();

    const mutaciones = Array.isArray(datos.evolucion_mutaciones) ? datos.evolucion_mutaciones : [];
    const grupoConexiones = document.createElementNS(SVG_NS, "g");
    grupoConexiones.setAttribute("class", "grafo-conexiones");
    grafoSvg.appendChild(grupoConexiones);

    const raizX = 130;
    const raizY = 300;

    // Dibuja los nodos de mutaciones en orden cronologico repartidos en columnas.
    const nodos = mutaciones.map(function (mut, indice) {
        const columna = Math.floor(indice / 4);
        const fila = indice % 4;
        const filasEnColumna = Math.min(4, mutaciones.length - columna * 4);
        const espaciadoY = 460 / (filasEnColumna + 1);
        return {
            x: 330 + columna * 180,
            y: 70 + espaciadoY * (fila + 1),
            mut,
        };
    });

    // Ajusta el viewBox si hay varias columnas de mutaciones.
    const anchoNecesario = Math.max(800, 360 + Math.ceil(mutaciones.length / 4) * 190);
    grafoSvg.setAttribute("viewBox", `0 0 ${anchoNecesario} 600`);

    // Lineas desde el nodo raiz o el nodo anterior hacia cada mutacion.
    nodos.forEach(function (item, idx) {
        const linea = document.createElementNS(SVG_NS, "line");
        const origenX = idx === 0 || idx % 4 === 0 ? raizX : nodos[idx - 1].x;
        const origenY = idx === 0 || idx % 4 === 0 ? raizY : nodos[idx - 1].y;
        linea.setAttribute("x1", String(origenX));
        linea.setAttribute("y1", String(origenY));
        linea.setAttribute("x2", String(item.x));
        linea.setAttribute("y2", String(item.y));
        grupoConexiones.appendChild(linea);
    });

    // Nodo principal de la enfermedad.
    const grupoRaiz = document.createElementNS(SVG_NS, "g");
    grupoRaiz.setAttribute("class", "grafo-nodo grafo-nodo-principal");

    const circuloRaiz = document.createElementNS(SVG_NS, "circle");
    circuloRaiz.setAttribute("cx", String(raizX));
    circuloRaiz.setAttribute("cy", String(raizY));
    circuloRaiz.setAttribute("r", "66");

    const textoRaiz = document.createElementNS(SVG_NS, "text");
    textoRaiz.setAttribute("x", String(raizX));
    textoRaiz.setAttribute("y", String(raizY));
    textoRaiz.setAttribute("id", "grafo-nombre");
    textoRaiz.textContent = acortarTexto(datos.nombre_enfermedad || "AGENTE", 12);

    grupoRaiz.append(circuloRaiz, textoRaiz);
    grafoSvg.appendChild(grupoRaiz);

    // Nodos de cada mutacion adquirida.
    nodos.forEach(function (item) {
        const grupo = document.createElementNS(SVG_NS, "g");
        grupo.setAttribute("class", "grafo-nodo");

        const circulo = document.createElementNS(SVG_NS, "circle");
        circulo.setAttribute("cx", String(item.x));
        circulo.setAttribute("cy", String(item.y));
        circulo.setAttribute("r", "48");
        const color = coloresCategoria[item.mut.categoria];
        if (color) {
            circulo.style.fill = color;
        }

        const etiqueta = document.createElementNS(SVG_NS, "text");
        etiqueta.setAttribute("x", String(item.x));
        etiqueta.setAttribute("y", String(item.y - 6));
        etiqueta.style.fontSize = "13px";
        etiqueta.textContent = acortarTexto(item.mut.nombre || item.mut.id_mutacion, 13);

        const subtitulo = document.createElementNS(SVG_NS, "text");
        subtitulo.setAttribute("x", String(item.x));
        subtitulo.setAttribute("y", String(item.y + 14));
        subtitulo.style.fontSize = "12px";
        subtitulo.textContent = `Día ${item.mut.dia}`;

        grupo.append(circulo, etiqueta, subtitulo);
        grafoSvg.appendChild(grupo);
    });

    if (avisoEvolucion) {
        const saltos = Array.isArray(datos.cadena_contagio) ? datos.cadena_contagio.length : 0;
        avisoEvolucion.textContent =
            mutaciones.length === 0
                ? `Sin mutaciones adquiridas · ${saltos} salto(s) de contagio registrados en Neo4j.`
                : `${mutaciones.length} mutación(es) adquirida(s) · ${saltos} salto(s) de contagio en Neo4j.`;
    }
}

/* Muestra los indicadores finales de la partida en la pantalla. */
function mostrarResultado(datos) {
    const estado = datos.estado_partida;
    encabezado.dataset.estado = estado;

    if (estado === "VICTORIA") {
        titulo.textContent = "¡VICTORIA!";
    } else if (estado === "DERROTA") {
        titulo.textContent = "¡DERROTA!";
    } else {
        titulo.textContent = estado || "Resultado";
    }

    descripcion.textContent =
        `Día ${datos.dia_actual} · Cura ${datos.progreso_cura}% · ${formatearNumero(datos.puntos_totales)} pts totales`;

    totalMuertos.textContent = formatearNumero(datos.muertos);
    totalMutaciones.textContent = `${datos.mutaciones_adquiridas} adquiridas`;

    const imagen = agentes[datos.tipo_agente];
    if (imagen) {
        iconoAgente.src = `../assets/icons/agents/${imagen}`;
    }

    renderizarGrafoEvolucion(datos);
}

/* Limpia el estado temporal de sesion y vuelve al menu principal. */
function volverAlMenu() {
    sessionStorage.removeItem("borrador");
    sessionStorage.removeItem("partidaActual");
    sessionStorage.removeItem("estadoInicialPartida");
    window.location.href = "../index.html";
}

botonJugarNuevo.addEventListener("click", volverAlMenu);
botonMenuPrincipal.addEventListener("click", volverAlMenu);

/* Carga el resumen final real desde FastAPI. */
async function inicializarFinPartida() {
    const idPartida = resolverIdPartida();
    if (!idPartida) {
        window.location.href = "../index.html";
        return;
    }

    try {
        const { data } = await apiRequest(`/api/partidas/${idPartida}/resumen-final`);
        mostrarResultado(data);
    } catch (error) {
        console.error("Error al consultar el resumen final:", error);
        descripcion.textContent = `No se pudo cargar el resumen final: ${error.message}`;
    }
}

inicializarFinPartida();
