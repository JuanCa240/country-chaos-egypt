/* COMPONENTE REUTILIZABLE DEL MAPA */

export function inicializarMapa(contenedor, elementos, alSeleccionar) {

    // Obtener la capa de marcadores.
    const capaMarcadores = contenedor.querySelector(".mapa-marcadores");

    // Limpiar los elementos anteriores.
    capaMarcadores.replaceChildren();


    /* GENERAR MARCADORES */

    elementos.forEach(function (elemento) {

        const marcador = document.createElement("button");
        marcador.type = "button";
        marcador.classList.add("mapa-marcador");
        marcador.dataset.id = elemento.id;
        marcador.setAttribute("aria-label", elemento.nombre);
        marcador.setAttribute("aria-pressed", "false");


        /* POSICIÓN VISUAL */

        marcador.style.left = `${elemento.x}%`;
        marcador.style.top = `${elemento.y}%`;


        /* NOMBRE DEL MARCADOR */

        const nombre = document.createElement("span");
        nombre.classList.add("mapa-marcador-nombre");
        nombre.textContent = elemento.nombre;
        marcador.appendChild(nombre);


        /* EVENTO DE SELECCIÓN */

        marcador.addEventListener("click", function () {

            const marcadores = capaMarcadores.querySelectorAll(".mapa-marcador");

            marcadores.forEach(function (item) {

                item.classList.remove("seleccionado");
                item.setAttribute("aria-pressed", "false");

            });

            marcador.classList.add("seleccionado");
            marcador.setAttribute("aria-pressed", "true");

            // Comunicar la selección a la pantalla.
            if (typeof alSeleccionar === "function") {

                alSeleccionar(elemento);
            }
        });


        /* AGREGAR MARCADOR AL MAPA */
        
        capaMarcadores.appendChild(marcador);
    });

}