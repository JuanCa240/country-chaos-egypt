/* Logica de la pantalla de juego en vivo conectada a FastAPI, Neo4j, PostgreSQL y Redis. */

import {
    actualizarMarcadoresMapa,
    dibujarRutasMapa,
    inicializarMapa,
    seleccionarCiudadEnMapa,
} from "../components/mapa-egipto.js";
import { apiRequest } from "./api.js";

/* Intervalo en milisegundos del avance automatico diario. */
const INTERVALO_TURNO_MS = 2500;

/* Informacion visual de los cuatro agentes. */
const agentes = {
    VIRUS: { nombre: "Virus", imagen: "virus.png" },
    BACTERIA: { nombre: "Bacteria", imagen: "bacteria.png" },
    HONGO: { nombre: "Hongo", imagen: "hongo.png" },
    PARASITO: { nombre: "Parásito", imagen: "parasito.png" },
};

/* Orden progresivo de niveles de alerta del pais. */
const nivelesAlerta = ["NORMAL", "VIGILANCIA", "ALERTA", "EMERGENCIA"];

/* Referencias del DOM. */
const mapaContenedor = document.getElementById("mapa-egipto");
const nombreAgente = document.getElementById("juego-agente");
const iconoAgente = document.getElementById("juego-icono-agente");

const indicadorDia = document.getElementById("juego-dia");
const indicadorPoblacion = document.getElementById("juego-poblacion");
const indicadorSanos = document.getElementById("juego-sanos");
const indicadorInfectados = document.getElementById("juego-infectados");
const indicadorMuertos = document.getElementById("juego-muertos");

const panelAlerta = document.querySelector(".juego-alerta");
const indicadorAlerta = document.getElementById("juego-alerta");
const barrasAlerta = document.querySelectorAll(".alerta-niveles span");

const indicadorCura = document.getElementById("juego-cura");
const barraCura = document.getElementById("barra-cura");
const indicadorPuntos = document.getElementById("juego-puntos");

const ciudadNombre = document.getElementById("juego-ciudad-nombre");
const ciudadPoblacion = document.getElementById("juego-ciudad-poblacion");
const ciudadSanos = document.getElementById("juego-ciudad-sanos");
const ciudadInfectados = document.getElementById("juego-ciudad-infectados");
const ciudadMuertos = document.getElementById("juego-ciudad-muertos");
const ciudadDetalle = document.getElementById("juego-ciudad-detalle");

const listaMutaciones = document.getElementById("lista-mutaciones");
const filtrosMutaciones = document.querySelectorAll(".mutaciones-filtros button");
const listaNoticias = document.getElementById("lista-noticias");

const botonAvanzarDia = document.getElementById("btn-avanzar-dia");
const botonPausa = document.getElementById("btn-pausa");
const modalPausa = document.getElementById("modal-pausa");
const botonContinuarPartida = document.getElementById("btn-continuar-partida");
const botonVolverMenu = document.getElementById("btn-volver-menu");

/* Estado local sincronizado con el backend. */
let idPartidaActual = null;
let estadoActual = null;
let ciudadSeleccionadaId = null;
let filtroActual = "TODAS";
let mapaInicializado = false;
let partidaPausada = false;
let solicitudEnCurso = false;
let temporizador = null;

/* Formatea numeros enteros con separador de miles. */
function formatearNumero(numero) {
    return new Intl.NumberFormat("es-CO").format(Number(numero || 0));
}

/* Obtiene el id_partida desde la URL o sessionStorage. */
function resolverIdPartida() {
    const params = new URLSearchParams(window.location.search);
    const idUrl = Number(params.get("id"));
    if (Number.isInteger(idUrl) && idUrl > 0) {
        return idUrl;
    }

    const partidaGuardada = JSON.parse(sessionStorage.getItem("partidaActual") || "null");
    if (partidaGuardada && Number(partidaGuardada.id_partida) > 0) {
        return Number(partidaGuardada.id_partida);
    }
    return null;
}

/* Muestra el nombre e icono del agente activo. */
function mostrarAgente(tipoAgente) {
    const agente = agentes[tipoAgente];
    if (!agente) {
        return;
    }
    nombreAgente.textContent = agente.nombre;
    iconoAgente.src = `../assets/icons/agents/${agente.imagen}`;
    iconoAgente.alt = agente.nombre;
    iconoAgente.hidden = false;
}

