/* Logica de la pantalla de juego en vivo conectada a FastAPI, Neo4j, PostgreSQL y Redis. */

import {
    actualizarMarcadoresMapa,
    dibujarRutasMapa,
    inicializarMapa,
    seleccionarCiudadEnMapa,
} from "../components/mapa-egipto.js";
import { apiRequest } from "./api.js";

/* Intervalo base en milisegundos del avance automatico diario (1x). */
const INTERVALO_BASE_MS = 2500;
const INTERVALOS_VELOCIDAD = {
    1: INTERVALO_BASE_MS,
    3: 850,
    5: 450,
};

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
const botonesVelocidad = document.querySelectorAll("#controles-velocidad-ocultos [data-velocidad]");
const botonesSaltoDias = document.querySelectorAll("#controles-velocidad-ocultos [data-salto]");

/* Estado local sincronizado con el backend. */
let idPartidaActual = null;
let estadoActual = null;
let ciudadSeleccionadaId = null;
let filtroActual = "TODAS";
let mapaInicializado = false;
let partidaPausada = false;
let solicitudEnCurso = false;
let compraPendienteId = null;
let huellaMutacionesRender = "";
let velocidadActual = 1;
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

/* Compra una mutacion disponible enviando POST al backend; si hay un turno en curso la encola. */
async function comprarMutacion(idMutacion) {
    if (!idPartidaActual) {
        return;
    }
    if (solicitudEnCurso) {
        compraPendienteId = idMutacion;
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
        renderizarMutaciones(true);
    } catch (error) {
        console.error("Error al comprar mutacion:", error);
        alert(error.message);
    } finally {
        solicitudEnCurso = false;
        if (compraPendienteId) {
            const siguienteId = compraPendienteId;
            compraPendienteId = null;
            comprarMutacion(siguienteId);
        }
    }
}

/* Renderiza las tarjetas de mutaciones solo cuando cambia el estado o el saldo habilitado. */
function renderizarMutaciones(forzar = false) {
    if (!estadoActual || !Array.isArray(estadoActual.mutaciones)) {
        listaMutaciones.replaceChildren();
        huellaMutacionesRender = "";
        return;
    }

    const puntosDisponibles = Number(estadoActual.indicadores.puntos || 0);
    const elementosFiltrados = estadoActual.mutaciones.filter(
        (elemento) => filtroActual === "TODAS" || elemento.categoria === filtroActual
    );

    const huellaNueva =
        `${filtroActual}|` +
        elementosFiltrados
            .map((m) => `${m.id}:${m.estado}:${puntosDisponibles >= Number(m.costo) ? 1 : 0}`)
            .join(",");

    if (!forzar && huellaNueva === huellaMutacionesRender) {
        return;
    }
    huellaMutacionesRender = huellaNueva;
    listaMutaciones.replaceChildren();

    const nombresPorId = new Map(estadoActual.mutaciones.map((m) => [m.id, m.nombre]));
    const adquiridasIds = new Set(
        estadoActual.mutaciones.filter((m) => m.estado === "ADQUIRIDA").map((m) => m.id)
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
                    <small class="mutacion-meta" hidden></small>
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
        const meta = tarjeta.querySelector(".mutacion-meta");
        const estado = tarjeta.querySelector(".mutacion-estado");
        const boton = tarjeta.querySelector(".mutacion-boton");

        imagen.src = `../assets/icons/mutations/${elemento.icono}`;
        categoria.textContent = elemento.categoria;
        nombre.textContent = elemento.nombre;
        descripcion.textContent = elemento.descripcion;

        const prereqs = Array.isArray(elemento.prerrequisitos) ? elemento.prerrequisitos : [];
        const excluye = Array.isArray(elemento.excluye) ? elemento.excluye : [];

        if (elemento.estado === "ADQUIRIDA") {
            estado.textContent = "Adquirida";
            boton.textContent = "Adquirida";
            boton.disabled = true;
        } else if (elemento.estado === "DISPONIBLE") {
            const puedeComprar = puntosDisponibles >= Number(elemento.costo);
            estado.textContent = puedeComprar ? "Disponible" : "Faltan puntos";
            boton.textContent = `${elemento.costo} pts`;
            boton.disabled = !puedeComprar;
            if (excluye.length > 0) {
                const nombresExc = excluye.map((id) => nombresPorId.get(id) || id).join(", ");
                meta.textContent = `Excluye: ${nombresExc}`;
                meta.classList.add("meta-exclusion");
                meta.hidden = false;
            }
            if (puedeComprar) {
                boton.addEventListener("click", function () {
                    comprarMutacion(elemento.id);
                });
            }
        } else {
            const excluyenteActiva = excluye.find((id) => adquiridasIds.has(id));
            if (excluyenteActiva) {
                meta.textContent = `Excluida por: ${nombresPorId.get(excluyenteActiva) || excluyenteActiva}`;
                meta.classList.add("meta-exclusion");
                meta.hidden = false;
            } else if (prereqs.length > 0) {
                const faltantes = prereqs
                    .filter((id) => !adquiridasIds.has(id))
                    .map((id) => nombresPorId.get(id) || id);
                if (faltantes.length > 0) {
                    meta.textContent = `Requiere: ${faltantes.join(", ")}`;
                    meta.hidden = false;
                }
            }
            estado.textContent = excluyenteActiva ? "Excluida" : "Bloqueada";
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

/* Solicita al backend avanzar uno o varios dias de simulacion. */
async function avanzarDias(cantidad = 1) {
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
                body: JSON.stringify({ dias: cantidad }),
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
        if (compraPendienteId) {
            const siguienteId = compraPendienteId;
            compraPendienteId = null;
            comprarMutacion(siguienteId);
        }
    }
}

/* Inicia o reinicia el ciclo automatico segun la velocidad activa. */
function iniciarSimulacion() {
    detenerSimulacion();
    const intervalo = INTERVALOS_VELOCIDAD[velocidadActual] || INTERVALO_BASE_MS;
    temporizador = window.setInterval(function () {
        if (!partidaPausada && !solicitudEnCurso) {
            avanzarDias(1);
        }
    }, intervalo);
}

/* Detiene el temporizador de turnos automaticos. */
function detenerSimulacion() {
    if (temporizador !== null) {
        window.clearInterval(temporizador);
        temporizador = null;
    }
}

/* Inicializa los controles ocultos de velocidad y salto rapido de dias. */
function inicializarControlesVelocidad() {
    botonesVelocidad.forEach(function (boton) {
        boton.addEventListener("click", function () {
            const nuevaVel = Number(boton.dataset.velocidad) || 1;
            velocidadActual = nuevaVel;
            botonesVelocidad.forEach((b) => b.classList.toggle("btn-vel-activa", b === boton));
            iniciarSimulacion();
        });
    });

    botonesSaltoDias.forEach(function (boton) {
        boton.addEventListener("click", function () {
            const salto = Number(boton.dataset.salto) || 5;
            avanzarDias(salto);
        });
    });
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
            avanzarDias(1);
        });
    }
}

/* Carga inicial de la partida viva desde el backend. */
async function inicializarJuego() {
    inicializarFiltros();
    inicializarPausa();
    inicializarControlesVelocidad();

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
