/* Cliente HTTP compartido para consumir los endpoints REST de FastAPI. */

const API_BASE_LOCAL = "http://127.0.0.1:8000";

/* Determina la URL base de la API segun el origen desde el que se abre la web. */
export function obtenerApiBase() {
    if (
        typeof window !== "undefined" &&
        window.location &&
        window.location.protocol.startsWith("http") &&
        window.location.pathname.startsWith("/web")
    ) {
        return window.location.origin;
    }
    return API_BASE_LOCAL;
}

/* Ejecuta una peticion JSON a la API y devuelve los datos y cabeceras de cache. */
export async function apiRequest(ruta, opciones = {}) {
    const url = `${obtenerApiBase()}${ruta}`;
    const cabeceras = { ...(opciones.headers || {}) };

    if (opciones.body !== undefined && !cabeceras["Content-Type"]) {
        cabeceras["Content-Type"] = "application/json";
    }

    const respuesta = await fetch(url, {
        ...opciones,
        headers: cabeceras,
    });

    const tipoContenido = respuesta.headers.get("content-type") || "";
    const cuerpo = tipoContenido.includes("application/json")
        ? await respuesta.json()
        : await respuesta.text();

    if (!respuesta.ok) {
        const detalle =
            cuerpo && typeof cuerpo === "object" && cuerpo.detail
                ? cuerpo.detail
                : `Error HTTP ${respuesta.status}`;
        throw new Error(detalle);
    }

    return {
        data: cuerpo,
        cache: {
            hit: respuesta.headers.get("X-Cache-Hit"),
            source: respuesta.headers.get("X-Cache-Source"),
            elapsedMs: respuesta.headers.get("X-Cache-Elapsed-Ms"),
        },
    };
}