/* Actualiza los indicadores globales de la barra superior. */
function actualizarIndicadores(datos) {
    indicadorDia.textContent = datos.dia_actual;
    indicadorPoblacion.textContent = formatearNumero(datos.poblacion);
    indicadorSanos.textContent = formatearNumero(datos.sanos);
    indicadorInfectados.textContent = formatearNumero(datos.infectados);
    indicadorMuertos.textContent = formatearNumero(datos.muertos);
    indicadorCura.textContent = `${datos.progreso_cura}%`;
    barraCura.value = datos.progreso_cura;
    indicadorPuntos.textContent = formatearNumero(datos.puntos);
}

/* Actualiza el panel visual de nivel de alerta de Egipto. */
function actualizarAlerta(nivel) {
    const indice = nivelesAlerta.indexOf(nivel);
    if (indice === -1) {
        return;
    }
    indicadorAlerta.textContent = nivel;
    panelAlerta.dataset.nivel = nivel;
    barrasAlerta.forEach(function (barra, posicion) {
        barra.classList.toggle("activo", posicion <= indice);
    });
}

/* Actualiza el inspector de la ciudad seleccionada. */
function actualizarPanelCiudad(ciudad) {
    if (!ciudad) {
        return;
    }
    ciudadNombre.textContent = ciudad.nombre;
    ciudadPoblacion.textContent = formatearNumero(ciudad.poblacion);
    ciudadSanos.textContent = formatearNumero(ciudad.sanos);
    ciudadInfectados.textContent = formatearNumero(ciudad.infectados);
    ciudadMuertos.textContent = formatearNumero(ciudad.muertos);
    if (ciudadDetalle) {
        ciudadDetalle.textContent = `Clima: ${ciudad.clima} · Hospitales: ${ciudad.hospitales}%`;
    }
}

/* Compra una mutacion disponible enviando POST al backend. */
async function comprarMutacion(idMutacion) {
    if (!idPartidaActual || solicitudEnCurso) {
        return;
    }
    solicitudEnCurso = true;
    try {
        const { data } = await apiRequest(`/api/partidas/${idPartidaActual}/mutaciones`, {
            method: "POST",
            body: JSON.stringify({ id_mutacion: idMutacion }),
        });

        estadoActual.indicadores.puntos = data.puntos_restantes;
        estadoActual.partida.puntos = data.puntos_restantes;
        estadoActual.mutaciones = data.mutaciones;

        indicadorPuntos.textContent = formatearNumero(data.puntos_restantes);
        renderizarMutaciones();
    } catch (error) {
        console.error("Error al comprar mutacion:", error);
        alert(error.message);
    } finally {
        solicitudEnCurso = false;
    }
}

/* Renderiza las tarjetas de mutaciones segun filtro y saldo disponible. */
function renderizarMutaciones() {
    listaMutaciones.replaceChildren();
    if (!estadoActual || !Array.isArray(estadoActual.mutaciones)) {
        return;
    }

    const puntosDisponibles = Number(estadoActual.indicadores.puntos || 0);
    const elementosFiltrados = estadoActual.mutaciones.filter(
        (elemento) => filtroActual === "TODAS" || elemento.categoria === filtroActual
    );

    elementosFiltrados.forEach(function (elemento) {
        const tarjeta = document.createElement("article");
        tarjeta.className = "panel mutacion-card";
        tarjeta.dataset.categoria = elemento.categoria;
        tarjeta.dataset.estado = elemento.estado;

        tarjeta.innerHTML = `
            <div class="mutacion-contenido">
                <div class="mutacion-icono">
                    <img alt="">
                </div>
                <div class="mutacion-info">
                    <span class="mutacion-categoria"></span>
                    <h3></h3>
                    <p></p>
                </div>
            </div>
            <div class="mutacion-inferior">
                <span class="mutacion-estado"></span>
                <button type="button" class="btn btn-primary mutacion-boton" disabled></button>
            </div>
        `;

        const imagen = tarjeta.querySelector("img");
        const categoria = tarjeta.querySelector(".mutacion-categoria");
        const nombre = tarjeta.querySelector("h3");
        const descripcion = tarjeta.querySelector("p");
        const estado = tarjeta.querySelector(".mutacion-estado");
        const boton = tarjeta.querySelector(".mutacion-boton");

        imagen.src = `../assets/icons/mutations/${elemento.icono}`;
        categoria.textContent = elemento.categoria;
        nombre.textContent = elemento.nombre;
        descripcion.textContent = elemento.descripcion;

        if (elemento.estado === "ADQUIRIDA") {
            estado.textContent = "Adquirida";
            boton.textContent = "Adquirida";
            boton.disabled = true;
        } else if (elemento.estado === "DISPONIBLE") {
            const puedeComprar = puntosDisponibles >= Number(elemento.costo);
            estado.textContent = puedeComprar ? "Disponible" : "Faltan puntos";
            boton.textContent = `${elemento.costo} pts`;
            boton.disabled = !puedeComprar;
            if (puedeComprar) {
                boton.addEventListener("click", function () {
                    comprarMutacion(elemento.id);
                });
            }
        } else {
            estado.textContent = "Bloqueada";
            boton.textContent = "Bloqueada";
            boton.disabled = true;
        }

        listaMutaciones.appendChild(tarjeta);
    });
}

