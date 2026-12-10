/* Componente reutilizable del mapa interactivo de Egipto con marcadores y rutas. */

const SVG_NS = "http://www.w3.org/2000/svg";

/* Crea los marcadores de ciudades sobre la imagen base y gestiona su seleccion. */
export function inicializarMapa(contenedor, elementos, alSeleccionar) {
    const capaMarcadores = contenedor.querySelector(".mapa-marcadores");
    capaMarcadores.replaceChildren();

    elementos.forEach(function (elemento) {
        const marcador = document.createElement("button");
        marcador.type = "button";
        marcador.classList.add("mapa-marcador");
        marcador.dataset.id = elemento.id;
        marcador.setAttribute("aria-label", elemento.nombre);
        marcador.setAttribute("aria-pressed", "false");

        marcador.style.left = `${elemento.x}%`;
        marcador.style.top = `${elemento.y}%`;

        const nombre = document.createElement("span");
        nombre.classList.add("mapa-marcador-nombre");
        nombre.textContent = elemento.nombre;
        marcador.appendChild(nombre);

        marcador.addEventListener("click", function () {
            const marcadores = capaMarcadores.querySelectorAll(".mapa-marcador");
            marcadores.forEach(function (item) {
                item.classList.remove("seleccionado");
                item.setAttribute("aria-pressed", "false");
            });

            marcador.classList.add("seleccionado");
            marcador.setAttribute("aria-pressed", "true");

            if (typeof alSeleccionar === "function") {
                alSeleccionar(elemento);
            }
        });

        capaMarcadores.appendChild(marcador);
    });
}

/* Selecciona visualmente una ciudad por su identificador estable (ej. EGY_004). */
export function seleccionarCiudadEnMapa(contenedor, ciudadId) {
    const capaMarcadores = contenedor.querySelector(".mapa-marcadores");
    if (!capaMarcadores) {
        return;
    }
    const marcadores = capaMarcadores.querySelectorAll(".mapa-marcador");
    marcadores.forEach(function (item) {
        const activa = item.dataset.id === ciudadId;
        item.classList.toggle("seleccionado", activa);
        item.setAttribute("aria-pressed", String(activa));
    });
}

/* Actualiza el color de cada marcador segun el nivel de contagio de la ciudad. */
export function actualizarMarcadoresMapa(contenedor, ciudades) {
    const capaMarcadores = contenedor.querySelector(".mapa-marcadores");
    if (!capaMarcadores) {
        return;
    }

    const porId = new Map(ciudades.map((c) => [c.id, c]));
    capaMarcadores.querySelectorAll(".mapa-marcador").forEach(function (marcador) {
        const ciudad = porId.get(marcador.dataset.id);
        if (!ciudad) {
            return;
        }

        marcador.classList.remove("estado-sana", "estado-infectada", "estado-critica", "estado-colapsada");
        const poblacion = ciudad.poblacion || 1;
        const afectados = (ciudad.infectados || 0) + (ciudad.muertos || 0);
        const proporcion = afectados / poblacion;

        if (ciudad.sanos === 0 && ciudad.infectados === 0 && ciudad.muertos > 0) {
            marcador.classList.add("estado-colapsada");
        } else if (proporcion >= 0.35 || (ciudad.muertos || 0) >= poblacion * 0.1) {
            marcador.classList.add("estado-critica");
        } else if (afectados > 0) {
            marcador.classList.add("estado-infectada");
        } else {
            marcador.classList.add("estado-sana");
        }
    });
}

/* Dibuja las rutas dinamicas del grafo separando rutas paralelas con curvas Bezier. */
export function dibujarRutasMapa(contenedor, ciudades, rutas) {
    let svg = contenedor.querySelector("svg.mapa-rutas");
    if (!svg) {
        svg = document.createElementNS(SVG_NS, "svg");
        svg.classList.add("mapa-rutas");
        svg.setAttribute("viewBox", "0 0 100 100");
        svg.setAttribute("preserveAspectRatio", "none");
        svg.setAttribute("aria-hidden", "true");
        contenedor.appendChild(svg);
    }

    svg.replaceChildren();
    const coords = new Map(ciudades.map((c) => [c.id, c]));

    // Agrupa rutas entre el mismo par de ciudades para separarlas visualmente.
    const gruposPorPar = new Map();
    rutas.forEach(function (ruta) {
        const clave =
            ruta.origen < ruta.destino
                ? `${ruta.origen}|${ruta.destino}`
                : `${ruta.destino}|${ruta.origen}`;
        if (!gruposPorPar.has(clave)) {
            gruposPorPar.set(clave, []);
        }
        gruposPorPar.get(clave).push(ruta);
    });

    gruposPorPar.forEach(function (lista) {
        const total = lista.length;
        lista.forEach(function (ruta, indice) {
            const origen = coords.get(ruta.origen);
            const destino = coords.get(ruta.destino);
            if (!origen || !destino) {
                return;
            }

            const trazo = document.createElementNS(SVG_NS, "path");
            if (total === 1) {
                trazo.setAttribute("d", `M ${origen.x} ${origen.y} L ${destino.x} ${destino.y}`);
            } else {
                // Desplaza el punto de control perpendicularmente para evitar superposicion.
                const dx = destino.x - origen.x;
                const dy = destino.y - origen.y;
                const dist = Math.hypot(dx, dy) || 1;
                const nx = -dy / dist;
                const ny = dx / dist;
                const desplazamiento = (indice - (total - 1) / 2) * 2.6;
                const cx = (origen.x + destino.x) / 2 + nx * desplazamiento;
                const cy = (origen.y + destino.y) / 2 + ny * desplazamiento;
                trazo.setAttribute(
                    "d",
                    `M ${origen.x} ${origen.y} Q ${cx.toFixed(2)} ${cy.toFixed(2)} ${destino.x} ${destino.y}`
                );
            }

            trazo.classList.add("ruta-linea", `ruta-${String(ruta.tipo || "").toLowerCase()}`);
            trazo.dataset.estado = ruta.estado || "ABIERTA";
            svg.appendChild(trazo);
        });
    });
}
