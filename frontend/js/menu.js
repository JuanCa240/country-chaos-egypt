/* CAPTURA DEL FORMULARIO */

const formulario = document.getElementById("formulario-partida");


/* EVENTO DE ENVÍO */

formulario.addEventListener("submit", function (event) {

    // Evitar que el formulario recargue la página.
    event.preventDefault();
    const datos = new FormData(formulario);  // Obtener los datos introducidos por el usuario.
 
    const borrador = Object.fromEntries(datos.entries());     // Convertir los datos en un objeto JavaScript.

    borrador.nombre = borrador.nombre.trim();

    // Validar que el nombre no esté vacío.
    if (!borrador.nombre) {

        alert("Debes introducir un nombre válido.");
        return;

    }

    // Guardar temporalmente el formulario.
    sessionStorage.setItem(
        "borrador",
        JSON.stringify(borrador)
    );

    // Mostrar los datos en consola para comprobarlos.
    console.log("Datos del formulario:", borrador);

});