/* Renderiza el feed cronologico de noticias del pais. */
function renderizarNoticias(noticias) {
    listaNoticias.replaceChildren();
    if (!Array.isArray(noticias) || noticias.length === 0) {
        const mensaje = document.createElement("article");
        mensaje.className = "panel noticia-card";
        mensaje.textContent = "No hay eventos registrados.";
        listaNoticias.appendChild(mensaje);
        return;
    }

    const noticiasOrdenadas = [...noticias].sort((a, b) => {
        if (b.dia !== a.dia) {
            return b.dia - a.dia;
        }
        return (b.id_noticia || 0) - (a.id_noticia || 0);
    });

    noticiasOrdenadas.forEach(function (noticia) {
        const tarjeta = document.createElement("article");
        tarjeta.className = "panel noticia-card";
        tarjeta.innerHTML = `
            <div class="noticia-icono">
                <img src="../assets/icons/news/noticia.svg" alt="">
            </div>
            <div class="noticia-info">
                <span class="noticia-dia"></span>
                <h3></h3>
                <p></p>
            </div>
        `;
        tarjeta.querySelector(".noticia-dia").textContent = `Día ${noticia.dia}`;
        tarjeta.querySelector("h3").textContent = noticia.titulo;
        tarjeta.querySelector("p").textContent = noticia.descripcion;
        listaNoticias.appendChild(tarjeta);
    });
}

/* Aplica en toda la pantalla el estado recibido desde FastAPI. */
function aplicarEstadoJuego(estado) {
    estadoActual = estado;

    mostrarAgente(estado.partida.tipo_agente);
    actualizarIndicadores(estado.indicadores);
    actualizarAlerta(estado.indicadores.nivel_alerta);

    if (!mapaInicializado && mapaContenedor) {
        inicializarMapa(mapaContenedor, estado.ciudades, function (ciudad) {
            ciudadSeleccionadaId = ciudad.id;
            const ciudadFresca = estadoActual.ciudades.find((c) => c.id === ciudad.id) || ciudad;
            actualizarPanelCiudad(ciudadFresca);
        });
        mapaInicializado = true;
    }

    if (!ciudadSeleccionadaId) {
        ciudadSeleccionadaId = estado.partida.ciudad_paciente_cero;
    }

    if (mapaContenedor) {
        dibujarRutasMapa(mapaContenedor, estado.ciudades, estado.rutas || []);
        actualizarMarcadoresMapa(mapaContenedor, estado.ciudades);
        seleccionarCiudadEnMapa(mapaContenedor, ciudadSeleccionadaId);
    }

    const ciudadActiva =
        estado.ciudades.find((c) => c.id === ciudadSeleccionadaId) || estado.ciudades[0];
    actualizarPanelCiudad(ciudadActiva);

    renderizarMutaciones();
    renderizarNoticias(estado.noticias);

    // Transicion automatica al finalizar la partida (VICTORIA o DERROTA).
    if (estado.partida.estado_partida === "VICTORIA" || estado.partida.estado_partida === "DERROTA") {
        detenerSimulacion();
        sessionStorage.setItem("ultimaPartidaFinalizada", String(estado.partida.id_partida));
        window.setTimeout(function () {
            window.location.href = `fin-partida.html?id=${estado.partida.id_partida}`;
        }, 900);
    }
}

