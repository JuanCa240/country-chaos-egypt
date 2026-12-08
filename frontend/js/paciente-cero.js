/* IMPORTAR COMPONENTE DEL MAPA */
import { inicializarMapa } from "../components/mapa-egipto.js";

/* RECUPERAR BORRADOR DE SESSION STORAGE */
const borrador = JSON.parse(sessionStorage.getItem("borrador"));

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

/* MOSTRAR INFORMACIÓN DEL BORRADOR */
if (borrador && agentes[borrador.tipo_agente]) {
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

}

/* CIUDADES PROVISIONALES */
const ciudadesDemo = [
    {
        id: "EGY_001",
        nombre: "Marsa Matruh",
        x: 19,
        y: 18,
        poblacion: "0.5 M",
        clima: "cálido y seco",
        altitud: "10 m",
        higiene: 58,
        agua: 62,
        hospitales: 50,
        densidad: 35
    },
    {
        id: "EGY_002",
        nombre: "Alejandría",
        x: 31,
        y: 16,
        poblacion: "5.7 M",
        clima: "templado costero",
        altitud: "5 m",
        higiene: 78,
        agua: 84,
        hospitales: 82,
        densidad: 88
    },
    {
        id: "EGY_003",
        nombre: "Tanta",
        x: 50,
        y: 20,
        poblacion: "1.1 M",
        clima: "cálido y húmedo",
        altitud: "13 m",
        higiene: 67,
        agua: 71,
        hospitales: 68,
        densidad: 73
    },
    {
        id: "EGY_004",
        nombre: "El Cairo",
        x: 52,
        y: 26,
        poblacion: "10.1 M",
        clima: "cálido y seco",
        altitud: "23 m",
        higiene: 55,
        agua: 82,
        hospitales: 86,
        densidad: 94
    },
    {
        id: "EGY_005",
        nombre: "Fayum",
        x: 47,
        y: 37,
        poblacion: "0.6 M",
        clima: "cálido y seco",
        altitud: "43 m",
        higiene: 52,
        agua: 64,
        hospitales: 58,
        densidad: 49
    },
    {
        id: "EGY_006",
        nombre: "Ismailia",
        x: 68,
        y: 24,
        poblacion: "0.8 M",
        clima: "árido",
        altitud: "17 m",
        higiene: 65,
        agua: 70,
        hospitales: 66,
        densidad: 56
    },
    {
        id: "EGY_007",
        nombre: "Suez",
        x: 72,
        y: 29,
        poblacion: "0.8 M",
        clima: "árido costero",
        altitud: "11 m",
        higiene: 63,
        agua: 69,
        hospitales: 64,
        densidad: 60
    },
    {
        id: "EGY_008",
        nombre: "Port Said",
        x: 75,
        y: 17,
        poblacion: "0.7 M",
        clima: "costero",
        altitud: "3 m",
        higiene: 72,
        agua: 80,
        hospitales: 69,
        densidad: 65
    },
    {
        id: "EGY_009",
        nombre: "Minya",
        x: 55,
        y: 50,
        poblacion: "0.5 M",
        clima: "cálido y seco",
        altitud: "40 m",
        higiene: 48,
        agua: 59,
        hospitales: 53,
        densidad: 47
    },
    {
        id: "EGY_010",
        nombre: "Asyut",
        x: 57,
        y: 63,
        poblacion: "0.4 M",
        clima: "seco",
        altitud: "70 m",
        higiene: 46,
        agua: 55,
        hospitales: 50,
        densidad: 45
    },
    {
        id: "EGY_011",
        nombre: "Luxor",
        x: 59,
        y: 80,
        poblacion: "0.5 M",
        clima: "muy cálido",
        altitud: "76 m",
        higiene: 50,
        agua: 61,
        hospitales: 54,
        densidad: 42
    },
    {
        id: "EGY_012",
        nombre: "Asuán",
        x: 62,
        y: 95,
        poblacion: "0.3 M",
        clima: "muy cálido y seco",
        altitud: "85 m",
        higiene: 47,
        agua: 57,
        hospitales: 48,
        densidad: 39
    },
    {
        id: "EGY_013",
        nombre: "Kharga",
        x: 42,
        y: 79,
        poblacion: "0.1 M",
        clima: "desértico",
        altitud: "76 m",
        higiene: 44,
        agua: 46,
        hospitales: 40,
        densidad: 22
    },
    {
        id: "EGY_014",
        nombre: "Hurghada",
        x: 78,
        y: 69,
        poblacion: "0.2 M",
        clima: "árido costero",
        altitud: "14 m",
        higiene: 68,
        agua: 60,
        hospitales: 55,
        densidad: 34
    },
    {
        id: "EGY_015",
        nombre: "Sharm el-Sheij",
        x: 82,
        y: 39,
        poblacion: "0.1 M",
        clima: "árido costero",
        altitud: "35 m",
        higiene: 74,
        agua: 66,
        hospitales: 57,
        densidad: 30
    }
];

/* ELEMENTOS DEL HTML */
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

/* ESTADO */
let ciudadSeleccionada = null;

/* RENDERIZAR INFORMACIÓN EN PANEL */
function actualizarPanelCiudad(ciudad) {
    nombreCiudad.textContent = ciudad.nombre;
    poblacionCiudad.textContent = `Población ${ciudad.poblacion}`;
    descripcionCiudad.textContent = `Clima: ${ciudad.clima} · Altitud: ${ciudad.altitud}`;

    barraHigiene.style.width = `${ciudad.higiene}%`;
    barraAgua.style.width = `${ciudad.agua}%`;
    barraHospitales.style.width = `${ciudad.hospitales}%`;
    barraDensidad.style.width = `${ciudad.densidad}%`;
}

/* INICIALIZAR MAPA */
inicializarMapa(mapa, ciudadesDemo, function (ciudad) {
    ciudadSeleccionada = ciudad;

    textoSeleccionado.textContent = ciudad.nombre;
    botonConfirmar.disabled = false;

    actualizarPanelCiudad(ciudad);
});

/* CONFIRMAR SELECCIÓN */

botonConfirmar.addEventListener("click", function () {
    if (!ciudadSeleccionada || !borrador) {
        return;
    }

    const partidaActual = {
        ...borrador,
        ciudad_paciente_cero_id: ciudadSeleccionada.id,
        ciudad_paciente_cero_nombre: ciudadSeleccionada.nombre

    };

    sessionStorage.setItem(
        "partidaActual",
        JSON.stringify(partidaActual)
    );

    console.log("Partida seleccionada:", partidaActual);
    window.location.href = "juego.html";

});