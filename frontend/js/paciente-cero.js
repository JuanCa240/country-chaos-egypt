/* IMPORTAR COMPONENTE DEL MAPA */

import { inicializarMapa } from "../components/mapa-egipto.js";

/* RECUPERAR BORRADOR DE SESSION STORAGE */

const borrador = JSON.parse(
    sessionStorage.getItem("borrador")
);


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
        nombre: "Parasito",
        imagen: "parasito.png"
    }

};


/* MOSTRAR INFORMACIÓN DEL BORRADOR */

if (borrador && agentes[borrador.tipo_agente]) {

    const agente = agentes[borrador.tipo_agente];

    document.getElementById("nombre-enfermedad").textContent = borrador.nombre;
    document.getElementById("tipo-agente").textContent = agente.nombre;

    const imagenAgente =document.getElementById("imagen-agente");

    imagenAgente.src = `../assets/icons/agents/${agente.imagen}`;
    imagenAgente.hidden = false;
}


/* ELEMENTOS PROVISIONALES DE PRUEBA */

const elementosDemo = [

    {
        id: "DEMO_01",
        nombre: "Marcador 1",
        x: 30,
        y: 30
    },

    {
        id: "DEMO_02",
        nombre: "Marcador 2",
        x: 45,
        y: 50
    },

    {
        id: "DEMO_03",
        nombre: "Marcador 3",
        x: 60,
        y: 70
    }

];


/* ELEMENTOS DEL HTML */

const mapa = document.getElementById("mapa-egipto");
const textoSeleccionado = document.getElementById("ciudad-seleccionada");

const botonConfirmar = document.getElementById("btn-confirmar");


/* ESTADO DE LA SELECCIÓN */

let elementoSeleccionado = null;


/* INICIALIZAR EL MAPA */

inicializarMapa(mapa, elementosDemo, function (elemento) {

    elementoSeleccionado = elemento;
    textoSeleccionado.textContent = elemento.nombre;
    botonConfirmar.disabled = false;

});


/* CONFIRMAR SELECCIÓN DE PRUEBA */

botonConfirmar.addEventListener("click", function () {

    if (!elementoSeleccionado) {
        return;
    }

    console.log(
        "Elemento de prueba seleccionado:",
        elementoSeleccionado
    );

});