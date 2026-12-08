/* =========================================
   RECUPERAR INFORMACIÓN DE LA PARTIDA
========================================= */

const borrador = JSON.parse(sessionStorage.getItem("borrador") || "null");
const partidaActual = JSON.parse(sessionStorage.getItem("partidaActual") || "null");


/* =========================================
   INFORMACIÓN VISUAL DE LOS AGENTES
========================================= */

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

/* ESTADOS VISUALES DE ALERTA */

const nivelesAlerta = [
    "NORMAL",
    "VIGILANCIA",
    "ALERTA",
    "EMERGENCIA"
];


/* =========================================
   REFERENCIAS A LOS ELEMENTOS DEL HTML
========================================= */

const nombreAgente = document.getElementById("juego-agente");
const iconoAgente = document.getElementById("juego-icono-agente");

const indicadorDia = document.getElementById("juego-dia");
const indicadorPoblacion = document.getElementById("juego-poblacion");
const indicadorSanos = document.getElementById("juego-sanos");
const indicadorInfectados = document.getElementById("juego-infectados");
const indicadorMuertos = document.getElementById("juego-muertos");

/* REFERENCIAS AL PANEL DE ALERTA */

const panelAlerta = document.querySelector(".juego-alerta");
const indicadorAlerta = document.getElementById("juego-alerta");
const barrasAlerta = document.querySelectorAll(".alerta-niveles span");

/* PANEL DE BARRA DE PROGRESO */
const indicadorCura = document.getElementById("juego-cura");
const barraCura = document.getElementById("barra-cura");

/* PUNTOS */
const indicadorPuntos = document.getElementById("juego-puntos");

/* REFERENCIAS AL PANEL DE CIUDAD */

const ciudadNombre = document.getElementById("juego-ciudad-nombre");
const ciudadPoblacion = document.getElementById("juego-ciudad-poblacion");
const ciudadSanos = document.getElementById("juego-ciudad-sanos");
const ciudadInfectados = document.getElementById("juego-ciudad-infectados");
const ciudadMuertos = document.getElementById("juego-ciudad-muertos");

/* REFERENCIAS AL PANEL DE TARJETAS */

const listaMutaciones = document.getElementById("lista-mutaciones");
const filtrosMutaciones = document.querySelectorAll(".mutaciones-filtros button");

/* REFERENCIA AL PANEL DE NOTICIAS */

const listaNoticias = document.getElementById("lista-noticias");

/* REFERENCIAS AL MENÚ DE PAUSA */

const botonPausa = document.getElementById("btn-pausa");
const modalPausa = document.getElementById("modal-pausa");
const botonContinuarPartida = document.getElementById("btn-continuar-partida");
const botonVolverMenu = document.getElementById("btn-volver-menu");

/* ESTADO DE PAUSA */

let partidaPausada = false;

/* MOSTRAR INFO DEL AGENTE */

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


/* FORMATEO DE VALORES NUMÉRICOS */

function formatearNumero(numero) {

    return new Intl.NumberFormat("es-CO").format(numero);

}


/* ACTUALIZAR INDICADORES SUPERIORES */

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

/* ACTUALIZAR PANEL VISUAL DE ALERTA */
function actualizarAlerta(nivel) {

    // Buscar la posición del estado recibido.
    const indice = nivelesAlerta.indexOf(nivel);

    // Validar que sea un estado reconocido.

    if (indice === -1) {
        console.warn("Nivel de alerta desconocido:", nivel);
        return;
    }


    // Actualizar el texto del panel.
    indicadorAlerta.textContent = nivel;

    // Asignar el atributo que controla los colores CSS.
    panelAlerta.dataset.nivel = nivel;

    // Activar las barras correspondientes.
    barrasAlerta.forEach(function (barra, posicion) {

        barra.classList.toggle("activo", posicion <= indice);
    });
}

/* ACTUALIZAR PANEL DE INFORMACIÓN DE CIUDAD */

function actualizarPanelCiudad(ciudad) {

    if (!ciudad) {
        return;
    }

    ciudadNombre.textContent = ciudad.nombre;
    ciudadPoblacion.textContent = formatearNumero(ciudad.poblacion);
    ciudadSanos.textContent = formatearNumero(ciudad.sanos);
    ciudadInfectados.textContent = formatearNumero(ciudad.infectados);
    ciudadMuertos.textContent = formatearNumero(ciudad.muertos);
}

