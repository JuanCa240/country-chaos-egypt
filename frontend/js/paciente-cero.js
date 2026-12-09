/* Logica de la pantalla de seleccion de paciente cero conectada a FastAPI. */

import { inicializarMapa } from "../components/mapa-egipto.js";
import { apiRequest } from "./api.js";

/* Recuperar datos del formulario inicial desde sessionStorage. */
const borrador = JSON.parse(sessionStorage.getItem("borrador") || "null");

/* Informacion visual de los cuatro tipos de agentes. */
const agentes = {
    VIRUS: { nombre: "Virus", imagen: "virus.png" },
    BACTERIA: { nombre: "Bacteria", imagen: "bacteria.png" },
    HONGO: { nombre: "Hongo", imagen: "hongo.png" },
    PARASITO: { nombre: "Parásito", imagen: "parasito.png" },
};

/* Elementos del DOM. */
const mapa = document.getElementById("mapa-egipto");
const textoSeleccionado = document.getElementById("ciudad-seleccionada");
const botonConfirmar = document.getElementById("btn-confirmar");

const nombreCiudad = document.getElementById("panel-ciudad-nombre");
const poblacionCiudad = document.getElementById("panel-ciudad-poblacion");
const descripcionCiudad = document.getElementById("panel-ciudad-descripcion");

const barraHigiene = document.getElementById("barra-higiene");
const barraAgua = document.getElementById("barra-agua");
const barraHospitales = document.getElementById("barra-hospitales");
const barraDensidad = document.getElementById("barra-densidad");

let ciudadSeleccionada = null;

/* Muestra los datos del agente y enfermedad elegidos en el menu. */
function mostrarResumenBorrador() {
    if (!borrador || !agentes[borrador.tipo_agente]) {
        window.location.href = "../index.html";
        return false;
    }

    const agente = agentes[borrador.tipo_agente];
    const nombreEnfermedad = document.getElementById("nombre-enfermedad");
    const tipoAgente = document.getElementById("tipo-agente");
    const imagenAgente = document.getElementById("imagen-agente");

    if (nombreEnfermedad) {
        nombreEnfermedad.textContent = borrador.nombre;
    }
    if (tipoAgente) {
        tipoAgente.textContent = agente.nombre;
    }
    if (imagenAgente) {
        imagenAgente.src = `../assets/icons/agents/${agente.imagen}`;
        imagenAgente.hidden = false;
    }
    return true;
}

/* Actualiza el panel lateral con los atributos de la ciudad seleccionada. */
function actualizarPanelCiudad(ciudad) {
    nombreCiudad.textContent = ciudad.nombre;
    poblacionCiudad.textContent = `Población ${ciudad.poblacion}`;
    descripcionCiudad.textContent = `Clima: ${ciudad.clima} · Altitud: ${ciudad.altitud}`;

    barraHigiene.style.width = `${ciudad.higiene}%`;
    barraAgua.style.width = `${ciudad.agua}%`;
    barraHospitales.style.width = `${ciudad.hospitales}%`;
    barraDensidad.style.width = `${ciudad.densidad}%`;
}

/* Consulta el catalogo de ciudades en FastAPI e inicializa el mapa interactivo. */
async function cargarCiudades() {
    try {
        const { data: ciudades } = await apiRequest("/api/catalogo/ciudades");
        inicializarMapa(mapa, ciudades, function (ciudad) {
            ciudadSeleccionada = ciudad;
            textoSeleccionado.textContent = ciudad.nombre;
            botonConfirmar.disabled = false;
            actualizarPanelCiudad(ciudad);
        });
    } catch (error) {
        console.error("Error al cargar el catalogo de ciudades:", error);
        nombreCiudad.textContent = "Error de conexión";
        descripcionCiudad.textContent = "No se pudo consultar /api/catalogo/ciudades.";
    }
}

/* Crea la partida real en el backend y redirige a la pantalla de juego en vivo. */
botonConfirmar.addEventListener("click", async function () {
    if (!ciudadSeleccionada || !borrador) {
        return;
    }

    botonConfirmar.disabled = true;
    botonConfirmar.textContent = "Iniciando partida...";

    try {
        const payload = {
            nombre_jugador: (borrador.nombre_jugador || "Jugador").trim(),
            nombre_enfermedad: borrador.nombre.trim(),
            tipo_agente: borrador.tipo_agente,
            ciudad_paciente_cero: ciudadSeleccionada.id,
        };

        const { data: estadoInicial } = await apiRequest("/api/partidas", {
            method: "POST",
            body: JSON.stringify(payload),
        });

        const idPartida = estadoInicial.partida.id_partida;
        const partidaActual = {
            ...borrador,
            id_partida: idPartida,
            ciudad_paciente_cero_id: ciudadSeleccionada.id,
            ciudad_paciente_cero_nombre: ciudadSeleccionada.nombre,
        };

        sessionStorage.setItem("partidaActual", JSON.stringify(partidaActual));
        sessionStorage.setItem("estadoInicialPartida", JSON.stringify(estadoInicial));

        window.location.href = `juego.html?id=${idPartida}`;
    } catch (error) {
        console.error("Error al crear la partida:", error);
        alert(`No se pudo iniciar la partida: ${error.message}`);
        botonConfirmar.disabled = false;
        botonConfirmar.textContent = "Comenzar partida";
    }
});

/* Inicializacion de la pantalla. */
if (mostrarResumenBorrador()) {
    cargarCiudades();
}
