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

/* Divide un nombre largo en hasta dos lineas cortas dentro del nodo SVG. */
function dividirEtiqueta(texto, maxPorLinea = 13) {
    if (!texto) {
        return [""];
    }
    const palabras = texto.trim().split(/\s+/);
    const lineas = [];
    let actual = "";
    palabras.forEach(function (palabra) {
        const intento = actual ? `${actual} ${palabra}` : palabra;
        if (intento.length <= maxPorLinea) {
            actual = intento;
        } else {
            if (actual) {
                lineas.push(actual);
            }
            actual = palabra.length > maxPorLinea ? acortarTexto(palabra, maxPorLinea) : palabra;
        }
    });
    if (actual) {
        lineas.push(actual);
    }
    if (lineas.length > 2) {
        return [lineas[0], acortarTexto(lineas.slice(1).join(" "), maxPorLinea)];
    }
    return lineas;
}

/* Dibuja el arbol real de evolucion desde Neo4j conectando cada mutacion con sus prerrequisitos. */
function renderizarGrafoEvolucion(datos) {
    if (!grafoSvg) {
        return;
    }
    grafoSvg.replaceChildren();

    const mutaciones = Array.isArray(datos.evolucion_mutaciones) ? datos.evolucion_mutaciones : [];
    const grupoConexiones = document.createElementNS(SVG_NS, "g");
    grupoConexiones.setAttribute("class", "grafo-conexiones");
    grafoSvg.appendChild(grupoConexiones);

    const ordenCategorias = { INFECCION: 0, RESISTENCIA: 1, LETALIDAD: 2 };
    const porId = new Map(mutaciones.map((m) => [m.id_mutacion, m]));
    const nivelCache = new Map();

    // Calcula el nivel jerarquico de cada mutacion segun sus relaciones :REQUIERE.
    function calcularNivel(idMut, visitados = new Set()) {
        if (nivelCache.has(idMut)) {
            return nivelCache.get(idMut);
        }
        if (visitados.has(idMut)) {
            return 1;
        }
        visitados.add(idMut);
        const item = porId.get(idMut);
        const prereqs = Array.isArray(item?.prerrequisitos)
            ? item.prerrequisitos.filter((p) => porId.has(p))
            : [];
        const nivel =
            prereqs.length === 0
                ? 1
                : 1 + Math.max(...prereqs.map((p) => calcularNivel(p, visitados)));
        nivelCache.set(idMut, nivel);
        return nivel;
    }

    const columnas = new Map();
    mutaciones.forEach(function (mut) {
        const nivel = calcularNivel(mut.id_mutacion);
        if (!columnas.has(nivel)) {
            columnas.set(nivel, []);
        }
        columnas.get(nivel).push(mut);
    });

    // Ordena cada columna por categoria y orden cronologico para mantener ramas limpias.
    columnas.forEach(function (lista) {
        lista.sort(function (a, b) {
            const ca = ordenCategorias[a.categoria] ?? 9;
            const cb = ordenCategorias[b.categoria] ?? 9;
            if (ca !== cb) {
                return ca - cb;
            }
            return (a.orden || 0) - (b.orden || 0);
        });
    });

    const maxNivel = columnas.size > 0 ? Math.max(...columnas.keys()) : 0;
    const maxFilas = columnas.size > 0 ? Math.max(...Array.from(columnas.values(), (l) => l.length)) : 1;

    const radioNodo = 50;
    const radioRaiz = 64;
    const pasoX = 195;
    const pasoY = 136;
    const anchoNecesario = Math.max(820, 260 + maxNivel * pasoX);
    const altoNecesario = Math.max(540, maxFilas * pasoY + 120);
    const raizX = 115;
    const raizY = altoNecesario / 2;

    grafoSvg.setAttribute("viewBox", `0 0 ${anchoNecesario} ${altoNecesario}`);

    const nodosPorId = new Map();
    const nodos = [];
    for (let nivel = 1; nivel <= maxNivel; nivel += 1) {
        const lista = columnas.get(nivel) || [];
        const espaciadoY = (altoNecesario - 80) / (lista.length + 1);
        lista.forEach(function (mut, filaIdx) {
            const nodo = {
                x: raizX + nivel * pasoX,
                y: 40 + espaciadoY * (filaIdx + 1),
                mut,
            };
            nodos.push(nodo);
            nodosPorId.set(mut.id_mutacion, nodo);
        });
    }

    // Dibuja aristas curvas reales desde el nodo raiz o desde cada prerrequisito adquirido.
    nodos.forEach(function (item) {
        const prereqs = Array.isArray(item.mut.prerrequisitos)
            ? item.mut.prerrequisitos.filter((p) => nodosPorId.has(p))
            : [];
        const padres = prereqs.length > 0 ? prereqs.map((p) => nodosPorId.get(p)) : [{ x: raizX, y: raizY }];

        padres.forEach(function (padre) {
            const curva = document.createElementNS(SVG_NS, "path");
            const midX = (padre.x + item.x) / 2;
            curva.setAttribute(
                "d",
                `M ${padre.x} ${padre.y} C ${midX} ${padre.y}, ${midX} ${item.y}, ${item.x} ${item.y}`
            );
            grupoConexiones.appendChild(curva);
        });
    });

    // Nodo principal de la enfermedad.
    const grupoRaiz = document.createElementNS(SVG_NS, "g");
    grupoRaiz.setAttribute("class", "grafo-nodo grafo-nodo-principal");

    const circuloRaiz = document.createElementNS(SVG_NS, "circle");
    circuloRaiz.setAttribute("cx", String(raizX));
    circuloRaiz.setAttribute("cy", String(raizY));
    circuloRaiz.setAttribute("r", String(radioRaiz));

    const textoRaiz = document.createElementNS(SVG_NS, "text");
    textoRaiz.setAttribute("x", String(raizX));
    textoRaiz.setAttribute("y", String(raizY));
    textoRaiz.setAttribute("id", "grafo-nombre");
    textoRaiz.style.fontSize = "15px";
    textoRaiz.textContent = acortarTexto(datos.nombre_enfermedad || "AGENTE", 12);

    grupoRaiz.append(circuloRaiz, textoRaiz);
    grafoSvg.appendChild(grupoRaiz);

    // Nodos de cada mutacion adquirida con texto dividido en lineas dentro del circulo.
    nodos.forEach(function (item) {
        const grupo = document.createElementNS(SVG_NS, "g");
        grupo.setAttribute("class", "grafo-nodo");

        const circulo = document.createElementNS(SVG_NS, "circle");
        circulo.setAttribute("cx", String(item.x));
        circulo.setAttribute("cy", String(item.y));
        circulo.setAttribute("r", String(radioNodo));
        const color = coloresCategoria[item.mut.categoria];
        if (color) {
            circulo.style.fill = color;
        }

        const lineasNombre = dividirEtiqueta(item.mut.nombre || item.mut.id_mutacion, 12);
        const etiqueta = document.createElementNS(SVG_NS, "text");
        etiqueta.setAttribute("x", String(item.x));
        etiqueta.setAttribute("y", String(lineasNombre.length > 1 ? item.y - 14 : item.y - 6));
        etiqueta.style.fontSize = "11px";

        lineasNombre.forEach(function (textoLinea, i) {
            const tspan = document.createElementNS(SVG_NS, "tspan");
            tspan.setAttribute("x", String(item.x));
            tspan.setAttribute("dy", i === 0 ? "0" : "13");
            tspan.textContent = textoLinea;
            etiqueta.appendChild(tspan);
        });

        const subtitulo = document.createElementNS(SVG_NS, "text");
        subtitulo.setAttribute("x", String(item.x));
        subtitulo.setAttribute("y", String(item.y + 22));
        subtitulo.style.fontSize = "11px";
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
