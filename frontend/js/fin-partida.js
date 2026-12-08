/* =========================================
   REFERENCIAS AL DOM
========================================= */

const encabezado = document.getElementById("resultado-encabezado");
const titulo = document.getElementById("resultado-titulo");
const descripcion = document.getElementById("resultado-descripcion");
const iconoAgente = document.getElementById("resultado-agente");
const totalMuertos = document.getElementById("resultado-muertos");
const totalMutaciones = document.getElementById("resultado-mutaciones");
const nombreGrafo = document.getElementById("grafo-nombre");
const botonJugarNuevo = document.getElementById("btn-jugar-nuevo");
const botonMenuPrincipal = document.getElementById("btn-menu-principal");

/* =========================================
   ICONOS DISPONIBLES
========================================= */

const agentes = {
    VIRUS: "virus.png",
    BACTERIA: "bacteria.png",
    HONGO: "hongo.png",
    PARASITO: "parasito.png"
};


/* =========================================
   DATOS DE DEMOSTRACIÓN
========================================= */

const resultadoDemo = {
    estado_partida: "VICTORIA",
    nombre_enfermedad: "DEMO",
    tipo_agente: "VIRUS",
    dia_actual: 42,
    muertos: null,
    mutaciones_adquiridas: 3
};


/* =========================================
   FORMATEAR NÚMEROS
========================================= */

function formatearNumero(numero) {
    if (numero === null || numero === undefined) {
        return "---";
    }
    return new Intl.NumberFormat("es-CO").format(numero);
}


/* =========================================
   PRESENTAR RESULTADO
========================================= */

function mostrarResultado(datos) {

    const estado = datos.estado_partida;
    // Cambiar el aspecto del encabezado.
    encabezado.dataset.estado = estado;

    // Mostrar el resultado recibido.

    switch (estado) {

        case "VICTORIA":
            titulo.textContent = "¡VICTORIA!";

            break;

        case "DERROTA":
            titulo.textContent = "¡DERROTA!";

            break;

        default:
            titulo.textContent = "Resultado";
    }

    // Mostrar el día final.
    descripcion.textContent = `Día ${datos.dia_actual} · Resultado demo`;

    // Mostrar estadísticas.

    totalMuertos.textContent = formatearNumero(datos.muertos);
    totalMutaciones.textContent = `${datos.mutaciones_adquiridas} adquiridas`;

    // Mostrar el icono correspondiente.

    const imagen = agentes[datos.tipo_agente];
    if (imagen) {
        iconoAgente.src = `../assets/icons/agents/${imagen}`;
    }

    // Mostrar nombre en el nodo principal.
    nombreGrafo.textContent = datos.nombre_enfermedad || "DEMO";
}


/* =========================================
   NAVEGACIÓN
========================================= */

function volverAlMenu() {
    sessionStorage.removeItem("borrador");
    sessionStorage.removeItem("partidaActual");
    window.location.href = "../index.html";
}

botonJugarNuevo.addEventListener("click",volverAlMenu);
botonMenuPrincipal.addEventListener("click",volverAlMenu);

/* =========================================
   INICIALIZACIÓN
========================================= */

mostrarResultado(resultadoDemo);