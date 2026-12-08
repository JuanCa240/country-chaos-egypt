/* REGISTROS FICTICIOS PARA PRUEBAS */

const partidas = [
    {
        id_partida: 1,
        nombre_jugador: "Jugador 1",
        nombre_enfermedad: "SIMON-1",
        tipo_agente: "VIRUS",
        estado_partida: "VICTORIA",
        dia_actual: 30,
        puntos_totales: 500

    },
    {
        id_partida: 2,
        nombre_jugador: "Jugador 2",
        nombre_enfermedad: "NILO-Z",
        tipo_agente: "BACTERIA",
        estado_partida: "DERROTA",
        dia_actual: 42,
        puntos_totales: 500

    },
    {
        id_partida: 3,
        nombre_jugador: "Jugador 3",
        nombre_enfermedad: "MOMIA",
        tipo_agente: "HONGO",
        estado_partida: "VICTORIA",
        dia_actual: 51,
        puntos_totales: 500

    },
    {
        id_partida: 4,
        nombre_jugador: "Jugador 4",
        nombre_enfermedad: "EGYPT-X",
        tipo_agente: "PARASITO",
        estado_partida: "DERROTA",
        dia_actual: 65,
        puntos_totales: 500
    }
];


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
const total = document.getElementById("ranking-total");

const filtros = document.querySelectorAll(".filtro-btn");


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

    // Actualizar el contador.
    total.textContent = `${registros.length} partidas registradas`;

    // Recorrer los registros.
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

        } else {
            resultado.textContent = partida.estado_partida;
        }

        celdaResultado.appendChild(resultado);
        fila.appendChild(celdaResultado);


        /* DÍAS DE LA PARTIDA */

        fila.appendChild(crearCelda(partida.dia_actual));
        fila.appendChild(crearCelda(partida.puntos_totales));


        // Agregar la fila a la tabla.
        tabla.appendChild(fila);

    });
}


/* EVENTOS DE LOS FILTROS */

filtros.forEach(function (boton) {
    boton.addEventListener("click", function () {

        // Recuperar el agente seleccionado.
        const agenteSeleccionado = boton.dataset.agente;

        // Actualizar el estilo de los botones.
        filtros.forEach(function (filtro) {
            filtro.classList.remove("activo");

        });

        boton.classList.add("activo");

        // Filtrar los registros.
        if (agenteSeleccionado === "TODOS") {

            mostrarPartidas(partidas);

        } else {

            const partidasFiltradas = partidas.filter(
                function (partida) {

                    return partida.tipo_agente === agenteSeleccionado;

                }
            );

            mostrarPartidas(partidasFiltradas);

        }
    });
});

/* CARGA INICIAL DE LOS REGISTROS */

mostrarPartidas(partidas);