/* RENDERIZAR TARJETAS */

function renderizarMutaciones() {

    // Limpiar el contenido anterior.
    listaMutaciones.replaceChildren();

    // Obtener los elementos de la categoría seleccionada.
    const elementosFiltrados = mutacionesDemo.filter(elemento =>
        filtroActual === "TODAS" ||
        elemento.categoria === filtroActual
    );

    // Recorrer los elementos.
    elementosFiltrados.forEach(elemento => {

        const tarjeta = document.createElement("article");

        tarjeta.className = "panel mutacion-card";

        // Atributos utilizados por CSS.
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

                <button
                    type="button"
                    class="btn btn-primary mutacion-boton"
                    disabled>
                </button>

            </div>
        `;

        // Referencias a los elementos de la tarjeta.
        const imagen = tarjeta.querySelector("img");

        const categoria = tarjeta.querySelector(
            ".mutacion-categoria"
        );

        const nombre = tarjeta.querySelector("h3");

        const descripcion = tarjeta.querySelector("p");

        const estado = tarjeta.querySelector(
            ".mutacion-estado"
        );

        const boton = tarjeta.querySelector(
            ".mutacion-boton"
        );

        // Asignar información.
        imagen.src = `../assets/icons/mutations/${elemento.icono}`;

        categoria.textContent = elemento.categoria;

        nombre.textContent = elemento.nombre;

        descripcion.textContent = elemento.descripcion;

        // Mostrar el estado recibido.
        switch (elemento.estado) {

            case "ADQUIRIDA":

                estado.textContent = "Adquirida";
                boton.textContent = "Adquirida";

                break;

            case "DISPONIBLE":

                estado.textContent = "Disponible";
                boton.textContent = `${elemento.costo} pts`;

                break;

            case "BLOQUEADA":

                estado.textContent = "Bloqueada";
                boton.textContent = "Bloqueada";

                break;

            default:

                estado.textContent = "Sin información";
                boton.textContent = "No disponible";
        }

        // Agregar la tarjeta al contenedor.
        listaMutaciones.appendChild(tarjeta);

    });
}

/* INICIALIZAR FILTROS */

function inicializarFiltros() {
    filtrosMutaciones.forEach(function (boton) {
        boton.addEventListener("click", function () {

            // Obtener la categoría seleccionada.

            filtroActual = boton.dataset.filtro;

            // Actualizar la apariencia de los botones.

            filtrosMutaciones.forEach(function (item) {
                const activo = item === boton;
                item.classList.toggle("btn-primary", activo);
                item.classList.toggle("btn-secondary", !activo);
                item.setAttribute("aria-pressed", String(activo));

            });

            // Volver a generar las tarjetas.

            renderizarMutaciones();
        });
    });
}

/* RENDERIZAR PANEL DE NOTICIAS */

function renderizarNoticias(noticias) {

    // Limpiar las noticias anteriores.
    listaNoticias.replaceChildren();

    // Comprobar si existen noticias.

    if (noticias.length === 0) {

        const mensaje = document.createElement("article");
        mensaje.className = "panel noticia-card";
        mensaje.textContent = "No hay eventos registrados.";
        listaNoticias.appendChild(mensaje);
        return;
    }

    // Ordenar las noticias de la más reciente
    // a la más antigua, sin modificar el arreglo original.

    const noticiasOrdenadas = [...noticias].sort((a, b) => b.dia - a.dia);

    // Generar cada tarjeta.

    noticiasOrdenadas.forEach(function (noticia) {
        const tarjeta = document.createElement("article");
        tarjeta.className = "panel noticia-card";

        tarjeta.innerHTML = `
            <div class="noticia-icono">
                <img
                    src="../assets/icons/news/noticia.svg"
                    alt="">
            </div>

            <div class="noticia-info">
                <span class="noticia-dia"></span>
                <h3></h3>
                <p></p>
            </div>
        `;

        // Asignar información de la noticia.
        tarjeta.querySelector(".noticia-dia").textContent = `Día ${noticia.dia}`;
        tarjeta.querySelector("h3").textContent =  noticia.titulo;
        tarjeta.querySelector("p").textContent = noticia.descripcion;

        // Agregar la tarjeta al panel.

        listaNoticias.appendChild(tarjeta);
    });
}

/* ABRIR MENÚ DE PAUSA */

function abrirPausa() {
    if (modalPausa.open) {
        return;
    }

    partidaPausada = true;
    modalPausa.showModal();
    console.log("Interfaz pausada.");
}

/* CONTINUAR PARTIDA */

function continuarPartida() {
    modalPausa.close();
}

/* REGRESAR AL MENÚ PRINCIPAL */

function volverAlMenu() {
    const confirmarSalida = window.confirm("¿Deseas regresar al menú principal?");
    if (!confirmarSalida) {
        return;
    }
    window.location.href = "../index.html";
}

/* INICIALIZAR MENÚ DE PAUSA */

function inicializarPausa() {
    // Abrir el menú de pausa.

    botonPausa.addEventListener(
        "click",
        abrirPausa
    );

    botonContinuarPartida.addEventListener("click", continuarPartida);
    botonVolverMenu.addEventListener( "click",volverAlMenu);

    // Actualizar el estado cuando se cierre el modal.
    // También funciona cuando el usuario presiona Escape.

    modalPausa.addEventListener("close", function () {
        partidaPausada = false;
        console.log("Interfaz reanudada.");
    });
}

/* DATOS FICTICIOS DE DEMOSTRACIÓN
   TEMPORALES - NO PROVIENEN DEL BACKEND */

const datosDemo = {
    dia_actual: 0,
    poblacion: 1000000,
    sanos: 1000000,
    infectados: 0,
    muertos: 0,
    progreso_cura: 0,
    puntos: 0,
    nivel_alerta: "NORMAL"
};

/* ESTADÍSTICAS FICTICIAS PARA PROBAR EL PANEL */

const ciudadDemo = {
    nombre: partidaActual?.ciudad_paciente_cero_nombre || "Ciudad demo",
    poblacion: 10000,
    sanos: 10000,
    infectados: 0,
    muertos: 0
};

/* TARJETAS TEMPORALES DE DEMOSTRACIÓN */

// Datos ficticios para comprobar los estados visuales.
const mutacionesDemo = [
    {
        id: "DEMO_001",
        nombre: "Elemento de prueba A",
        categoria: "INFECCION",
        descripcion: "Descripción de demostración.",
        icono: "infeccion.svg",
        costo: 20,
        estado: "ADQUIRIDA"
    },
    {
        id: "DEMO_002",
        nombre: "Elemento de prueba B",
        categoria: "RESISTENCIA",
        descripcion: "Descripción de demostración.",
        icono: "resistencia.svg",
        costo: 40,
        estado: "DISPONIBLE"
    },
    {
        id: "DEMO_003",
        nombre: "Elemento de prueba C",
        categoria: "LETALIDAD",
        descripcion: "Descripción de demostración.",
        icono: "letalidad.svg",
        costo: 80,
        estado: "BLOQUEADA"
    }
];

let filtroActual = "TODAS";

/* NOTICIAS FICTICIAS DE DEMOSTRACIÓN */

const noticiasDemo = [

    {
        id: 1,
        dia: 0,
        titulo: "Inicio de partida",
        descripcion: "La sesión ha comenzado correctamente."
    },

    {
        id: 2,
        dia: 1,
        titulo: "Comunicado informativo",
        descripcion: "Notificación de demostración del sistema."
    },

    {
        id: 3,
        dia: 2,
        titulo: "Actualización general",
        descripcion: "Se ha registrado una nueva actualización."
    }
];


/* INICIALIZAR INTERFAZ DEL JUEGO */

function inicializarJuego() {
    const informacionPartida = partidaActual || borrador;

    // Mostrar info del agente
    if (informacionPartida) {
        mostrarAgente(informacionPartida.tipo_agente);
    }

    actualizarIndicadores(datosDemo);
    actualizarAlerta(datosDemo.nivel_alerta);
    actualizarPanelCiudad(ciudadDemo);
    inicializarFiltros();
    renderizarMutaciones();
    renderizarNoticias(noticiasDemo);
    inicializarPausa();


    console.log("Información de la partida:", informacionPartida);
    console.log("Indicadores de demostración:", datosDemo);
    console.log("Panel de demostración:", ciudadDemo);
}

inicializarJuego();