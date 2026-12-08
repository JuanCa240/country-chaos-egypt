/* CAPTURA DE LOS ELEMENTOS DEL HTML */

const formulario = document.getElementById("formulario-partida");

const botonNuevaPartida = document.getElementById("btn-nueva-partida");

const campoNombre = document.getElementById("nombre-enfermedad");


/* EVENTO DE NUEVA PARTIDA */

botonNuevaPartida.addEventListener("click", function () {

    // Reiniciar el formulario.
    formulario.reset();

    // Eliminar el borrador anterior.
    sessionStorage.removeItem("borrador");

    // Colocar el cursor en el campo de nombre.
    campoNombre.focus();

    console.log("Formulario de nueva partida reiniciado.");

});


/* EVENTO DE ENVÍO DEL FORMULARIO */

formulario.addEventListener("submit", function (event) {

    // Evitar que el formulario recargue la página.
    event.preventDefault();


    /* RECUPERAR LOS DATOS */

    const datos = new FormData(formulario);

    const borrador = Object.fromEntries(datos.entries());

    borrador.nombre = borrador.nombre.trim();


    /* VALIDAR EL NOMBRE */

    if (!borrador.nombre) {

        alert("Debes introducir un nombre válido.");

        return;

    }


    /* GUARDAR TEMPORALMENTE EL BORRADOR */

    sessionStorage.setItem(
        "borrador",
        JSON.stringify(borrador)
    );

    console.log("Borrador guardado:", borrador);


    /* NAVEGAR A LA SIGUIENTE PANTALLA */

    console.log("Redirigiendo a paciente-cero.html");

    window.location.href = "pages/paciente-cero.html";

});