/* Solicita al backend avanzar un dia de simulacion. */
async function avanzarUnDia() {
    if (!idPartidaActual || solicitudEnCurso || partidaPausada) {
        return;
    }
    if (
        estadoActual &&
        (estadoActual.partida.estado_partida === "VICTORIA" ||
            estadoActual.partida.estado_partida === "DERROTA")
    ) {
        detenerSimulacion();
        return;
    }

    solicitudEnCurso = true;
    if (botonAvanzarDia) {
        botonAvanzarDia.disabled = true;
    }

    try {
        const { data: nuevoEstado } = await apiRequest(
            `/api/partidas/${idPartidaActual}/avanzar-dia`,
            {
                method: "POST",
                body: JSON.stringify({ dias: 1 }),
            }
        );
        aplicarEstadoJuego(nuevoEstado);
    } catch (error) {
        console.error("Error al avanzar dia:", error);
    } finally {
        solicitudEnCurso = false;
        if (botonAvanzarDia) {
            botonAvanzarDia.disabled = false;
        }
    }
}

/* Inicia el ciclo automatico de simulacion sin recargar la pagina. */
function iniciarSimulacion() {
    if (temporizador !== null) {
        return;
    }
    temporizador = window.setInterval(function () {
        if (!partidaPausada && !solicitudEnCurso) {
            avanzarUnDia();
        }
    }, INTERVALO_TURNO_MS);
}

/* Detiene el temporizador de turnos automaticos. */
function detenerSimulacion() {
    if (temporizador !== null) {
        window.clearInterval(temporizador);
        temporizador = null;
    }
}

/* Inicializa los botones de filtro del panel de mutaciones. */
function inicializarFiltros() {
    filtrosMutaciones.forEach(function (boton) {
        boton.addEventListener("click", function () {
            filtroActual = boton.dataset.filtro;
            filtrosMutaciones.forEach(function (item) {
                const activo = item === boton;
                item.classList.toggle("btn-primary", activo);
                item.classList.toggle("btn-secondary", !activo);
                item.setAttribute("aria-pressed", String(activo));
            });
            renderizarMutaciones();
        });
    });
}

/* Inicializa el menu modal de pausa y navegacion. */
function inicializarPausa() {
    botonPausa.addEventListener("click", function () {
        if (modalPausa.open) {
            return;
        }
        partidaPausada = true;
        modalPausa.showModal();
    });

    botonContinuarPartida.addEventListener("click", function () {
        modalPausa.close();
    });

    botonVolverMenu.addEventListener("click", function () {
        const confirmarSalida = window.confirm("¿Deseas regresar al menú principal?");
        if (!confirmarSalida) {
            return;
        }
        detenerSimulacion();
        window.location.href = "../index.html";
    });

    modalPausa.addEventListener("close", function () {
        partidaPausada = false;
    });

    if (botonAvanzarDia) {
        botonAvanzarDia.addEventListener("click", function () {
            avanzarUnDia();
        });
    }
}

/* Carga inicial de la partida viva desde el backend. */
async function inicializarJuego() {
    inicializarFiltros();
    inicializarPausa();

    idPartidaActual = resolverIdPartida();
    if (!idPartidaActual) {
        window.location.href = "../index.html";
        return;
    }

    // Si existe estado recien creado en sessionStorage, lo pinta de inmediato.
    const cacheInicial = JSON.parse(sessionStorage.getItem("estadoInicialPartida") || "null");
    if (cacheInicial && cacheInicial.partida && cacheInicial.partida.id_partida === idPartidaActual) {
        sessionStorage.removeItem("estadoInicialPartida");
        aplicarEstadoJuego(cacheInicial);
        iniciarSimulacion();
        return;
    }

    try {
        const { data: estado } = await apiRequest(`/api/partidas/${idPartidaActual}/estado`);
        aplicarEstadoJuego(estado);
        iniciarSimulacion();
    } catch (error) {
        console.error("Error al cargar el estado de la partida:", error);
        alert(`No se pudo cargar la partida ${idPartidaActual}: ${error.message}`);
        window.location.href = "../index.html";
    }
}

inicializarJuego();
